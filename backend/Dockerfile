FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml .
RUN pip wheel --no-cache-dir --wheel-dir /wheels .
FROM python:3.12-slim
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/* && rm -rf /wheels
COPY backend /app/backend
COPY tests /app/tests
COPY pyproject.toml /app/pyproject.toml
RUN mkdir -p /data/artifacts && chown -R app:app /app /data
USER app
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
