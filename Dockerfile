FROM node:22-slim AS website
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json frontend/.npmrc ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.13-slim
RUN pip install --no-cache-dir "uv==0.9.*"
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
# Compiling Python now, not at every start, lets a sleeping free server wake up faster.
RUN uv sync --frozen --no-dev --compile-bytecode
COPY backend ./
RUN python -m compileall -q levelup
COPY --from=website /app/out /app/frontend/out
ENV PATH="/app/backend/.venv/bin:$PATH"
CMD ["sh", "-c", "exec uvicorn levelup.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
