FROM python:3.12-slim
WORKDIR /app

# Install uv 0.13.13
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv

# Set environment variables to compile bytecode and copy linked libraries
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# Copy project definition and lock file
COPY --chmod=644 pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

# Copy application
COPY --chmod=755 app/ .

# Create non-root user
RUN useradd -m appuser
USER appuser

# Set environment variables for uv virtual environment and expose port
ENV PATH="/app/.venv/bin:$PATH" \
    UVICORN_PORT=5000
EXPOSE 5000

# Start API inside uv virtual environment
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000"]
