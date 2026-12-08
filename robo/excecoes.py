"""Exceções do robô.

Segue a mesma ideia do REFramework (UiPath):
- BusinessException: problema nos dados/regra de negócio -> não adianta tentar de novo.
- SystemException: falha técnica (rede, API fora do ar) -> vale tentar novamente.
"""


class BusinessException(Exception):
    """Erro de regra de negócio ou de entrada inválida."""


class SystemException(Exception):
    """Erro técnico/temporário (rede, timeout, API indisponível)."""


class ChaveApiAusente(BusinessException):
    def __init__(self):
        super().__init__(
            "Chave da API não configurada. Cadastre-se em "
            "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email "
            "e coloque a chave no arquivo .env (veja .env.example)."
        )
