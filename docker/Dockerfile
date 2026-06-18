FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY pyproject.toml ./
COPY src ./src
COPY templates ./templates
COPY configs ./configs

RUN pip install --upgrade pip && pip install .

EXPOSE 8000
CMD ["tsmonitor-api"]