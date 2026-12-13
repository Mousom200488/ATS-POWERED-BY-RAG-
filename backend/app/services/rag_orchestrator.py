import httpx
import json
import re

from typing import Any

from app.config import settings
from app.services.scope_guard import check_scope, OUT_OF_SCOPE_RESPONSE


NO_EVIDENCE_RESPONSE = (
    "I could not find sufficient resume evidence to answer this question. "
    "Please verify that the correct candidate resume has been uploaded."
)

FALLBACK_STOPWORDS = {
    "a", "an", "and", "are", "for", "from", "have", "how", "in",
    "is", "list", "listed", "me", "of", "on", "resume", "show",
    "the", "their", "this", "what", "which", "with", "experience",
    "skill", "skills", "tool", "tools", "service", "services",
    "explicit", "explicitly", "candidate",
}


def extract_final_answer(response: str) -> str:
    try:
        payload = json.loads(response)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("LLM Gateway returned invalid JSON answer content") from exc

    if not isinstance(payload, dict):
        raise ValueError("LLM Gateway answer must be a JSON object")

    answer = payload.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        answer = payload.get("response")
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("LLM Gateway JSON is missing a non-empty answer or response")

    return answer.strip()


def build_evidence_fallback(
    question: str,
    context_chunks: list[dict[str, Any]],
    citations: list[dict[str, Any]],
    candidate_id: str,
    max_excerpts: int = 3,
) -> str | None:
    query_terms = {
        token.lower()
        for token in re.findall(r"[a-zA-Z0-9+#.]+", question)
        if len(token) > 1 and token.lower() not in FALLBACK_STOPWORDS
    }
    if not query_terms:
        return None

    citation_by_chunk = {
        str(citation.get("chunk_id")): str(citation.get("citation_id"))
        for citation in citations
        if str(citation.get("candidate_id") or "") == candidate_id
        and citation.get("chunk_id")
        and citation.get("citation_id")
    }
    matches: list[tuple[int, str, str]] = []

    for chunk in context_chunks:
        if str(chunk.get("candidate_id") or "") != candidate_id:
            continue
        chunk_id = str(chunk.get("chunk_id") or "")
        citation_id = citation_by_chunk.get(chunk_id)
        if not citation_id:
            continue

        for line in str(chunk.get("chunk_text") or "").splitlines():
            excerpt = line.strip()
            if not excerpt:
                continue
            excerpt_terms = {
                token.lower()
                for token in re.findall(r"[a-zA-Z0-9+#.]+", excerpt)
            }
            overlap = len(query_terms.intersection(excerpt_terms))
            if overlap:
                matches.append((overlap, excerpt[:280], citation_id))

    matches.sort(key=lambda item: (-item[0], len(item[1])))
    selected: list[tuple[str, str]] = []
    seen: set[str] = set()
    for _, excerpt, citation_id in matches:
        if excerpt in seen:
            continue
        selected.append((excerpt, citation_id))
        seen.add(excerpt)
        if len(selected) >= max_excerpts:
            break

    if not selected:
        return None

    return "Relevant resume evidence: " + " ".join(
        f'"{excerpt}" [{citation_id}].'
        for excerpt, citation_id in selected
    )

VALIDATION_FAILURE_RESPONSE = (
    "I generated a response, but the available evidence was insufficient "
    "to verify it. Please review the candidate resume directly."
)


