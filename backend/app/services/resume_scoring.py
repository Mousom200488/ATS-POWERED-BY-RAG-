import re
from typing import Any


SIGNAL_LABELS = {
    "relevance": "Relevant evidence",
    "hands_on": "Hands-on work",
    "complexity": "Complexity and scale",
    "ownership": "Ownership",
    "impact": "Results and impact",
}

SIGNALS = (
    ("relevance", "Relevant evidence"),
    ("hands_on", "Hands-on work"),
    ("complexity", "Complexity and scale"),
    ("ownership", "Ownership"),
    ("impact", "Results and impact"),
)

CATEGORIES: tuple[dict[str, Any], ...] = (
    {
        "key": "aws",
        "label": "AWS",
        "terms": (
            "AWS", "Amazon Web Services", "EC2", "S3", "EKS", "ECS",
            "Lambda", "RDS", "DynamoDB", "CloudFormation",
            "CloudWatch", "Route 53", "KMS", "SQS", "SNS", "SageMaker",
            "Bedrock", "AWS Organizations", "AWS Control Tower",
        ),
    },
    {
        "key": "azure",
        "label": "Azure",
        "terms": (
            "Azure", "Microsoft Azure", "Azure DevOps", "AKS",
            "Azure Kubernetes Service", "Entra ID", "Azure AD",
            "Azure Active Directory", "Azure Functions", "Azure SQL",
            "Cosmos DB", "Blob Storage", "ARM templates", "Bicep",
            "Key Vault", "Data Factory", "Synapse", "App Service",
            "Azure Monitor", "VNet", "Azure OpenAI",
        ),
    },
    {
        "key": "gcp",
        "label": "GCP",
        "terms": (
            "GCP", "Google Cloud", "Google Cloud Platform", "GKE",
            "BigQuery", "Cloud Run", "Cloud Functions", "Compute Engine",
            "Cloud Storage", "Cloud SQL", "Pub/Sub", "Vertex AI",
            "Google Kubernetes Engine", "Cloud Build", "Cloud Spanner",
        ),
    },
    {
        "key": "devops",
        "label": "DevOps",
        "terms": (
            "DevOps", "CI/CD", "Jenkins", "GitHub Actions", "GitLab CI",
            "Azure Pipelines", "Terraform", "Ansible", "Kubernetes",
            "Docker", "Helm", "Argo CD", "Prometheus", "Grafana",
            "OpenTelemetry", "SRE", "infrastructure as code", "IaC",
            "continuous integration", "continuous delivery",
        ),
    },
    {
        "key": "ai",
        "label": "AI",
        "terms": (
            "AI", "artificial intelligence", "ML", "machine learning", "GenAI",
            "generative AI", "LLM", "large language model", "RAG",
            "retrieval augmented generation", "vector database", "MLOps",
            "NLP", "natural language processing", "deep learning",
            "PyTorch", "TensorFlow", "model deployment", "prompt engineering",
            "AI agent", "OpenAI", "fine tuning", "fine-tuning", "computer vision",
        ),
    },
    {
        "key": "networking_security",
        "label": "Networking & Security",
        "terms": (
            "networking", "TCP/IP", "VPC", "VNet", "subnet", "routing",
            "BGP", "DNS", "VPN", "firewall", "load balancer", "security",
            "IAM", "identity", "zero trust", "encryption", "TLS", "SIEM",
            "SOC", "WAF", "IDS", "IPS", "NACL", "security groups",
            "penetration testing", "incident response", "threat detection",
            "network security", "security architecture",
        ),
    },
    {
        "key": "presales",
        "label": "Pre-sales",
        "terms": (
            "pre-sales", "presales", "sales engineer", "sales engineering",
            "customer discovery", "requirements gathering", "RFP", "RFI",
            "proof of concept", "PoC", "demo", "demonstration",
            "technical proposal", "solution proposal", "cost estimate",
            "sizing", "customer workshop", "technical presentation",
            "sales demo", "customer demo", "customer presentation",
            "solution consulting", "technical sales", "bid support",
        ),
    },
)

_HANDS_ON = (
    "implemented", "implementing", "configured", "configuring", "deployed",
    "deploying", "migrated", "migrating", "built", "building", "operated",
    "operating", "automated", "automating", "administered", "engineered",
    "developed", "troubleshot", "troubleshooting", "secured", "monitored",
    "optimized", "optimised", "orchestrated", "integrated", "maintained",
    "provisioned", "delivered", "trained", "fine-tuned", "fine tuned",
    "presented", "demonstrated", "conducted discovery", "responded to",
    "authored", "created",
)

_COMPLEXITY = (
    "production", "enterprise", "multi-region", "multi region", "cross-region",
    "cross region", "large-scale", "large scale", "high availability",
    "disaster recovery", "mission-critical", "mission critical", "regulated",
    "global", "distributed", "at scale", "multiple accounts", "multi-account",
    "multi account", "thousands", "millions", "24/7", "24x7", "architecture",
    "highly available", "zero downtime", "cluster",
)

_OWNERSHIP = (
    "led", "owned", "architected", "designed", "principal", "technical lead",
    "team lead", "managed", "directed", "established", "drove", "accountable",
    "responsible for", "mentored", "defined strategy", "set the roadmap",
)

