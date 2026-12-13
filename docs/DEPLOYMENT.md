# Deployment and Migration Notes

## Required Environment

Copy `.env.example` to `.env` and set values for the local host. The Compose file requires the PostgreSQL credentials, `DATABASE_URL`, Ollama models, and LLM timeout. Search/context limits have explicit Compose defaults and are also listed in the example file.

`DATABASE_URL` is the canonical connection string used by both the FastAPI backend and retrieval service. Use the SQLAlchemy form, for example `postgresql+psycopg://atsadmin:<url-encoded-password>@postgres:5432/atsdb`. Retrieval normalizes the SQLAlchemy driver suffix for psycopg. `RETRIEVAL_DATABASE_URL` remains a compatibility fallback for direct retrieval-service deployments, but Compose does not use it.

Ollama must be reachable from Docker at `http://host.docker.internal:11434`, with the configured embedding and chat models available. Compose also expects the external Docker network `ats-network` and external PostgreSQL volume `ats-postgres-data` to exist. Resume files use the named `ats-resume-data` volume.

## Candidate Identity Migration

Fresh databases receive candidate identity and profile provenance columns from `database/init/02_ats_schema.sql`. The initialization scripts are only applied when PostgreSQL initializes an empty data directory; they are not an upgrade mechanism for an existing volume.

For an existing installation, first create and verify backups of PostgreSQL and `/app/storage/resumes`. Then apply `database/migrations/20261212_01_candidate_identity_profile.sql` to the intended ATS database. The migration is transactional and additive: it adds stable candidate IDs and profile JSON, backfills IDs for existing candidates/resumes/chunks, adds foreign keys and indexes, and does not drop tables, columns, or rows. Review the target database and migration output before deploying new application images. Do not apply it to a production volume without the required backup and operator approval.

Do not use `docker compose down -v`. Recreating application containers does not require removing PostgreSQL or resume volumes.

## API Workflows

- `POST /api/v1/search/candidates`: global hybrid search; no phone number is required.
- `POST /api/v1/search/rank`: global ranked candidate evidence.
- `POST /api/v1/search/compare`: compare evidence for the supplied candidate IDs, returned in separate candidate groups.
- `GET /api/v1/candidates/id/{candidate_id}`: candidate profile and attached resume statuses.
- `GET /api/v1/candidates/id/{candidate_id}/summary`: structured extracted profile.
- `POST /api/v1/chat/`: candidate-specific Q&A. Send `candidate_id` and optionally `resume_id`. If omitted, the latest completed resume is selected. Legacy `phone_number` requests are still accepted and resolved to a candidate ID.

## Test Commands

Run backend tests with the workspace virtual environment and `backend` on `PYTHONPATH`; run service tests with that service directory on `PYTHONPATH`. The Excel pack regression test reads expected IDs from `ATS_24_Candidate_25_Question_Test_Pack.xlsx`; its expected answers are test data and are not production logic.
