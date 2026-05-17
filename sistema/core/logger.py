"""Logging centralizado — escreve para ficheiro e expõe consola opcional."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from .config import LOG_FILE


def get_logger(name: str = "sistema") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(LOG_FILE, maxBytes=512_000, backupCount=3, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s — %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger
