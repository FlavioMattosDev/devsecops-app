# --- Estagio 1: Builder (instala dependencias de producao em virtualenv isolado) ---
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# --- Estagio 2: Runtime (imagem final minima, nao-root e compativel com rootfs read-only) ---
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    APP_VERSION="v1.0.0"

WORKDIR /app

# Cria grupo e usuario nao-root com UID/GID 10001 (alinhado ao securityContext do K8s)
RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid 10001 --shell /usr/sbin/nologin --no-create-home appuser

# Copia o virtualenv pronto e o codigo da aplicacao
COPY --from=builder /opt/venv /opt/venv
COPY --chown=10001:10001 app.py ./

USER 10001:10001

EXPOSE 5000

# Healthcheck nativo sem precisar instalar curl/wget na imagem
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)" || exit 1

# 1 worker + 4 threads mantem metricas Prometheus consistentes em memoria
# --worker-tmp-dir /tmp garante compatibilidade com readOnlyRootFilesystem: true
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--worker-tmp-dir", "/tmp", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
