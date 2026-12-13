import re
from typing import Any


OUT_OF_SCOPE_RESPONSE = "Sorry, this is not in my scope."


# Explicit ATS workflow and application-related phrases.
ATS_TERMS = {
    "resume_evaluation": [
        "resume",
        "resumes",
        "cv",
        "curriculum vitae",
        "rate this profile",
        "rate this resume",
        "evaluate candidate",
        "evaluate resume",
        "evaluate candidate profile",
        "candidate profile",
        "candidate's profile",
        "candidate resume",
        "resume analysis",
        "resume evaluation",
        "resume summary",
        "resume review",
    ],

    "candidate_search": [
        "find candidates",
        "search candidates",
        "identify candidates",
        "candidates with",
        "shortlist",
        "candidate search",
        "candidate database",
        "candidate list",
        "candidate information",
    ],

    "candidate_comparison": [
        "compare candidates",
        "rank candidates",
        "suitable for a cloud solution architect role",
        "strongest technical capabilities of each candidate",
        "summarize the strongest technical capabilities",
        "candidate comparison",
        "compare applicants",
        "rank applicants",
    ],

    "candidate_experience": [
        "experience",
        "years of experience",
        "work experience",
        "professional experience",
        "employment history",
        "work history",
        "previous employment",
        "current employment",
        "previous company",
        "current company",
        "job history",
        "career history",
        "professional summary",
        "responsibilities",
        "achievements",
        "projects delivered",
        "project experience",
    ],

    "candidate_skills": [
        "skills",
        "technical skills",
        "core skills",
        "skill set",
        "technology stack",
        "technologies",
        "programming languages",
        "cloud skills",
        "technical expertise",
        "proficiency",
        "expertise",
        "tools used",
        "platform experience",
    ],

    "certification_analysis": [
        "certification",
        "certifications",
        "aws certified",
        "azure certified",
        "professional certification",
        "certified solutions architect",
        "cloud certification",
        "certification status",
    ],

    "job_matching": [
        "job description",
        "job matching",
        "match candidates",
        "required skills",
        "job requirement",
        "job requirements",
        "job role",
        "job position",
        "job suitability",
        "candidate fit",
        "matching score",
        "job fit",
    ],

    "recruitment": [
        "recruitment",
        "hiring",
        "interview",
        "applicant tracking",
        "recruiter",
        "applicant",
        "applicants",
        "recruitment pipeline",
        "hiring pipeline",
        "screening candidates",
        "candidate screening",
    ],

    "ats_workflow": [
        "ingestion workflow",
        "resume ingestion",
        "resume processing",
        "document parsing",
        "resume upload",
        "upload resume",
        "parse document",
        "parse resume",
        "candidate onboarding",
    ],

    "ats_architecture": [
        "ats architecture",
        "rag architecture",
        "microservices architecture",
    ],

    "ats_implementation": [
        "fastapi",
        "postgresql",
        "pgvector",
        "docker",
        "kubernetes",
        "ollama",
        "embedding model",
        "chunking",
        "retrieval",
        "llm gateway",
        "grounding validator",
    ],

    "ats_troubleshooting": [
        "parsing failed",
        "ingestion failed",
        "troubleshoot ats",
        "retrieval issue",
        "backend error",
        "resume processing error",
    ],

    "ats_security": [
        "ats security",
        "candidate data security",
        "resume privacy",
        "access control",
        "tenant isolation",
        "candidate privacy",
    ],

    "ats_features": [
        "supported features",
        "ats capabilities",
        "what can this ats do",
    ],

    "ats_domain": [
        "resume", "resumes", "cv", "candidate", "candidates",
        "applicant", "applicants", "recruiter", "recruitment", "hiring",
        "job description", "jd", "job profile", "job role", "job opening",
        "vacancy", "shortlisting", "screening", "candidate search",
        "talent acquisition", "candidate matching", "candidate ranking",
        "candidate comparison", "candidate profile", "candidate evaluation",
        "technical assessment", "professional experience", "work experience",
        "employment history", "skills", "certification", "qualification",
        "education", "notice period", "availability", "career history",
        "project experience",
    ],
}


