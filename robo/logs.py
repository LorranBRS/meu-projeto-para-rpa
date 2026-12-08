"""Configuração de log: mostra no terminal e grava em arquivo (logs/)."""

import logging
from datetime import datetime
from pathlib import Path


def configurar_log(pasta_logs: Path) -> logging.Logger:
    pasta_logs.mkdir(parents=True, exist_ok=True)
    arquivo = pasta_logs / f"execucao_{datetime.now():%Y%m%d_%H%M%S}.log"

    logger = logging.getLogger("robo")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formato = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%d/%m/%Y %H:%M:%S")
    for handler in (logging.StreamHandler(), logging.FileHandler(arquivo, encoding="utf-8")):
        handler.setFormatter(formato)
        logger.addHandler(handler)

    logger.info("Log desta execução: %s", arquivo)
    return logger
