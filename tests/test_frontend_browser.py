import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright


STATIC_ROOT = Path(__file__).resolve().parents[1] / "frontend" / "static"


def _candidate(candidate_id, first_name, last_name):
    return {
        "candidate_id": candidate_id,
        "phone_number": "+15550101001" if candidate_id == "candidate-1" else "+15550101002",
        "first_name": first_name,
        "last_name": last_name,
        "email": f"{first_name.lower()}@example.test",
        "skills": ["AWS", "Kubernetes"],
        "experience_years": 6,
        "candidate_status": "ACTIVE",
        "profile_data": {
            "resume_profile": {
                "technologies": ["AWS", "Kubernetes"],
                "certifications": ["AWS listed credential"],
                "education": ["BSc Computer Science"],
                "employment_history": ["Cloud Engineer at Example Corp"],
            }
        },
    }


def _profile(candidate):
    return {
        "candidate": candidate,
        "resumes": [{
            "resume_id": f"resume-{candidate['candidate_id']}",
            "candidate_id": candidate["candidate_id"],
            "original_filename": "resume.docx",
            "file_extension": "docx",
            "processing_status": "COMPLETED",
            "processing_error": None,
            "uploaded_at": "2026-12-01T10:00:00Z",
            "processed_at": "2026-12-01T10:01:00Z",
        }],
    }