# Common technical skills and platforms appearing in resumes.
TECHNOLOGY_TERMS = [
    "cloud",
    "aws",
    "amazon web services",
    "azure",
    "gcp",
    "google cloud",
    "eks",
    "ecs",
    "ec2",
    "s3",
    "lambda",
    "rds",
    "dynamodb",
    "vpc",
    "iam",
    "terraform",
    "ansible",
    "kubernetes",
    "docker",
    "jenkins",
    "argocd",
    "helm",
    "python",
    "java",
    "golang",
    "go language",
    "c++",
    "sql",
    "postgresql",
    "mysql",
    "oracle",
    "mongodb",
    "redis",
    "kafka",
    "microservices",
    "serverless",
    "devops",
    "sre",
    "networking",
    "cybersecurity",
    "security",
    "linux",
    "windows server",
    "cloud advisor",
    "cloud adviser",
    "cloud advisory",
    "cloud consulting",
    "cloud strategy",
    "cloud governance",
    "cloud architecture",
    "cloud solution architecture",
    "cloud system design",
    "cloud migration",
    "cloud modernization",
    "cloud transformation",
    "cloud native",
    "hybrid cloud",
    "multi-cloud",
    "system design",
    "distributed systems design",
    "enterprise architecture",
    "infrastructure design",
    "infrastructure as code",
    "finops",
    "mlops",
    "observability",
    "disaster recovery",
    "high availability",
    "load balancing",
    "ci/cd",
    "machine learning",
    "artificial intelligence",
    "generative ai",
    "rag",
]

# Common technical job titles are valid resume-search keywords too.
# Include common shorthand seen in recruiter queries.
PROFESSIONAL_ROLE_TERMS = [
    "cloud architect",
    "cloud solutions architect",
    "solutions architect",
    "cloud engineer",
    "cloud engg",
    "cloud engineering",
    "devops engineer",
    "platform engineer",
    "site reliability engineer",
    "software engineer",
    "data engineer",
    "data architect",
    "network engineer",
    "network architect",
    "security engineer",
    "security architect",
    "cybersecurity engineer",
    "infrastructure engineer",
    "systems engineer",
    "systems architect",
    "cloud administrator",
    "cloud consultant",
    "cloud advisor",
    "cloud adviser",
    "cloud strategist",
    "enterprise architect",
    "cloud platform engineer",
    "cloud security engineer",
    "cloud operations engineer",
    "cloud support engineer",
    "cloud migration lead",
    "lead site reliability engineer",
    "associate cloud engineer",
    "aws cloud engineer",
    "azure cloud engineer",
    "multi-cloud devops engineer",
    "machine learning engineer",
    "ai engineer",
    "database administrator",
]

# Cloud providers and platform services.
CLOUD_PLATFORM_TERMS = [
    "amazon web services", "aws", "ec2", "s3", "ebs", "efs", "vpc",
    "iam", "kms", "cloudwatch", "cloudtrail", "route 53", "elb", "alb",
    "nlb", "auto scaling", "lambda", "api gateway", "dynamodb", "rds",
    "aurora", "rds aurora global", "redshift", "eks", "ecs", "fargate", "ecr", "sqs", "sns",
    "eventbridge", "step functions", "transit gateway", "direct connect",
    "cloudfront", "waf", "shield", "guardduty", "security hub",
    "organizations", "control tower", "aws backup", "elastic disaster recovery",
    "aws systems manager", "cost explorer", "savings plans", "aws outposts",
    "migration hub", "application migration service", "migration evaluator",
    "datasync", "snowball", "glue", "athena", "emr", "sagemaker",
    "microsoft azure", "azure", "virtual machines", "vm", "vnet", "nsg",
    "azure firewall", "azure load balancer", "application gateway",
    "azure kubernetes service", "aks", "azure container instances", "aci",
    "azure functions", "app service", "blob storage", "azure files", "azure sql",
    "cosmos db", "entra id", "azure ad", "key vault", "defender for cloud",
    "microsoft sentinel", "azure monitor", "log analytics", "azure migrate",
    "azure site recovery", "expressroute", "azure policy", "management groups",
    "landing zone", "bicep", "arm templates", "azure devops", "azure stack hci", "data factory",
    "synapse analytics", "databricks", "power bi", "google cloud platform", "google cloud",
    "gcp", "compute engine", "gce", "cloud storage", "gcs", "cloud iam", "gke",
    "google kubernetes engine", "anthos", "cloud run", "cloud functions", "bigquery",
    "cloud sql", "spanner", "pub/sub", "cloud cdn", "cloud load balancing",
    "cloud armor", "cloud dns", "cloud vpn", "interconnect", "cloud monitoring",
    "cloud logging", "cloud build", "artifact registry", "vertex ai", "dataflow",
    "dataproc", "composer", "pub sub", "api management", "container registry",
    "acr", "route53", "vmware", "vmware cloud",
]

