FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DATA_DIR=/app/data

WORKDIR /app

COPY requirements-dev.txt ./
RUN pip install -r requirements-dev.txt

COPY pyproject.toml README.md ./
COPY src ./src
COPY tests ./tests
COPY agent.py ./

RUN pip install --no-deps . && mkdir -p /app/data

ENTRYPOINT ["python", "agent.py"]
CMD ["repl"]
