"""Configurações do robô, lidas do arquivo .env (nunca versionado)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parent.parent

load_dotenv(RAIZ_PROJETO / ".env")


@dataclass(frozen=True)
class Config:
    chave_api: str = os.getenv("PORTAL_TRANSPARENCIA_CHAVE", "").strip()
    url_base: str = "https://api.portaldatransparencia.gov.br/api-de-dados"
    # A API limita requisições por minuto; esta pausa entre páginas evita bloqueio.
    pausa_entre_requisicoes: float = float(os.getenv("PAUSA_ENTRE_REQUISICOES", "0.8"))
    max_tentativas: int = int(os.getenv("MAX_TENTATIVAS", "4"))
    timeout: int = int(os.getenv("TIMEOUT_SEGUNDOS", "30"))
    pasta_saida: Path = RAIZ_PROJETO / "saida"
    pasta_logs: Path = RAIZ_PROJETO / "logs"
