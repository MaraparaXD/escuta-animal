FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.5 /uv /uvx /bin/
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY backend ./backend
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH" DATA_DIR=/app/data IMAGEIO_FFMPEG_EXE=/usr/bin/ffmpeg
RUN useradd --uid 10001 --create-home escuta && mkdir -p /app/data && chown escuta:escuta /app/data
USER escuta
EXPOSE 8000
CMD ["sh", "backend/start.sh"]
