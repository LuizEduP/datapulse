# Publicação (Spec 0062): um só serviço entrega o site React e a API FastAPI.

# 1) Compila o site
FROM node:22-alpine AS site
WORKDIR /srv/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) Servidor Python, com o site já compilado
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=site /srv/frontend/dist /srv/frontend/dist

# Aplica as migrações do banco e sobe o servidor na porta informada pelo Railway.
CMD ["sh", "-c", ": \"${DATABASE_URL:?Defina a variavel DATABASE_URL}\" && alembic upgrade head && exec uvicorn app.server:server --host 0.0.0.0 --port ${PORT:-8000}"]
