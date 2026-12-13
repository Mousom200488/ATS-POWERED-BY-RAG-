BEGIN;

ALTER TABLE candidates
    ADD COLUMN IF NOT EXISTS candidate_id VARCHAR(64),
    ADD COLUMN IF NOT EXISTS profile_data JSONB NOT NULL DEFAULT '{}'::jsonb;

UPDATE candidates
SET candidate_id = gen_random_uuid()::text
WHERE candidate_id IS NULL OR btrim(candidate_id) = '';

ALTER TABLE candidates
    ALTER COLUMN candidate_id SET DEFAULT gen_random_uuid()::text,
    ALTER COLUMN candidate_id SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_candidates_candidate_id
    ON candidates(candidate_id);

ALTER TABLE resumes
    ADD COLUMN IF NOT EXISTS candidate_id VARCHAR(64);

UPDATE resumes AS r
SET candidate_id = c.candidate_id
FROM candidates AS c
WHERE r.phone_number = c.phone_number
  AND r.candidate_id IS NULL;

ALTER TABLE resumes
    ALTER COLUMN candidate_id SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_resumes_candidate_id'
    ) THEN
        ALTER TABLE resumes
            ADD CONSTRAINT fk_resumes_candidate_id
            FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_resumes_candidate_uploaded
    ON resumes(candidate_id, uploaded_at DESC);

ALTER TABLE resume_chunks
    ADD COLUMN IF NOT EXISTS candidate_id VARCHAR(64);

UPDATE resume_chunks AS rc
SET candidate_id = r.candidate_id
FROM resumes AS r
WHERE rc.resume_id = r.resume_id
  AND rc.candidate_id IS NULL;

ALTER TABLE resume_chunks
    ALTER COLUMN candidate_id SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_resume_chunks_candidate_id'
    ) THEN
        ALTER TABLE resume_chunks
            ADD CONSTRAINT fk_resume_chunks_candidate_id
            FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_chunks_candidate
    ON resume_chunks(candidate_id);

COMMIT;