async def ask_rag(
    question: str,
    candidate_id: str,
    phone_number: str,
    resume_id: str,
) -> dict[str, Any]:

    # 1. Check whether the question is within ATS scope.
    scope = check_scope(question)

    if not scope["allowed"]:
        return {
            "answer": OUT_OF_SCOPE_RESPONSE,
            "category": "out_of_scope",
            "grounded": False,
            "decision": "not_applicable",
            "citations": []
        }

    timeout = httpx.Timeout(
        settings.HTTP_TIMEOUT_SECONDS,
        connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS
    )

    async with httpx.AsyncClient(timeout=timeout) as client:

        # 2. Generate query embedding.
        embedding_response = await client.post(
            f"{settings.EMBEDDING_SERVICE_URL}/embed",
            json={
                "text": question
            }
        )

        embedding_response.raise_for_status()
        embedding_data = embedding_response.json()

        query_embedding = embedding_data.get("embedding")

        if not query_embedding:
            raise ValueError(
                "Embedding Service returned an empty embedding."
            )

        # 3. Perform hybrid retrieval.
        retrieval_response = await client.post(
            f"{settings.RETRIEVAL_SERVICE_URL}/search/hybrid",
            json={
                "phone_number": phone_number,
                "candidate_id": candidate_id,
                "resume_id": resume_id,
                "query_embedding": query_embedding,
                "query_text": question,
                "model_name": settings.EMBEDDING_MODEL,
                "top_k": settings.INITIAL_RETRIEVAL_TOP_K,
                "candidate_limit": settings.INITIAL_RETRIEVAL_CANDIDATE_LIMIT,
            }
        )

        retrieval_response.raise_for_status()
        retrieval_data = retrieval_response.json()

        retrieved_chunks = retrieval_data.get("results", [])

        if not retrieved_chunks:
            return {
                "answer": NO_EVIDENCE_RESPONSE,
                "category": scope["category"],
                "grounded": False,
                "decision": "no_evidence",
                "citations": []
            }

        # 4. Build evidence context and citations.
        context_response = await client.post(
            f"{settings.CONTEXT_BUILDER_URL}/build-context",
            json={
                "phone_number": phone_number,
                "candidate_id": candidate_id,
                "query": question,
                "chunks": retrieved_chunks,
                "max_chunks": settings.FINAL_CONTEXT_TOP_K,
                "max_tokens": settings.CONTEXT_MAX_TOKENS
            }
        )

        context_response.raise_for_status()
        context_data = context_response.json()

        context_chunks = context_data.get("context", [])
        citations = context_data.get("citations", [])
        prompts = context_data.get("prompts", {})

        if not context_chunks or not citations:
            return {
                "answer": NO_EVIDENCE_RESPONSE,
                "category": scope["category"],
                "grounded": False,
                "decision": "no_evidence",
                "citations": []
            }

        system_prompt = prompts.get("system_prompt")
        user_prompt = prompts.get("user_prompt")

        if not system_prompt or not user_prompt:
            raise ValueError(
                "Context Builder did not return the expected prompts."
            )

        # 5. Generate answer through the LLM Gateway.
        generation_response = await client.post(
            f"{settings.LLM_GATEWAY_URL}/generate",
            json={
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "model": settings.LLM_MODEL,
                "temperature": settings.GENERATION_TEMPERATURE,
                "num_predict": 512,
            }
        )

        generation_response.raise_for_status()
        generation_data = generation_response.json()

        try:
            generated_answer = extract_final_answer(
                generation_data.get("response", "")
            )
        except ValueError:
            generated_answer = build_evidence_fallback(
                question=question,
                context_chunks=context_chunks,
                citations=citations,
                candidate_id=candidate_id,
            )

            if not generated_answer:
                return {
                    "answer": NO_EVIDENCE_RESPONSE,
                    "category": scope["category"],
                    "grounded": False,
                    "decision": "no_evidence",
                    "citations": [],
                }

        if not generated_answer.strip():
            raise ValueError(
                "LLM Gateway returned an empty response."
            )

        # 6. Validate answer against the retrieved evidence.
        validation_response = await client.post(
            f"{settings.GROUNDING_VALIDATOR_URL}/validate",
            json={
                "phone_number": phone_number,
                "candidate_id": candidate_id,
                "answer": generated_answer,
                "citations": citations,
                "evidence": context_chunks
            }
        )

        validation_response.raise_for_status()
        validation_data = validation_response.json()

        print("GROUNDING_VALIDATION_RESULT:", validation_data)

        decision = validation_data.get("decision", "reject")
        grounded = validation_data.get("grounded", False)

        # If the model answer includes uncited or weakly supported claims,
        # try a strictly extractive response using only matching lines from
        # this candidate's retrieved resume evidence. The fallback is shown
        # as grounded only if the same validator accepts it.
        if not grounded:
            evidence_answer = build_evidence_fallback(
                question=question,
                context_chunks=context_chunks,
                citations=citations,
                candidate_id=candidate_id,
            )

            if evidence_answer:
                fallback_validation_response = await client.post(
                    f"{settings.GROUNDING_VALIDATOR_URL}/validate",
                    json={
                        "phone_number": phone_number,
                        "candidate_id": candidate_id,
                        "answer": evidence_answer,
                        "citations": citations,
                        "evidence": context_chunks,
                    },
                )
                fallback_validation_response.raise_for_status()
                fallback_validation_data = fallback_validation_response.json()
                print(
                    "GROUNDING_FALLBACK_VALIDATION_RESULT:",
                    fallback_validation_data,
                )

                if fallback_validation_data.get("grounded") is True:
                    return {
                        "answer": evidence_answer,
                        "category": scope["category"],
                        "grounded": True,
                        "decision": fallback_validation_data.get(
                            "decision", "accept"
                        ),
                        "citations": citations,
                    }

            # Do not present an unverified answer as a grounded answer.
            return {
                "answer": VALIDATION_FAILURE_RESPONSE,
                "category": scope["category"],
                "grounded": False,
                "decision": decision,
                "citations": citations
            }

        # 7. Return the validated answer and original citations.
        return {
            "answer": generated_answer,
            "category": scope["category"],
            "grounded": True,
            "decision": decision,
            "citations": citations
        }


