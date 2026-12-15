FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml requirements-dev.txt README.md ./
COPY src ./src
COPY tests ./tests
COPY examples ./examples

RUN pip install --no-cache-dir -r requirements-dev.txt \
    && pip install --no-cache-dir .

CMD ["python", "-m", "sales_analyser", "--help"]
