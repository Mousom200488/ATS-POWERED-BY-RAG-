import uuid


class MetadataGenerator:

    def generate(
        self,
        base_metadata,
        section,
        chunk_index,
        token_count
    ):

        return {

            "tenant_id": base_metadata.tenant_id,

            "candidate_id": base_metadata.candidate_id,

            "resume_id": base_metadata.resume_id,

            "page": base_metadata.page,

            "section": section,

            "chunk_index": chunk_index,

            "chunk_id": str(uuid.uuid4()),

            "file_name": base_metadata.file_name,

            "token_count": token_count
        }