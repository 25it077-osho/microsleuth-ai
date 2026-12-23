"""Optional OpenTelemetry setup and structured application logging."""

import json
import logging
import os
import time


class StructuredFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra"):
            payload.update(record.extra)
        return json.dumps(payload)


def configure_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(os.getenv("MICROSLEUTH_LOG_LEVEL", "INFO"))
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def configure_tracing(app):
    if os.getenv("MICROSLEUTH_OTEL_ENABLED", "").lower() not in {"1", "true", "yes"}:
        return None
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        FastAPIInstrumentor.instrument_app(app)
        return True
    except ImportError:
        logging.getLogger(__name__).warning("OpenTelemetry packages unavailable; instrumentation disabled")
        return False


def elapsed_seconds(start):
    return round(time.perf_counter() - start, 6)
