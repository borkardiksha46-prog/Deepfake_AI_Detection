FROM node:20-alpine AS frontend-build

WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8002

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY fastapi_service ./fastapi_service
COPY ml_model ./ml_model
COPY explainability ./explainability
COPY models ./models
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

EXPOSE 8002

CMD ["sh", "-c", "uvicorn fastapi_service.main:app --host 0.0.0.0 --port ${PORT}"]
