import re


SECTION_PATTERNS = {

    "Experience": [
        r"work experience",
        r"professional experience",
        r"employment history",
        r"career history",
        r"experience"
    ],

    "Education": [
        r"educational qualifications",
        r"academic qualifications",
        r"education",
        r"academics"
    ],

    "Skills": [
        r"technical skills",
        r"core competencies",
        r"key skills",
        r"skills"
    ],

    "Certifications": [
        r"professional certifications",
        r"certifications",
        r"certificates",
        r"licenses"
    ],

    "Projects": [
        r"key projects",
        r"personal projects",
        r"projects"
    ],

    "Summary": [
        r"professional summary",
        r"profile summary",
        r"career objective",
        r"summary",
        r"objective"
    ]
}


class SectionDetector:

    def __init__(self):
        self.patterns = SECTION_PATTERNS

    def detect_section(self, heading: str) -> str:

        normalized = heading.lower().strip()

        normalized = re.sub(
            r"[^a-z0-9 ]",
            " ",
            normalized
        )

        normalized = re.sub(
            r"\s+",
            " ",
            normalized
        )

        for section, patterns in self.patterns.items():

            for pattern in patterns:

                if re.fullmatch(pattern, normalized):
                    return section

        return "General"

    def extract_sections(self, text: str):

        sections = []
        current_section = "General"
        current_lines = []

        for line in text.splitlines():

            stripped = line.strip()

            if not stripped:
                current_lines.append(line)
                continue

            detected = self.detect_section(stripped)

            if detected != "General":

                if current_lines:

                    sections.append({
                        "section": current_section,
                        "text": "\n".join(current_lines).strip()
                    })

                current_section = detected
                current_lines = []

            else:
                current_lines.append(line)

        if current_lines:

            sections.append({
                "section": current_section,
                "text": "\n".join(current_lines).strip()
            })

        return [
            section for section in sections
            if section["text"]
        ]