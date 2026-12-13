
-- =========================================================
-- ATS SYSTEM - FRESH DATABASE SCHEMA
-- PostgreSQL 16 + pgvector
-- Candidate identity: phone_number
-- Embedding dimension: 1024
-- =========================================================

CREATE TABLE IF NOT EXISTS candidates (
    phone_number VARCHAR(30) PRIMARY KEY,
    candidate_id VARCHAR(64) NOT NULL UNIQUE DEFAULT gen_random_uuid()::text,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    location VARCHAR(255),
    skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    profile_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    experience_years NUMERIC(5,2),
    candidate_status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_candidates_email
ON candidates (LOWER(email))
WHERE email IS NOT NULL;

CREATE TABLE IF NOT EXISTS ats_users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name VARCHAR(200) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'RECRUITER',
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS resumes (
    resume_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id VARCHAR(64) NOT NULL
        REFERENCES candidates(candidate_id),
    phone_number VARCHAR(30) NOT NULL
        REFERENCES candidates(phone_number) ON DELETE RESTRICT,
    original_filename VARCHAR(500) NOT NULL,
    stored_filename VARCHAR(500),
    storage_type VARCHAR(30) NOT NULL DEFAULT 'LOCAL',
    storage_path TEXT NOT NULL,
    file_extension VARCHAR(10) NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    checksum_sha256 CHAR(64),
    processing_status VARCHAR(30) NOT NULL DEFAULT 'UPLOADED',
    processing_error TEXT,
    extracted_text TEXT,
    parser_version VARCHAR(50),
    uploaded_by UUID REFERENCES ats_users(user_id),
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_resume_extension
        CHECK (LOWER(file_extension) IN ('pdf', 'docx')),

    CONSTRAINT chk_resume_size
        CHECK (file_size_bytes > 0),

    CONSTRAINT chk_resume_status
        CHECK (processing_status IN (
            'UPLOADED', 'PENDING', 'PROCESSING',
            'COMPLETED', 'FAILED'
        )),

    CONSTRAINT chk_resume_storage
        CHECK (storage_type IN ('LOCAL', 'S3', 'AZURE_BLOB'))
);

CREATE INDEX IF NOT EXISTS idx_resumes_phone
ON resumes(phone_number);

CREATE INDEX IF NOT EXISTS idx_resumes_candidate_uploaded
ON resumes(candidate_id, uploaded_at DESC);

CREATE INDEX IF NOT EXISTS idx_resumes_status
ON resumes(processing_status);

CREATE TABLE IF NOT EXISTS resume_chunks (
    chunk_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id VARCHAR(64) NOT NULL
        REFERENCES candidates(candidate_id),
    resume_id UUID NOT NULL
        REFERENCES resumes(resume_id) ON DELETE RESTRICT,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    token_count INTEGER NOT NULL,
    section_name VARCHAR(150),
    start_offset INTEGER,
    end_offset INTEGER,
    chunk_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    chunking_version VARCHAR(50),
    tokenizer_name VARCHAR(100),
    content_hash CHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_resume_chunk_index
        UNIQUE (resume_id, chunk_index),

    CONSTRAINT chk_chunk_token_count
        CHECK (token_count > 0),

    CONSTRAINT chk_chunk_offsets
        CHECK (
            start_offset IS NULL OR end_offset IS NULL
            OR end_offset >= start_offset
        )
);

CREATE INDEX IF NOT EXISTS idx_chunks_resume
ON resume_chunks(resume_id);

CREATE INDEX IF NOT EXISTS idx_chunks_candidate
ON resume_chunks(candidate_id);

CREATE TABLE IF NOT EXISTS chunk_embeddings (
    embedding_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id UUID NOT NULL
        REFERENCES resume_chunks(chunk_id) ON DELETE CASCADE,
    model_name VARCHAR(200) NOT NULL,
    model_version VARCHAR(100),
    embedding VECTOR(1024) NOT NULL,
    embedding_dimension INTEGER NOT NULL DEFAULT 1024,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_chunk_model
        UNIQUE (chunk_id, model_name),

    CONSTRAINT chk_embedding_dimension
        CHECK (embedding_dimension = 1024)
);

CREATE INDEX IF NOT EXISTS idx_embeddings_hnsw
ON chunk_embeddings
USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS jobs (
    job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_title VARCHAR(255) NOT NULL,
    department VARCHAR(150),
    location VARCHAR(255),
    employment_type VARCHAR(50),
    experience_min NUMERIC(5,2),
    experience_max NUMERIC(5,2),
    required_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
    job_description TEXT NOT NULL,
    job_status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    created_by UUID REFERENCES ats_users(user_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_jobs_status
ON jobs(job_status);

CREATE TABLE IF NOT EXISTS applications (
    application_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone_number VARCHAR(30) NOT NULL
        REFERENCES candidates(phone_number) ON DELETE RESTRICT,
    job_id UUID NOT NULL
        REFERENCES jobs(job_id) ON DELETE RESTRICT,
    resume_id UUID
        REFERENCES resumes(resume_id) ON DELETE SET NULL,
    application_status VARCHAR(30) NOT NULL DEFAULT 'APPLIED',
    match_score NUMERIC(5,2),
    match_explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
    assigned_recruiter_id UUID REFERENCES ats_users(user_id),
    recruiter_notes TEXT,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_status_changed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_candidate_job
        UNIQUE (phone_number, job_id)
);

CREATE INDEX IF NOT EXISTS idx_applications_candidate
ON applications(phone_number);

CREATE INDEX IF NOT EXISTS idx_applications_job
ON applications(job_id);

CREATE INDEX IF NOT EXISTS idx_applications_status
ON applications(application_status);

CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id UUID REFERENCES ats_users(user_id),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id UUID,
    event_status VARCHAR(30) NOT NULL DEFAULT 'SUCCESS',
    event_description TEXT,
    event_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    request_id VARCHAR(150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_created
ON audit_logs(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_resource
ON audit_logs(resource_type, resource_id);
