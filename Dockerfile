# --- Mini App (React) build ---
FROM node:20-slim AS miniapp
WORKDIR /app/miniapp
COPY miniapp/package*.json ./
RUN npm ci
COPY miniapp/ ./
RUN npm run build

# --- Django ---
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
COPY --from=miniapp /app/miniapp/dist ./miniapp/dist

RUN useradd --create-home app && chown -R app /app
USER app
