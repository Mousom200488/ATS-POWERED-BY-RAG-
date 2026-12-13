from pathlib import Path

from docx import Document

from app.services.candidate_extractor import extract_candidate_profile
from app.services.profile_mapper import apply_extracted_profile


def test_extracts_supported_candidate_fields_and_provenance():
    text = """Aarav Nolan
Email: aarav@example.test
Phone: +1 (415) 555-0198
Location: San Francisco, CA
5+ years of professional experience

SKILLS
AWS, EKS, Terraform, Python

PROFESSIONAL EXPERIENCE
Cloud Architect at Example Corp, 2021-present
Designed AWS landing zones.

CERTIFICATIONS
AWS Certified Solutions Architect

EDUCATION
BSc Computer Science, Example University
"""

    profile = extract_candidate_profile(text)

    assert profile["first_name"] == "Aarav"
    assert profile["last_name"] == "Nolan"
    assert profile["email"] == "aarav@example.test"
    assert profile["phone_number"] == "+1 (415) 555-0198"
    assert profile["location"] == "San Francisco, CA"
    assert profile["experience_years"] == 5.0
    assert {"AWS", "EKS", "Terraform", "Python"}.issubset(profile["skills"])
    assert "Cloud Architect at Example Corp, 2021-present" in profile["profile_data"]["employment_history"]
    assert "AWS Certified Solutions Architect" in profile["profile_data"]["certifications"]
    assert "BSc Computer Science, Example University" in profile["profile_data"]["education"]
    assert profile["profile_data"]["provenance"]["email"]["source_excerpt"] == "aarav@example.test"
    assert profile["profile_data"]["provenance"]["experience_years"]["source_excerpt"] == "5+ years of professional experience"


def test_does_not_infer_missing_experience_or_contact_fields():
    profile = extract_candidate_profile("Alex Morgan\nBuilt internal services with Java.\n")

    assert profile["first_name"] == "Alex"
    assert profile["last_name"] == "Morgan"
    assert profile["email"] is None
    assert profile["phone_number"] is None
    assert profile["experience_years"] is None
    assert profile["profile_data"]["certifications"] == []


def test_extracts_labeled_total_experience_format():
    profile = extract_candidate_profile(
        "Rohan Kulkarni\nAWS Cloud Associate | Total Experience: 2.0 Years\n"
    )

    assert profile["experience_years"] == 2.0
    assert profile["profile_data"]["provenance"]["experience_years"]["source_excerpt"] == "Total Experience: 2.0 Years"


def test_splits_combined_education_and_certification_section():
    profile = extract_candidate_profile("""Aarav Nolan
Education and Certification Examples
BSc Computer Science - Fictional Institute of Technology, 2009
Synthetic AWS Certified Solutions Architect Example
""")

    assert profile["profile_data"]["education"] == [
        "BSc Computer Science - Fictional Institute of Technology, 2009"
    ]
    assert profile["profile_data"]["certifications"] == [
        "Synthetic AWS Certified Solutions Architect Example"
    ]
    assert profile["profile_data"]["certification_status"][
        "Synthetic AWS Certified Solutions Architect Example"
    ] == "synthetic_unverified"


def test_extracts_profile_from_available_synthetic_resume():
    resume_path = (
        Path(__file__).resolve().parents[2]
        / "test-data"
        / "SYN-CSA-001_Aarav_Nolan.docx"
    )
    document = Document(resume_path)
    text = "\n".join(
        [paragraph.text for paragraph in document.paragraphs]
        + [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    )

    profile = extract_candidate_profile(text)

    assert (profile["first_name"], profile["last_name"]) == ("Aarav", "Nolan")
    assert profile["email"]
    assert profile["phone_number"]
    assert profile["experience_years"] is not None
    assert profile["skills"]
    assert profile["profile_data"]["employment_history"]
    assert profile["profile_data"]["education"]
    assert profile["profile_data"]["certifications"]


def test_profile_mapper_preserves_manual_values_and_phone_identity():
    candidate = type("Candidate", (), {
        "candidate_id": "candidate-123",
        "phone_number": "+15550101000",
        "first_name": "Mira",
        "last_name": "Voss",
        "email": "manual@example.test",
        "location": None,
        "skills": [],
        "experience_years": None,
        "profile_data": {},
    })()
    extracted = extract_candidate_profile(
        "Aarav Nolan\nEmail: resume@example.test\nPhone: +15550101002\n"
        "6 years of experience\nAWS and Terraform\n"
    )

    apply_extracted_profile(
        candidate,
        extracted,
        resume_id=__import__("uuid").uuid4(),
        filename="resume.docx",
        email_available=False,
    )

    assert candidate.candidate_id == "candidate-123"
    assert candidate.phone_number == "+15550101000"
    assert candidate.first_name == "Mira"
    assert candidate.last_name == "Voss"
    assert candidate.email == "manual@example.test"
    assert candidate.experience_years == 6.0
    assert candidate.skills
    assert candidate.profile_data["resume_profile"]["phone_number"] == "+15550101002"