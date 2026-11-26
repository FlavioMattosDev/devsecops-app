import os
import socket
import time
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
APP_NAME = "devsecops-demo"
app = Flask(__name__)
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total de requisicoes HTTP processadas pela aplicacao",
    ["method", "endpoint", "http_status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Tempo de resposta das requisicoes HTTP em segundos",
    ["method", "endpoint"],
)
@app.before_request
def start_timer():
    """Registra o instante inicial da requisicao para calculo de latencia."""
    g.start_time = time.perf_counter()
@app.after_request
def record_metrics(response):
    """Atualiza metricas Prometheus de contagem e latencia por rota e status."""
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    # Evita que os scrapes do Prometheus poluam as metricas das rotas de negocio
    if endpoint != "/metrics":
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            http_status=str(response.status_code),
        ).inc()
        start_time = getattr(g, "start_time", None)
        if start_time is not None:
            elapsed = time.perf_counter() - start_time
            REQUEST_LATENCY.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(elapsed)
    return response
@app.route("/", methods=["GET"])
def index():
    """Endpoint principal exibindo nome da app, versao atual e hostname do container/pod."""
    return (
        jsonify(
            {
                "app": APP_NAME,
                "version": os.getenv("APP_VERSION", "v1.0.0"),
                "hostname": socket.gethostname(),
            }
        ),
        200,
    )
@app.route("/health", methods=["GET"])
def health():
    """Endpoint de healthcheck consumido pelas probes do Kubernetes."""
    return jsonify({"status": "ok"}), 200
@app.route("/metrics", methods=["GET"])
def metrics():
    """Expoe metricas no formato nativo do Prometheus."""
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)
if __name__ == "__main__":
    # Uso eventual apenas para execucao local; em container a app roda via Gunicorn
    app.run(host="127.0.0.1", port=5000, debug=False)