INFRASTRUCTURE_DEVOPS_TERMS = [
    "docker", "kubernetes", "k8s", "containerization", "container orchestration",
    "helm", "podman", "karpenter", "kubelet", "kubeadm", "kubectl", "ingress",
    "service mesh", "istio", "terraform", "terragrunt", "opentofu", "cloudformation", "pulumi",
    "cdk", "jenkins", "github actions", "gitlab ci", "argocd", "fluxcd", "ansible",
    "chef", "puppet", "saltstack", "prometheus", "grafana", "datadog", "dynatrace",
    "new relic", "elk", "opensearch", "git", "github", "gitlab", "bitbucket",
    "linux", "ubuntu", "red hat", "rhel", "windows server", "bash", "powershell",
    "shell scripting", "ci/cd", "configuration management", "monitoring",
    "version control", "scripting", "devops", "sre", "platform engineering",
]

ARCHITECTURE_MIGRATION_TERMS = [
    "cloud architecture", "enterprise architecture", "solution architecture",
    "solutions architecture", "infrastructure architecture", "technical architecture",
    "application architecture", "hybrid cloud", "multi-cloud", "public cloud",
    "private cloud", "on-premises infrastructure", "data centre", "data center",
    "cloud migration", "workload migration", "application migration", "database migration",
    "rehosting", "replatforming", "refactoring", "repurchasing", "retiring", "retaining",
    "relocating", "7 rs migration strategy", "well-architected framework",
    "hub spoke", "hub-and-spoke",
    "high availability", "fault tolerance", "scalability", "resilience",
    "disaster recovery", "business continuity", "backup and recovery",
    "multi-region architecture", "multi-az architecture", "active-active", "active-passive",
    "rto", "rpo", "dr strategy", "capacity planning", "performance optimization",
    "cost optimization", "finops", "tco", "cloud security", "zero trust",
    "network segmentation", "rbac", "encryption", "compliance", "governance",
    "cloud advisor", "cloud adviser", "cloud advisory", "cloud consulting",
    "cloud strategy", "cloud modernization", "cloud transformation", "cloud native",
    "system design", "cloud system design", "distributed systems design",
    "infrastructure design", "infrastructure as code", "landing zone",
]

NETWORK_SECURITY_TERMS = [
    "tcp/ip", "udp", "dns", "dhcp", "http", "https", "tls", "ssl", "vpn",
    "ipsec", "bgp", "ospf", "nat", "pat", "vlan", "vxlan", "cidr", "subnetting",
    "routing", "switching", "firewall", "proxy", "load balancer", "reverse proxy",
    "private link", "private endpoint", "peering", "site-to-site vpn", "sd-wan",
    "network security", "rbac", "abac", "mfa", "sso", "oauth", "oidc", "saml",
    "active directory", "hsm", "secrets management", "vault", "encryption at rest",
    "encryption in transit", "siem", "soar", "edr", "xdr", "cis benchmark", "iso 27001",
    "soc 2", "pci dss", "gdpr", "vulnerability assessment", "penetration testing",
    "threat detection", "cissp", "cism", "ccsp", "ceh",
]

