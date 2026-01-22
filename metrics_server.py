try:
    from flask import Flask, jsonify
except Exception:
    Flask = None
    jsonify = None

from metrics import metrics
from logger_config import get_logger

logger = get_logger(__name__)


def run_metrics_server(host='127.0.0.1', port=5001):
    if Flask is None:
        logger.warning('Flask not installed; metrics HTTP server not available')
        return

    app = Flask('after_sales_metrics')

    @app.route('/metrics')
    def _metrics():
        return jsonify(metrics.snapshot())

    logger.info('Starting metrics HTTP server on %s:%d', host, port)
    app.run(host=host, port=port)


if __name__ == '__main__':
    run_metrics_server()
