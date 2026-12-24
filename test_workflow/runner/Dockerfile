# Build separately on the designated experimental machine. Pin the resulting image ID.
FROM python:3.12-slim
WORKDIR /work
RUN python -m pip install --no-cache-dir --only-binary=:all: asgiref==3.9.2 sqlparse==0.5.5 tzdata==2025.2
USER 65534:65534
