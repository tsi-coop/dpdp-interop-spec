FROM python:3.12-slim
RUN pip install --no-cache-dir jsonschema==4.23.0 cryptography rfc3339-validator rfc3987
WORKDIR /app
COPY schemas /app/schemas
COPY conformance /app/conformance
COPY demo /app/demo
ENV DPDP_BIND=0.0.0.0 DPDP_RUN_DIR=/run/dpdp PYTHONUNBUFFERED=1
