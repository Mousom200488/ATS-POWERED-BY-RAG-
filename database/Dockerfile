FROM pgvector/pgvector:pg16

ENV POSTGRES_DB=atsdb
ENV POSTGRES_USER=ats_admin

COPY init/01_extensions.sql /docker-entrypoint-initdb.d/01_extensions.sql
COPY init/02_ats_schema.sql /docker-entrypoint-initdb.d/02_ats_schema.sql