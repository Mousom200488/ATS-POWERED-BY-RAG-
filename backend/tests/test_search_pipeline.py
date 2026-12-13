import json
from uuid import uuid4
from pathlib import Path

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from app.schemas.chat import ChatRequest
from app.services.candidate_queries import latest_completed_resume
from app.services.rag_orchestrator import (
    build_evidence_fallback,
    extract_final_answer,
    group_candidate_evidence,
)
from app.services.scope_guard import check_scope


def test_chat_contract_keeps_question_and_candidate_scope_separate():
    request = ChatRequest(
        question="Which cloud platforms are listed?",
        candidate_id="candidate-123",
    )

    assert request.question == "Which cloud platforms are listed?"
    assert request.candidate_id == "candidate-123"
    assert request.phone_number is None


def test_chat_contract_keeps_legacy_phone_requests_compatible():
    request = ChatRequest(
        question="Summarize experience",
        phone_number="+15550101000",
    )

    assert request.phone_number == "+15550101000"
    assert request.candidate_id is None


def test_chat_requires_a_candidate_scope():
    with pytest.raises(ValidationError):
        ChatRequest(question="Summarize experience")


def test_llm_output_parser_returns_only_final_answer_field():
    response = json.dumps({
        "answer": "AWS EKS and Terraform are listed in Core Skills [C1]."
    })

    assert extract_final_answer(response) == "AWS EKS and Terraform are listed in Core Skills [C1]."


def test_llm_output_parser_supports_ollama_response_field_compatibility():
    response = json.dumps({
        "status": "accepted",
        "reason": "Relevant resume question",
        "response": "EKS and Terraform are listed [C1].",
    })

    assert extract_final_answer(response) == "EKS and Terraform are listed [C1]."


def test_llm_output_parser_prefers_answer_field_when_both_are_present():
    response = json.dumps({
        "answer": "Final answer [C1].",
        "response": "Alternate response [C2].",
    })

    assert extract_final_answer(response) == "Final answer [C1]."


def test_llm_output_parser_rejects_unstructured_reasoning_text():
    with pytest.raises(ValueError, match="invalid JSON"):
        extract_final_answer("Let me think through the resume first.")


def test_llm_output_parser_rejects_empty_answer_and_response():
    with pytest.raises(ValueError, match="missing a non-empty"):
        extract_final_answer(json.dumps({"status": "accepted", "response": "  "}))


def test_evidence_fallback_quotes_matching_excerpt_with_candidate_citation():
    answer = build_evidence_fallback(
        question="AWS",
        context_chunks=[
            {
                "candidate_id": "candidate-a",
                "chunk_id": "chunk-a",
                "chunk_text": "Core Skills\nAWS, EKS, Terraform",
            },
            {
                "candidate_id": "candidate-b",
                "chunk_id": "chunk-b",
                "chunk_text": "AWS Lambda",
            },
        ],
        citations=[
            {"candidate_id": "candidate-a", "chunk_id": "chunk-a", "citation_id": "C1"},
            {"candidate_id": "candidate-b", "chunk_id": "chunk-b", "citation_id": "C2"},
        ],
        candidate_id="candidate-a",
    )

    assert answer is not None
    assert "AWS, EKS, Terraform" in answer
    assert "[C1]" in answer
    assert "AWS Lambda" not in answer
    assert "[C2]" not in answer


def test_evidence_fallback_returns_none_when_query_has_no_matching_evidence():
    answer = build_evidence_fallback(
        question="Kubernetes",
        context_chunks=[{
            "candidate_id": "candidate-a",
            "chunk_id": "chunk-a",
            "chunk_text": "AWS Terraform",
        }],
        citations=[{"candidate_id": "candidate-a", "chunk_id": "chunk-a", "citation_id": "C1"}],
        candidate_id="candidate-a",
    )

    assert answer is None


def test_candidate_evidence_is_grouped_without_cross_candidate_mixing():
    chunks = [
        {
            "candidate_id": "candidate-a", "chunk_id": "chunk-a1",
            "resume_id": "resume-a", "chunk_text": "AWS EKS",
            "rrf_score": 0.03, "first_name": "Ari", "last_name": "One",
        },
        {
            "candidate_id": "candidate-b", "chunk_id": "chunk-b1",
            "resume_id": "resume-b", "chunk_text": "Azure AKS",
            "rrf_score": 0.02, "first_name": "Bea", "last_name": "Two",
        },
        {
            "candidate_id": "candidate-a", "chunk_id": "chunk-a1",
            "resume_id": "resume-a", "chunk_text": "duplicate",
            "rrf_score": 0.01,
        },
    ]

    results = group_candidate_evidence(chunks, max_candidates=10, evidence_per_candidate=3)

    assert [item["candidate_id"] for item in results] == ["candidate-a", "candidate-b"]
    assert results[0]["candidate_name"] == "Ari One"
    assert [item["candidate_id"] for item in results[0]["matched_evidence"]] == ["candidate-a"]
    assert [item["candidate_id"] for item in results[1]["matched_evidence"]] == ["candidate-b"]
    assert len(results[0]["matched_evidence"]) == 1


def test_latest_completed_resume_query_returns_selected_result():
    resume = object()

    class Query:
        def filter(self, *conditions):
            self.conditions = getattr(self, "conditions", ()) + conditions
            return self

        def order_by(self, *ordering):
            self.ordering = ordering
            return self

        def first(self):
            return resume

    class Database:
        def query(self, model):
            self.model = model
            self.query_result = Query()
            return self.query_result

    database = Database()
    result = latest_completed_resume(database, "candidate-123", uuid4())

    assert result is resume
    assert len(database.query_result.conditions) == 3
    assert len(database.query_result.ordering) == 2


def test_excel_recruiter_questions_pass_scope_guard():
    workbook_path = Path(__file__).resolve().parents[2] / "ATS_24_Candidate_25_Question_Test_Pack.xlsx"
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    questions = [
        row[2]
        for row in workbook["25 Test Cases"].iter_rows(min_row=2, values_only=True)
        if row[2]
    ]

    rejected = [question for question in questions if not check_scope(question)["allowed"]]

    assert len(questions) == 25
    assert rejected == []