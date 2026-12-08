"""Cliente da API REST do Portal da Transparência.

Documentação oficial: https://api.portaldatransparencia.gov.br/swagger-ui/index.html
"""

import logging
import time
from datetime import date

import requests

from .config import Config
from .excecoes import BusinessException, ChaveApiAusente, SystemException

log = logging.getLogger("robo")


class ClientePortalTransparencia:
    def __init__(self, config: Config, sessao: requests.Session | None = None):
        if not config.chave_api:
            raise ChaveApiAusente()
        self.config = config
        self.sessao = sessao or requests.Session()
        self.sessao.headers.update({
            "chave-api-dados": config.chave_api,
            "Accept": "application/json",
        })

    def _get(self, recurso: str, params: dict) -> list[dict]:
        """Faz um GET com novas tentativas para falhas temporárias (SystemException)."""
        url = f"{self.config.url_base}/{recurso}"

        for tentativa in range(1, self.config.max_tentativas + 1):
            try:
                resp = self.sessao.get(url, params=params, timeout=self.config.timeout)
            except requests.RequestException as erro:
                motivo = f"falha de conexão: {erro}"
            else:
                if resp.status_code == 200:
                    return resp.json()
                if resp.status_code in (401, 403):
                    raise BusinessException(f"Chave da API recusada (HTTP {resp.status_code}): {resp.text[:200]}")
                if resp.status_code == 400:
                    raise BusinessException(f"Parâmetros inválidos (HTTP 400): {resp.text[:200]}")
                motivo = f"HTTP {resp.status_code}"  # 429 (limite) e 5xx: vale tentar de novo

            espera = 2 ** tentativa
            log.warning("Tentativa %d/%d falhou (%s). Aguardando %ds...",
                        tentativa, self.config.max_tentativas, motivo, espera)
            time.sleep(espera)

        raise SystemException(f"API indisponível após {self.config.max_tentativas} tentativas: {url}")

    def buscar_contratos(self, codigo_orgao: str, inicio: date, fim: date, max_paginas: int = 200) -> list[dict]:
        """Busca todos os contratos de um órgão com vigência no período, página por página."""
        if inicio > fim:
            raise BusinessException("A data inicial não pode ser maior que a data final.")

        contratos: list[dict] = []
        for pagina in range(1, max_paginas + 1):
            params = {
                "codigoOrgao": codigo_orgao,
                "dataInicial": inicio.strftime("%d/%m/%Y"),
                "dataFinal": fim.strftime("%d/%m/%Y"),
                "pagina": pagina,
            }
            dados = self._get("contratos", params)
            if not dados:
                break
            contratos.extend(dados)
            log.info("Página %d: %d contratos (total até agora: %d)", pagina, len(dados), len(contratos))
            time.sleep(self.config.pausa_entre_requisicoes)
        else:
            log.warning("Limite de %d páginas atingido; pode haver mais contratos.", max_paginas)

        return contratos

    def buscar_orgaos(self, descricao: str) -> list[dict]:
        """Procura o código SIAFI de um órgão pelo nome (ex.: 'educação')."""
        return self._get("orgaos-siafi", {"descricao": descricao, "pagina": 1})
