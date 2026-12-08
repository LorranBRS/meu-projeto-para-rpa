"""Gera dados FICTÍCIOS no mesmo formato da API, para rodar o projeto sem chave.

Nomes, CNPJs e valores são inventados. Uso: python dados/exemplo/gerar_exemplo.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

FORNECEDORES = [
    ("Fornecedor Exemplo Alfa LTDA", "00.000.001/0001-00"),
    ("Fornecedor Exemplo Beta S.A.", "00.000.002/0001-00"),
    ("Fornecedor Exemplo Gama ME", "00.000.003/0001-00"),
    ("Fornecedor Exemplo Delta LTDA", "00.000.004/0001-00"),
    ("Fornecedor Exemplo Épsilon EIRELI", "00.000.005/0001-00"),
    ("Fornecedor Exemplo Zeta LTDA", "00.000.006/0001-00"),
    ("Fornecedor Exemplo Ômega S.A.", "00.000.007/0001-00"),
]
OBJETOS = [
    "Prestação de serviços de limpeza e conservação",
    "Aquisição de equipamentos de informática",
    "Serviços de vigilância patrimonial",
    "Locação de veículos com motorista",
    "Fornecimento de material de expediente",
    "Licenciamento de software de gestão",
    "Manutenção predial preventiva e corretiva",
]
MODALIDADES = ["Pregão", "Pregão", "Pregão", "Dispensa de Licitação", "Inexigibilidade", "Concorrência"]


def gerar(qtd: int = 40) -> list[dict]:
    contratos = []
    for i in range(1, qtd + 1):
        nome, cnpj = random.choice(FORNECEDORES[:-1])
        valor = round(random.uniform(20_000, 900_000), 2)
        final = valor if random.random() < 0.75 else round(valor * random.uniform(1.05, 1.20), 2)
        assinatura = date(2026, 1, 1) + timedelta(days=random.randint(0, 180))
        contratos.append(_contrato(i, nome, cnpj, valor, final, assinatura, random.choice(OBJETOS)))

    # Casos propositais para mostrar os alertas funcionando:
    nome, cnpj = FORNECEDORES[-1]
    d = date(2026, 3, 10)
    contratos.append(_contrato(901, nome, cnpj, 2_000_000.00, 2_000_000.00, d, "Construção de edifício administrativo"))
    contratos.append(_contrato(902, nome, cnpj, 1_500_000.00, 2_100_000.00, d, "Ampliação de rede elétrica"))  # +40%
    contratos.append(_contrato(903, *FORNECEDORES[0], 0, 0, d, "Contrato com valor não informado"))
    contratos.append(_contrato(904, *FORNECEDORES[1], 50_000, 50_000, d, "Serviço com vigência digitada errada",
                               fim=d - timedelta(days=30)))
    return contratos


def _contrato(i, nome, cnpj, valor_inicial, valor_final, assinatura, objeto, fim=None):
    inicio = assinatura + timedelta(days=5)
    return {
        "id": 100000 + i,
        "numero": f"{i:05d}2026",
        "objeto": objeto,
        "numeroProcesso": f"23000.{i:06d}/2026-00",
        "situacaoContrato": "Ativo",
        "modalidadeCompra": random.choice(MODALIDADES),
        "unidadeGestora": {
            "codigo": "999999",
            "nome": "UNIDADE GESTORA DE EXEMPLO",
            "orgaoVinculado": {"codigoSIAFI": "99999", "sigla": "OEX", "nome": "Órgão de Exemplo"},
            "orgaoMaximo": {"codigo": "99000", "sigla": "MEX", "nome": "Ministério de Exemplo"},
        },
        "dataAssinatura": assinatura.isoformat(),
        "dataInicioVigencia": inicio.isoformat(),
        "dataFimVigencia": (fim or inicio + timedelta(days=365)).isoformat(),
        "fornecedor": {"nome": nome, "razaoSocialReceita": nome, "cnpjFormatado": cnpj, "tipo": "PESSOA JURÍDICA"},
        "valorInicialCompra": valor_inicial,
        "valorFinalCompra": valor_final,
    }


if __name__ == "__main__":
    destino = Path(__file__).with_name("contratos_exemplo.json")
    destino.write_text(json.dumps(gerar(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Gerado: {destino}")
