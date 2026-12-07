FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY config/ ./config/
COPY src/ ./src/
COPY dbt_project/ ./dbt_project/
COPY dashboard/ ./dashboard/

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir .

EXPOSE 8501

CMD ["python", "-m", "src.pipeline", "--step", "all"]
