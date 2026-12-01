FROM python:3.12-slim AS builder

WORKDIR /build

RUN pip wheel --no-cache-dir \
    --wheel-dir /wheels \
    --index-url https://download.pytorch.org/whl/cpu \
    torch

COPY pyproject.toml .
COPY src/ src/

RUN pip wheel --no-cache-dir \
    --find-links /wheels \
    --wheel-dir /wheels \
    /wheels/torch-*.whl .

FROM python:3.12-slim

WORKDIR /app

RUN useradd --create-home --uid 10001 gazette

COPY --from=builder /wheels /wheels

RUN pip install --no-cache-dir \
    --no-index --find-links /wheels \
    /wheels/torch-*.whl \
    /wheels/m2ops_cpd-*.whl \
    && pip check \
    && rm -rf /wheels

RUN mkdir /app/data && chown gazette:gazette /app/data

USER gazette

CMD ["python", "-m", "gazette"]
