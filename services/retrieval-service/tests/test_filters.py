from app.filters import build_filter_conditions
from app.hybrid_search import diversify_candidates


def test_retrieval_filters_support_single_and_multiple_candidate_ids():
    conditions, params = build_filter_conditions(
        candidate_id="candidate-a",
        candidate_ids=["candidate-a", "candidate-b"],
        resume_id="resume-1",
        latest_only=True,
    )

    assert "rc.candidate_id = %s" in conditions
    assert "rc.candidate_id = ANY(%s::varchar[])" in conditions
    assert any("latest.resume_id" in condition for condition in conditions)
    assert params == ["candidate-a", ["candidate-a", "candidate-b"], "resume-1"]


def test_legacy_phone_filter_remains_supported():
    conditions, params = build_filter_conditions(phone_number="+15550101000")

    assert "r.phone_number = %s" in conditions
    assert params == ["+15550101000"]


def test_global_results_are_diversified_before_candidate_grouping():
    ranked = [
        {"candidate_id": "candidate-a", "chunk_id": f"a-{index}"}
        for index in range(5)
    ] + [{"candidate_id": "candidate-b", "chunk_id": "b-1"}]

    selected = diversify_candidates(ranked, top_k=4, max_per_candidate=2)

    assert [item["chunk_id"] for item in selected] == ["a-0", "a-1", "b-1"]