_SHARED_OWNERSHIP = (
    "assisted", "supported", "contributed", "collaborated", "participated",
    "worked with", "part of a team",
)

_OUTCOME = (
    "reduced", "increased", "improved", "saved", "accelerated", "decreased",
    "lowered", "raised", "eliminated", "achieved", "boosted", "cut",
    "delivered savings", "improved reliability", "improved performance",
)

_METRIC = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:%|percent|x|hours?|days?|weeks?|months?|"
    r"years?|ms|milliseconds?|seconds?|TB|GB|MB|million|billion|users?|"
    r"customers?|servers?|workloads?|applications?|regions?)(?![A-Za-z0-9])|"
    r"\$\s?\d|\b\d{2,}\s+(?:systems|projects|teams|accounts|clusters)\b)",
    re.IGNORECASE,
)


def _contains_term(text: str, term: str) -> bool:
    return bool(re.search(
        rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])",
        text,
        re.IGNORECASE,
    ))


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(_contains_term(text, term) for term in terms)


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|[\r\n]+|\s*[•▪●]\s*", text)
    return [re.sub(r"\s+", " ", part).strip(" \t|-") for part in parts if part.strip(" \t|-")]


def _signal(key: str, score: int, evidence: str) -> dict[str, Any]:
    return {
        "key": key,
        "label": SIGNAL_LABELS[key],
        "score": score,
        "evidence": evidence[:320] if evidence else "No matching resume evidence found.",
    }


def _score_category(category: dict[str, Any], sentences: list[str]) -> dict[str, Any]:
    matched: list[tuple[str, list[str]]] = []
    for sentence in sentences:
        terms = [term for term in category["terms"] if _contains_term(sentence, term)]
        if terms:
            matched.append((sentence, terms))

    if not matched:
        signals = [_signal(key, 0, "") for key, _ in SIGNALS]
        return {
            "key": category["key"],
            "label": category["label"],
            "score": 0,
            "signals": signals,
            "evidence_status": "not_evidenced",
        }

    all_terms = {term.lower() for _, terms in matched for term in terms}
    relevance_score = min(2, len(all_terms))
    relevance_evidence = matched[0][0]

    hands_on_sentences = [s for s, _ in matched if _contains_any(s, _HANDS_ON)]
    hands_on_verbs = {
        verb.lower()
        for sentence in hands_on_sentences
        for verb in _HANDS_ON
        if _contains_term(sentence, verb)
    }
    hands_on_score = 2 if len(hands_on_verbs) >= 2 else (1 if hands_on_verbs else 0)

    complexity_sentences = [s for s, _ in matched if _contains_any(s, _COMPLEXITY)]
    complexity_markers = {
        marker.lower()
        for sentence in complexity_sentences
        for marker in _COMPLEXITY
        if _contains_term(sentence, marker)
    }
    complexity_score = 2 if len(complexity_markers) >= 2 else (1 if complexity_markers else 0)

    ownership_sentences = [s for s, _ in matched if _contains_any(s, _OWNERSHIP)]
    shared_ownership_sentences = [s for s, _ in matched if _contains_any(s, _SHARED_OWNERSHIP)]
    ownership_score = 2 if ownership_sentences else (1 if shared_ownership_sentences else 0)

    metric_sentences = [s for s, _ in matched if _METRIC.search(s)]
    outcome_sentences = [s for s, _ in matched if _contains_any(s, _OUTCOME)]
    impact_score = 2 if metric_sentences else (1 if outcome_sentences else 0)

    evidence_by_signal = {
        "relevance": relevance_evidence,
        "hands_on": hands_on_sentences[0] if hands_on_sentences else "",
        "complexity": complexity_sentences[0] if complexity_sentences else "",
        "ownership": ownership_sentences[0] if ownership_sentences else (
            shared_ownership_sentences[0] if shared_ownership_sentences else ""
        ),
        "impact": metric_sentences[0] if metric_sentences else (
            outcome_sentences[0] if outcome_sentences else ""
        ),
    }
    scores = {
        "relevance": relevance_score,
        "hands_on": hands_on_score,
        "complexity": complexity_score,
        "ownership": ownership_score,
        "impact": impact_score,
    }
    signals = [
        _signal(key, scores[key], evidence_by_signal[key])
        for key, _ in SIGNALS
    ]
    return {
        "key": category["key"],
        "label": category["label"],
        "score": sum(scores.values()),
        "signals": signals,
        "evidence_status": "evidenced",
    }


def score_resume_text(text: str | None) -> dict[str, Any]:
    """Compute repeatable resume scores from category-specific text evidence."""
    sentences = _sentences(text or "")
    categories = [_score_category(category, sentences) for category in CATEGORIES]
    total = sum(category["score"] for category in categories)
    return {
        "scoring_version": "evidence-rubric-v1",
        "formula": "Each category = relevance + hands-on + complexity/scale + ownership + impact (each 0–2). Overall = mean of the seven category scores.",
        "overall_score": round(total / len(categories), 1),
        "categories": categories,
    }
