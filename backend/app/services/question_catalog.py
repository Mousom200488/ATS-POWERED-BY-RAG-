QUESTION_CATEGORIES = {
    "technology_skills": [
        "Find candidates with AWS experience",
        "Find candidates with Azure experience",
        "Find candidates with GCP experience",
        "Find candidates with Kubernetes experience",
        "Find candidates with Terraform experience",
    ],
    "cloud_infrastructure": [
        "Find candidates with AWS EKS experience",
        "Find candidates with AWS networking experience",
        "Find candidates with cloud migration experience",
        "Find candidates with DevOps experience",
        "Find candidates with Docker and containerization experience",
    ],
    "experience_projects": [
        "Find candidates with more than 5 years of experience",
        "Find candidates with enterprise architecture experience",
        "Find candidates with microservices experience",
        "Find candidates with disaster recovery experience",
        "Find candidates with infrastructure automation experience",
    ],
    "certifications_qualifications": [
        "Find candidates with AWS certifications",
        "Find candidates with Azure certifications",
        "Find candidates with Kubernetes certifications",
        "Find candidates with cloud architecture certifications",
        "Find candidates with relevant postgraduate qualifications",
    ],
    "candidate_evaluation": [
        "Compare candidates based on AWS experience",
        "Identify candidates suitable for a Cloud Solution Architect role",
        "Identify candidates with both AWS and Kubernetes experience",
        "Rank candidates based on Terraform and automation experience",
        "Summarize the strongest technical capabilities of each candidate",
    ],
}

MAX_CANDIDATE_RESULTS = 5

SEARCH_INTENTS = {
    "technology_skills": "TECHNOLOGY_SEARCH",
    "cloud_infrastructure": "TECHNOLOGY_SEARCH",
    "experience_projects": "EXPERIENCE_OR_PROJECT_SEARCH",
    "certifications_qualifications": "CERTIFICATION_SEARCH",
    "candidate_evaluation": "CANDIDATE_EVALUATION",
}

def get_question_catalog():
    return [
        {
            "category": category,
            "questions": questions,
        }
        for category, questions in QUESTION_CATEGORIES.items()
    ]

def get_all_questions():
    return [
        question
        for questions in QUESTION_CATEGORIES.values()
        for question in questions
    ]