def test_candidate_search_profile_and_chat_browser_workflows():
    candidate_one = _candidate("candidate-1", "Mira", "Voss")
    candidate_two = _candidate("candidate-2", "Aarav", "Nolan")
    all_candidates = [
        _candidate(f"candidate-{index}", f"First{index}", f"Last{index}")
        for index in range(1, 27)
    ]
    all_candidates[0] = candidate_one
    all_candidates[1] = candidate_two
    captured = {"search": [], "compare": [], "chat": []}

    def handler(route):
        request = route.request
        parsed = urlparse(request.url)
        path = parsed.path

        if path.endswith("/health"):
            return route.fulfill(json={"status": "healthy"})
        if path.endswith("/api/v1/candidates/"):
            params = parse_qs(parsed.query)
            skip = int(params.get("skip", ["0"])[0])
            limit = int(params.get("limit", ["26"])[0])
            return route.fulfill(json=all_candidates[skip:skip + limit])
        if "/api/v1/candidates/id/" in path:
            candidate_id = path.rsplit("/", 1)[-1]
            candidate = next(item for item in all_candidates if item["candidate_id"] == candidate_id)
            return route.fulfill(json=_profile(candidate))
        if path.endswith("/api/v1/jobs/"):
            return route.fulfill(json=[])
        if path.endswith("/api/v1/chat/questions"):
            return route.fulfill(json={
                "categories": [{"category": "technology_skills", "questions": [f"Question {index}" for index in range(25)]}],
                "total": 25,
            })
        if path.endswith("/api/v1/search/candidates"):
            captured["search"].append(json.loads(request.post_data))
            return route.fulfill(json={"question": "AWS Kubernetes", "count": 2, "results": [
                {**candidate_one, "candidate_name": "Mira Voss", "rank": 1, "rank_score": 0.04, "matched_evidence": [{"candidate_id": "candidate-1", "resume_id": "resume-1", "chunk_id": "chunk-1", "section_name": "Skills", "source_text": "AWS EKS experience", "relevance_score": 0.04}]},
                {**candidate_two, "candidate_name": "Aarav Nolan", "rank": 2, "rank_score": 0.03, "matched_evidence": [{"candidate_id": "candidate-2", "resume_id": "resume-2", "chunk_id": "chunk-2", "section_name": "Experience", "source_text": "Kubernetes platform work", "relevance_score": 0.03}]},
            ]})
        if path.endswith("/api/v1/search/compare"):
            captured["compare"].append(json.loads(request.post_data))
            return route.fulfill(json={"question": "AWS Kubernetes", "count": 2, "results": [
                {**candidate_one, "candidate_name": "Mira Voss", "rank": 1, "rank_score": 0.04, "matched_evidence": []},
                {**candidate_two, "candidate_name": "Aarav Nolan", "rank": 2, "rank_score": 0.03, "matched_evidence": []},
            ]})
        if path.endswith("/api/v1/chat/"):
            captured["chat"].append(json.loads(request.post_data))
            return route.fulfill(json={
                "answer": "AWS evidence is present [C1].",
                "category": "candidate_skills",
                "grounded": True,
                "decision": "accept",
                "citations": [{
                    "citation_id": "C1", "candidate_id": "candidate-2",
                    "resume_id": "resume-candidate-2", "chunk_id": "chunk-2",
                    "section_name": "Experience", "source_text": "AWS evidence",
                }],
            })
        return route.fulfill(status=404, json={"detail": f"Unhandled test route: {path}"})

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        partial(SimpleHTTPRequestHandler, directory=str(STATIC_ROOT)),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            browser_errors = []
            observed_requests = []
            page.set_default_timeout(5000)
            page.on("pageerror", lambda error: browser_errors.append(str(error)))
            page.on("requestfailed", lambda request: browser_errors.append(f"{request.url}: {request.failure}"))
            page.on("request", lambda request: observed_requests.append(request.url))
            page.route("**/api/**", handler)
            page.route("**/health", handler)
            page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
            page.locator('.nav button[data-page="candidates"]').click()
            page.locator("#candidateRows").get_by_text("Mira Voss", exact=True).wait_for()

            page.get_by_role("button", name="Next").click()
            page.get_by_text("Page 2", exact=True).wait_for()
            page.get_by_role("button", name="Previous").click()
            page.locator("#candidateRows").get_by_text("View profile").first.click()
            page.get_by_text("AWS listed credential", exact=False).wait_for()
            page.get_by_text("listed_unverified", exact=True).wait_for()
            page.get_by_text("COMPLETED", exact=True).wait_for()
            page.get_by_role("button", name="Back to candidates").click()

            page.get_by_role("button", name="Candidate Search").click()
            page.locator("#globalQuestion").fill("Find candidates with AWS and Kubernetes")
            page.get_by_role("button", name="Search candidates").click()
            page.locator("#globalResults").get_by_text("Mira Voss", exact=True).wait_for()
            assert "phone_number" not in captured["search"][0]

            page.locator(".compareCandidate").first.check()
            page.locator(".compareCandidate").nth(1).check()
            page.get_by_role("button", name="Compare selected").click()
            page.get_by_text("Evidence grouped separately for 2 selected candidates.").wait_for()
            assert set(captured["compare"][0]["candidate_ids"]) == {"candidate-1", "candidate-2"}

            page.get_by_role("button", name="Ask AI about candidate").first.click()
            page.locator("#chatCandidate").select_option("candidate-1")
            page.wait_for_function("document.querySelector('#chatResume').options.length > 1")
            page.wait_for_function("!document.querySelector('#chatQuestionPreset').disabled")
            assert page.locator("#chatQuestionPreset option").count() == 26
            page.locator("#chatQuestionPreset").select_option("Question 0")
            assert page.locator("#chatQuestion").input_value() == "Question 0"
            page.locator("#chatResume").select_option("resume-candidate-1")
            page.locator("#chatCandidate").select_option("candidate-2")
            assert page.locator("#chatResume").input_value() == ""
            assert page.locator("#chatQuestionPreset").input_value() == ""
            page.wait_for_function("!document.querySelector('#chatQuestionPreset').disabled")
            page.locator("#chatQuestion").fill("Which AWS services are listed?")
            page.get_by_role("button", name="Send").click()
            page.get_by_text("AWS evidence is present [C1].", exact=False).wait_for()
            assert captured["chat"][-1]["question"] == "Which AWS services are listed?"
            assert captured["chat"][-1]["candidate_id"] == "candidate-2"
            assert "phone_number" not in captured["chat"][-1]
            assert browser_errors == []
            browser.close()
    finally:
        server.shutdown()
        server.server_close()