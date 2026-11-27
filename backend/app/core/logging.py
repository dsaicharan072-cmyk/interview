import logging
import re
import sys
from typing import Any, Dict

# Redaction patterns for secrets, tokens, passwords, and transcripts
SENSITIVE_PATTERNS = [
    re.compile(r"(password|secret|token|key|authorization|bearer)\s*[:=]\s*['\"]?([^'\"\s]+)['\"]?", re.IGNORECASE),
    re.compile(r"(transcript|utterance|code)\s*[:=]\s*['\"]?([^'\"\n]+)['\"]?", re.IGNORECASE),
]


class SensitiveDataFilter(logging.Filter):
    """
    Filter to scrub secrets, passwords, tokens, and candidate transcripts
    from logs to adhere strictly to SPEC §16 privacy requirements.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for pattern in SENSITIVE_PATTERNS:
                record.msg = pattern.sub(r"\1=[REDACTED]", record.msg)
        if isinstance(record.args, dict):
            scrubbed_args = {}
            for k, v in record.args.items():
                if any(s in k.lower() for s in ["password", "secret", "token", "transcript", "key"]):
                    scrubbed_args[k] = "[REDACTED]"
                else:
                    scrubbed_args[k] = v
            record.args = scrubbed_args
        return True


def setup_logging(debug: bool = False) -> logging.Logger:
    level = logging.DEBUG if debug else logging.INFO

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(SensitiveDataFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers to avoid duplicates
    for h in root_logger.handlers[:]:
        root_logger.removeHandler(h)

    root_logger.addHandler(handler)

    logger = logging.getLogger("app")
    return logger


logger = setup_logging()
