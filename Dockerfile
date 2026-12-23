FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /opt/toolkit
COPY pyproject.toml README.md ./
COPY toolkit/ ./toolkit/
RUN python -m pip install --no-cache-dir . \
    && useradd --uid 10001 --create-home toolkituser

USER toolkituser
ENTRYPOINT ["devops-toolkit"]
CMD ["--help"]