DATA_PLATFORM_TERMS = [
    "postgresql", "mysql", "microsoft sql server", "oracle database", "mongodb",
    "cassandra", "dynamodb", "redis", "elasticsearch", "opensearch", "pgvector",
    "vector database", "sql", "nosql", "data warehouse", "data lake", "data lakehouse",
    "etl", "elt", "data pipeline", "apache kafka", "kafka", "apache spark", "spark",
    "airflow", "snowflake", "databricks", "redshift", "bigquery", "data modelling",
    "data modeling", "database administration", "replication", "partitioning", "indexing",
    "query optimization",
]

AI_RAG_TERMS = [
    "artificial intelligence", "machine learning", "deep learning", "generative ai",
    "large language model", "llm", "rag", "retrieval augmented generation", "embedding",
    "vector embedding", "semantic search", "vector search", "hybrid search", "chunking",
    "tokenization", "context window", "context builder", "prompt engineering", "grounding",
    "hallucination detection", "reranking", "similarity search", "cosine similarity",
    "transformers", "hugging face", "langchain", "llamaindex", "ollama", "qwen", "gpt",
    "claude", "gemini", "fine-tuning", "inference", "model quantization", "mcp",
    "model context protocol", "agentic ai",
]

CERTIFICATION_EDUCATION_TERMS = [
    "aws certified solutions architect", "aws certified cloud practitioner",
    "sa associate", "sa professional", "saa-c03", "clf-c02",
    "sysops administrator", "sysops administrator associate", "devops engineer", "security specialty",
    "azure administrator associate", "azure solutions architect expert",
    "azure security engineer", "azure devops engineer", "azure fundamentals",
    "az-305", "az-104", "az-900", "az-400", "associate cloud engineer",
    "professional cloud architect", "professional cloud devops engineer", "cka", "ckad",
    "certified kubernetes administrator", "certified kubernetes application developer",
    "aws certified devops engineer", "terraform associate", "b.tech", "b.e.", "m.tech", "m.e.", "mca", "msc",
    "mba", "phd", "degree", "graduate", "postgraduate", "university",
]

# These words support recruiter intent in short multi-keyword searches; they
# do not independently make a general question ATS-specific.
RECRUITER_INTENT_TERMS = [
    "find", "search", "identify", "show", "list", "discover", "filter", "having",
    "with", "possessing", "more than", "less than", "above", "below", "rank", "top",
    "best", "highest", "strongest", "shortlist", "compare", "contrast", "difference",
    "versus", "vs", "summarize", "overview", "describe", "highlight", "years",
    "worked", "employment", "project", "expertise", "proficiency", "technologies",
    "hands-on", "certified", "credential", "qualification", "upload", "parse", "extract",
    "process", "view", "download", "delete",
]

ALL_KEYWORD_TERMS = [
    *TECHNOLOGY_TERMS,
    *PROFESSIONAL_ROLE_TERMS,
    *CLOUD_PLATFORM_TERMS,
    *INFRASTRUCTURE_DEVOPS_TERMS,
    *ARCHITECTURE_MIGRATION_TERMS,
    *NETWORK_SECURITY_TERMS,
    *DATA_PLATFORM_TERMS,
    *AI_RAG_TERMS,
    *CERTIFICATION_EDUCATION_TERMS,
]


def _matches_term(text: str, term: str) -> bool:
    """Match a complete technology or phrase, not a partial word."""
    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(term.lower())
        + r"(?![a-z0-9])"
    )
    return bool(re.search(pattern, text))


