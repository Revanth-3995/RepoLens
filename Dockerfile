# UNTESTED: Docker daemon is not available on the current Windows build machine.
# Owners should test `docker build -t repolens:0.1.0 .` on a Docker-enabled host.
FROM python:3.11-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    git ripgrep universal-ctags make \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE requirements-export.txt ./
COPY src/ ./src/
COPY paper/ ./paper/
COPY docs/ ./docs/
COPY Makefile ./

RUN pip install --no-cache-dir ".[ui,rank,eval]" \
    && repolens doctor

EXPOSE 8765
ENTRYPOINT ["repolens"]
CMD ["demo", "--host", "127.0.0.1", "--port", "8765", "--no-browser"]
