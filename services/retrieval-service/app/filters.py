from typing import Any, Optional


def build_filter_conditions(
    candidate_id: Optional[str] = None,
    candidate_ids: Optional[list[str]] = None,
    phone_number: Optional[str] = None,
    resume_id: Optional[str] = None,
    section_name: Optional[str] = None,
    latest_only: bool = False,
    recent_only: bool = False,
) -> tuple[list[str], list[Any]]:
    """
    Build safe, parameterized metadata filters.

    This ATS POC uses a single-tenant database.
    Candidate IDs are the stable identity filter. phone_number remains
    available for clients using the previous API contract.
    """

    conditions: list[str] = []
    params: list[Any] = []

    conditions.append("r.processing_status = 'COMPLETED'")

    if recent_only:
        conditions.append(
            "r.uploaded_at >= CURRENT_TIMESTAMP - INTERVAL '6 months'"
        )

    if latest_only:
        conditions.append(
            "r.resume_id = ("
            "SELECT latest.resume_id FROM resumes latest "
            "WHERE latest.candidate_id = r.candidate_id "
            "AND latest.processing_status = 'COMPLETED' "
            "ORDER BY latest.processed_at DESC NULLS LAST, latest.uploaded_at DESC "
            "LIMIT 1)"
        )

    if candidate_id is not None:
        conditions.append("rc.candidate_id = %s")
        params.append(candidate_id)

    if candidate_ids:
        conditions.append("rc.candidate_id = ANY(%s::varchar[])")
        params.append(candidate_ids)

    if phone_number is not None:
        conditions.append("r.phone_number = %s")
        params.append(phone_number)

    if resume_id is not None:
        conditions.append("rc.resume_id = %s")
        params.append(resume_id)

    if section_name is not None:
        conditions.append("rc.section_name = %s")
        params.append(section_name)

    return conditions, params
