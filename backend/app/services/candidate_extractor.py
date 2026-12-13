import re
from typing import Any


TECHNOLOGY_TERMS = (
    "Amazon Web Services", "AWS", "Microsoft Azure", "Azure", "GCP",
    "Google Cloud", "EKS", "AKS", "GKE", "Kubernetes", "Docker",
    "Terraform", "Ansible", "Helm", "Jenkins", "Argo CD", "Python",
    "Java", "GoLang", "C++", "C#", ".NET", "SQL", "PostgreSQL",
    "MySQL", "Oracle", "MongoDB", "Redis", "Kafka", "Spark",
    "Databricks", "Snowflake", "Linux", "Windows Server", "Lambda",
    "EC2", "S3", "RDS", "DynamoDB", "VPC", "IAM", "CloudWatch",
    "BigQuery", "Cloud Run", "CloudFormation", "CI/CD", "GitHub Actions",
    "GitLab", "React", "Node.js", "REST API", "Microservices",
)

CLOUD_TERMS = {
    "Amazon Web Services", "AWS", "Microsoft Azure", "Azure", "GCP",
    "Google Cloud", "EKS", "AKS", "GKE", "Lambda", "EC2", "S3",
    "RDS", "DynamoDB", "VPC", "IAM", "CloudWatch", "BigQuery",
    "Cloud Run", "CloudFormation",
}

SECTION_ALIASES = {
    "employment_history": {
        "experience", "work experience", "professional experience",
        "employment history", "career history", "work history",
    },
    "certifications": {
        "certification", "certifications", "certificates", "licenses",
        "professional certifications",
    },
    "education_certifications": {
        "education and certification examples",
        "education and certifications",
    },
    "education": {
        "education", "academic background", "academic qualifications",
        "educational qualifications",
    },
    "skills": {
        "skills", "technical skills", "core competencies", "expertise",
    },
}

_ALL_HEADINGS = set().union(*SECTION_ALIASES.values()) | {
    "summary", "professional summary", "profile", "projects",
    "personal details", "contact", "objective",
}
_CERTIFICATION_MARKERS = (
    "certified", "certification", "certificate", "credential", "license",
)
_EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_EXPERIENCE_RE = re.compile(
    r"(?i)\b(\d{1,2}(?:\.\d{1,2})?)\s*\+?\s+years?\s+(?:of\s+)?"
    r"(?:professional\s+)?experience\b"
)
_LABELED_EXPERIENCE_RE = re.compile(
    r"(?i)\btotal\s+experience\s*[:\-]\s*"
    r"(\d{1,2}(?:\.\d{1,2})?)\s*\+?\s*years?\b"
)
_PHONE_RE = re.compile(r"(?<!\w)(?:\+[ \t]*)?(?:\d[ \t().-]*){8,15}\d(?!\w)")
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z'’.-]*(?:\s+[A-Za-z][A-Za-z'’.-]*){1,3}$")


def _record(value: Any, source: str, method: str, confidence: float) -> dict[str, Any]:
    return {
        "value": value,
        "source_excerpt": source.strip(),
        "method": method,
        "confidence": confidence,
    }


def _heading(line: str) -> str | None:
    normalized = re.sub(r"[^a-z0-9 ]", " ", line.lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized if normalized in _ALL_HEADINGS else None


def _sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    active_section: str | None = None

    for line in lines:
        heading = _heading(line)
        if heading:
            active_section = next(
                (name for name, aliases in SECTION_ALIASES.items() if heading in aliases),
                None,
            )
            continue
        if active_section and line.strip():
            sections.setdefault(active_section, []).append(line.strip())

    return sections


def _split_name(full_name: str) -> tuple[str | None, str | None]:
    parts = full_name.strip().split()
    if len(parts) < 2:
        return (parts[0], None) if parts else (None, None)
    return " ".join(parts[:-1]), parts[-1]


def _is_certification_line(line: str) -> bool:
    normalized = line.lower()
    return any(marker in normalized for marker in _CERTIFICATION_MARKERS)


def extract_candidate_profile(text: str) -> dict[str, Any]:
    """Extract only explicit or narrowly formatted profile facts from resume text."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    sections = _sections(lines)
    provenance: dict[str, Any] = {}
    values: dict[str, Any] = {
        "first_name": None,
        "last_name": None,
        "email": None,
        "phone_number": None,
        "location": None,
        "skills": [],
        "experience_years": None,
    }

    for line in lines[:12]:
        match = re.match(r"(?i)^(?:candidate\s+)?name\s*[:\-]\s*(.+)$", line)
        candidate_name = match.group(1).strip() if match else None
        if (
            not candidate_name
            and line in lines[:3]
            and not _heading(line)
            and _NAME_RE.fullmatch(line)
        ):
            candidate_name = line
        if candidate_name:
            first_name, last_name = _split_name(candidate_name)
            values["first_name"] = first_name
            values["last_name"] = last_name
            provenance["name"] = _record(candidate_name, line, "resume_header", 0.9 if match else 0.65)
            break

    email_match = _EMAIL_RE.search(text)
    if email_match:
        values["email"] = email_match.group(0)
        provenance["email"] = _record(values["email"], email_match.group(0), "email_pattern", 0.99)

    phone_match = _PHONE_RE.search(text)
    if phone_match:
        digits = re.sub(r"\D", "", phone_match.group(0))
        if 8 <= len(digits) <= 15:
            values["phone_number"] = phone_match.group(0).strip()
            provenance["phone_number"] = _record(values["phone_number"], phone_match.group(0), "phone_pattern", 0.85)

    location_match = next(
        (
            match
            for line in lines
            if (match := re.match(r"(?i)^location\s*[:\-]\s*(.+)$", line))
        ),
        None,
    )
    if location_match:
        values["location"] = location_match.group(1).strip()
        provenance["location"] = _record(values["location"], location_match.group(0), "labeled_field", 0.9)

    experience_match = _EXPERIENCE_RE.search(text) or _LABELED_EXPERIENCE_RE.search(text)
    if experience_match:
        values["experience_years"] = float(experience_match.group(1))
        provenance["experience_years"] = _record(
            values["experience_years"], experience_match.group(0), "explicit_years_statement", 0.9
        )

    matched_terms = []
    for term in TECHNOLOGY_TERMS:
        pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            matched_terms.append(term)
    values["skills"] = matched_terms
    if matched_terms:
        provenance["skills"] = [
            _record(term, re.search(re.escape(term), text, flags=re.IGNORECASE).group(0), "technology_dictionary", 0.8)
            for term in matched_terms
        ]

    combined_education_certifications = sections.get("education_certifications", [])
    certifications = sections.get("certifications", []) + [
        line for line in combined_education_certifications if _is_certification_line(line)
    ]
    education = sections.get("education", []) + [
        line for line in combined_education_certifications if not _is_certification_line(line)
    ]

    profile_data: dict[str, Any] = {
        "employment_history": sections.get("employment_history", []),
        "certifications": certifications,
        "education": education,
        "certification_status": {
            line: "synthetic_unverified" if "synthetic" in line.lower() or "example" in line.lower()
            else "listed_unverified"
            for line in certifications
        },
        "cloud_platforms": [term for term in matched_terms if term in CLOUD_TERMS],
        "technologies": matched_terms,
        "provenance": provenance,
        "extraction_version": "heuristic-1",
    }

    for field in ("employment_history", "certifications", "education"):
        if profile_data[field]:
            provenance[field] = [
                _record(line, line, "resume_section", 0.7)
                for line in profile_data[field]
            ]

    return {**values, "profile_data": profile_data}