def _is_keyword_combination(text: str) -> bool:
    """Accept compact, reordered combinations of known ATS keywords."""
    tokens = re.findall(r"[a-z0-9+#.]+", text.lower())
    if len(tokens) < 2:
        return False

    all_terms = [
        *ALL_KEYWORD_TERMS,
        *RECRUITER_INTENT_TERMS,
        *(term for terms in ATS_TERMS.values() for term in terms),
    ]
    known_words = {
        token
        for term in all_terms
        for token in re.findall(r"[a-z0-9+#.]+", term.lower())
    }
    connectors = {"and", "or", "with", "in", "on", "for", "&", "+"}
    meaningful = [token for token in tokens if token not in connectors]

    return (
        len(meaningful) >= 2
        and all(token in known_words for token in meaningful)
    )


def check_scope(question: str) -> dict[str, Any]:

    if not isinstance(question, str) or not question.strip():
        return {
            "allowed": False,
            "category": "out_of_scope",
            "response": OUT_OF_SCOPE_RESPONSE,
        }

    normalized_text = re.sub(
        r"\s+",
        " ",
        question.lower(),
    ).strip()

    # Normalize surrounding punctuation for keyword-only searches.
    keyword_text = normalized_text.strip(" \t\r\n?!.,:;\"'`")

    # 1. Explicit ATS category matching.
    for category, terms in ATS_TERMS.items():
        if any(_matches_term(normalized_text, term) for term in terms):
            return {
                "allowed": True,
                "category": category,
            }

    # Do not treat general technology questions as resume queries just
    # because they mention several recognized terms.
    general_question_cues = (
        "what is ",
        "what are ",
        "explain ",
        "define ",
        "how does ",
        "how do ",
        "why is ",
        "why does ",
        "tutorial",
        "guide to ",
    )
    if any(cue in normalized_text for cue in general_question_cues):
        return {
            "allowed": False,
            "category": "out_of_scope",
            "response": OUT_OF_SCOPE_RESPONSE,
        }

    if _is_keyword_combination(normalized_text):
        return {
            "allowed": True,
            "category": "candidate_keyword_combination",
        }

    # 2. Detect a recognized technology.
    matched_technology = any(
        _matches_term(normalized_text, term)
        for term in ALL_KEYWORD_TERMS
    )

    matched_role = any(
        _matches_term(normalized_text, term)
        for term in PROFESSIONAL_ROLE_TERMS
    )

    if not matched_technology and not matched_role:
        return {
            "allowed": False,
            "category": "out_of_scope",
            "response": OUT_OF_SCOPE_RESPONSE,
        }

    # 3. A single recognized technology is a valid resume-search
    # keyword. It is not a request for general technology education.
    exact_keyword = any(
        keyword_text == term.lower()
        for term in ALL_KEYWORD_TERMS
    )

    if exact_keyword:
        return {
            "allowed": True,
            "category": (
                "candidate_role_keyword"
                if matched_role
                else "candidate_technology_keyword"
            ),
        }

    # 4. Technology + resume-analysis context.
    candidate_context = [
        "candidate",
        "candidates",
        "applicant",
        "applicants",
        "resume",
        "resumes",
        "cv",
        "profile",
        "profiles",
        "experience",
        "experiences",
        "skill",
        "skills",
        "project",
        "projects",
        "certification",
        "certifications",
        "worked with",
        "worked on",
        "proficient",
        "expertise",
        "background",
        "employment",
        "how many years",
        "does this person",
        "has this person",
        "has the candidate",
        "does the candidate",
        "find candidates",
        "search candidates",
        "compare",
        "rank",
        "shortlist",
        "interview",
        "screening",
        "role",
        "job title",
        "engineer",
        "engineering",
        "architect",
        "administrator",
        "consultant",
    ]

    has_candidate_context = any(
        _matches_term(normalized_text, term)
        for term in candidate_context
    )

    if has_candidate_context:
        return {
            "allowed": True,
            "category": "candidate_technical_analysis",
        }

    # 5. A technology mentioned in a general question does not
    # automatically make that question an ATS resume query.
    return {
        "allowed": False,
        "category": "out_of_scope",
        "response": OUT_OF_SCOPE_RESPONSE,
    }
