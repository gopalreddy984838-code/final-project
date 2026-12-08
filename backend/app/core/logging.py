import logging
import sys

class ContextDefaults(logging.Filter):
    def filter(self, record):
        if not hasattr(record, "trace_span"):
            record.trace_span = "-"
        if not hasattr(record, "event_name"):
            record.event_name = "-"
        return True

def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(ContextDefaults())
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s span=%(trace_span)s event=%(event_name)s %(message)s"
    )
    handler.setFormatter(formatter)
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(logging.INFO)
