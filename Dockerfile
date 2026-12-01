FROM node:22-bookworm-slim AS ui
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11.11-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt && mkdir -p /data && chown 65534:65534 /data
COPY backend/app backend/app
COPY experiments/benchmarks experiments/benchmarks
COPY --from=ui /build/dist frontend/dist
ENV TESTLAB_DB=/data/experiments.sqlite PYTHONDONTWRITEBYTECODE=1
USER 65534:65534
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]
