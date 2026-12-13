from app.prompt_builder import build_prompt


def test_prompt_contains_literal_json_answer_example():
    prompt = build_prompt(
        query="Which skills are listed?",
        chunks=[{
            "candidate_id": "candidate-1",
            "resume_id": "resume-1",
            "chunk_id": "chunk-1",
            "phone_number": "+15550101001",
            "chunk_index": 0,
            "section_name": "Skills",
            "chunk_text": "AWS EKS Terraform",
        }],
        citations=[{
            "citation_id": "C1",
            "candidate_id": "candidate-1",
            "resume_id": "resume-1",
            "chunk_id": "chunk-1",
            "phone_number": "+15550101001",
            "section_name": "Skills",
            "chunk_index": 0,
            "source_text": "AWS EKS Terraform",
        }],
    )

    assert '{"answer":"AWS services listed:' in prompt["user_prompt"]