FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /code/

COPY --from=ghcr.io/astral-sh/uv:0.4.15 /uv /bin/uv

ENV PATH="/code/.venv/bin:$PATH"

ENV UV_COMPILE_BYTECODE=1

ENV UV_LINK_MODE=copy

RUN --mount=type=cache,target=/root/.cache/uv \
  --mount=type=bind,source=uv.lock,target=uv.lock \
  --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
  uv sync --frozen --no-install-project

ENV PYTHONPATH=/code

COPY ./pyproject.toml ./uv.lock /code/

COPY ./app /code/app

RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync

CMD ["fastapi", "run", "--host", "0.0.0.0", "--port", "5102", "app/src/api/main.py"]