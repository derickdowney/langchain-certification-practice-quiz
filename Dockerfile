# The whole app in one image: the built frontend, and the API under /api, on port 8080.
# It runs on AWS Lambda through the Lambda Web Adapter, and unchanged anywhere else.

FROM node:26-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# These become part of the public JavaScript. Docker warns about the key, which is expected:
# it is the browser's write-only ingest key.
ARG VITE_HONEYCOMB_API_KEY=""
ARG VITE_APP_ENV=production
ARG APP_VERSION=dev
RUN VITE_HONEYCOMB_API_KEY="$VITE_HONEYCOMB_API_KEY" \
    VITE_APP_ENV="$VITE_APP_ENV" \
    VITE_APP_VERSION="$APP_VERSION" \
    npm run build

FROM python:3.14-slim AS backend
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /bin/uv
# Lambda's disk is read-only, so Python can't save compiled files there. Compile everything now.
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev
COPY backend/ ./
RUN python -m compileall -q -x '\.venv' .

FROM python:3.14-slim
# Does nothing outside Lambda. It also compresses responses, which API Gateway can't.
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter
COPY --from=backend /app/backend /app/backend
COPY --from=frontend /app/frontend/dist /app/frontend/dist
ARG APP_VERSION=dev
ENV PATH="/app/backend/.venv/bin:$PATH" \
    APP_ENV=production \
    APP_VERSION="$APP_VERSION" \
    FRONTEND_DIR=/app/frontend/dist \
    AWS_LWA_ENABLE_COMPRESSION=true
WORKDIR /app/backend
USER nobody
EXPOSE 8080
# No access log: it would record visitors' IP addresses. Not `uv run`, which writes to the disk.
CMD ["uvicorn", "bootstrap.web:server", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]