def group_candidate_evidence(
    chunks: list[dict[str, Any]],
    max_candidates: int,
    evidence_per_candidate: int,
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}

    for chunk in chunks:
        candidate_id = str(chunk.get("candidate_id") or "").strip()
        chunk_id = str(chunk.get("chunk_id") or "").strip()
        if not candidate_id or not chunk_id:
            continue

        candidate = grouped.setdefault(candidate_id, {
            "candidate_id": candidate_id,
            "phone_number": chunk.get("phone_number"),
            "first_name": chunk.get("first_name"),
            "last_name": chunk.get("last_name"),
            "email": chunk.get("email"),
            "skills": chunk.get("skills") or [],
            "experience_years": chunk.get("experience_years"),
            "profile_data": chunk.get("profile_data") or {},
            "matched_evidence": [],
            "_seen_chunks": set(),
        })

        if chunk_id in candidate["_seen_chunks"]:
            continue
        candidate["_seen_chunks"].add(chunk_id)
        candidate["matched_evidence"].append({
            "candidate_id": candidate_id,
            "resume_id": str(chunk.get("resume_id") or ""),
            "chunk_id": chunk_id,
            "chunk_index": chunk.get("chunk_index"),
            "section_name": chunk.get("section_name"),
            "original_filename": chunk.get("original_filename"),
            "source_text": chunk.get("chunk_text") or "",
            "relevance_score": float(chunk.get("rrf_score") or 0.0),
        })

    ranked = []
    for candidate in grouped.values():
        evidence = sorted(
            candidate["matched_evidence"],
            key=lambda item: item["relevance_score"],
            reverse=True,
        )[:evidence_per_candidate]
        candidate["matched_evidence"] = evidence
        candidate["candidate_name"] = " ".join(
            part for part in (candidate["first_name"], candidate["last_name"]) if part
        ) or "Candidate"
        candidate["rank_score"] = round(
            sum(item["relevance_score"] for item in evidence), 6
        )
        candidate.pop("_seen_chunks", None)
        ranked.append(candidate)

    ranked.sort(key=lambda item: item["rank_score"], reverse=True)
    for rank, candidate in enumerate(ranked[:max_candidates], start=1):
        candidate["rank"] = rank
    return ranked[:max_candidates]


async def search_candidates(
    question: str,
    candidate_ids: list[str] | None = None,
    top_k: int | None = None,
) -> dict[str, Any]:
    scope = check_scope(question)
    if not scope["allowed"]:
        return {
            "question": question,
            "count": 0,
            "results": [],
            "message": OUT_OF_SCOPE_RESPONSE,
        }

    timeout = httpx.Timeout(
        settings.HTTP_TIMEOUT_SECONDS,
        connect=settings.HTTP_CONNECT_TIMEOUT_SECONDS,
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        embedding_response = await client.post(
            f"{settings.EMBEDDING_SERVICE_URL}/embed",
            json={"text": question},
        )
        embedding_response.raise_for_status()
        query_embedding = embedding_response.json().get("embedding")
        if not query_embedding:
            raise ValueError("Embedding Service returned an empty embedding.")

        retrieval_response = await client.post(
            f"{settings.RETRIEVAL_SERVICE_URL}/search/hybrid",
            json={
                "candidate_ids": candidate_ids,
                "query_embedding": query_embedding,
                "query_text": question,
                "model_name": settings.EMBEDDING_MODEL,
                "top_k": settings.GLOBAL_SEARCH_TOP_K,
                "candidate_limit": settings.GLOBAL_SEARCH_CANDIDATE_LIMIT,
                "latest_only": True,
                "recent_only": True,
            },
        )
        retrieval_response.raise_for_status()
        chunks = retrieval_response.json().get("results", [])

    results = group_candidate_evidence(
        chunks=chunks,
        max_candidates=min(
            top_k or settings.GLOBAL_SEARCH_MAX_CANDIDATES,
            settings.GLOBAL_SEARCH_MAX_CANDIDATES,
        ),
        evidence_per_candidate=settings.EVIDENCE_PER_CANDIDATE,
    )
    return {
        "question": question,
        "count": len(results),
        "results": results,
        "message": None if results else NO_EVIDENCE_RESPONSE,
    }

