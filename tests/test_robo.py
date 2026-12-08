from datetime import date

import pytest
import requests
from openpyxl import load_workbook

from dados.exemplo.gerar_exemplo import gerar
from robo import cliente_api
from robo.cliente_api import ClientePortalTransparencia
from robo.config import Config
from robo.excecoes import BusinessException, ChaveApiAusente, SystemException
from robo.planilha import gerar_planilha
from robo.tratamento import contratos_para_tabela, gerar_alertas, resumo_por_fornecedor


# ---------- tratamento ----------

def test_tabela_tem_colunas_calculadas_e_remove_duplicados():
    contratos = gerar()
    df = contratos_para_tabela(contratos + contratos[:3])  # 3 duplicados
    assert len(df) == len(contratos)
    linha = df[df["ID"] == 100902].iloc[0]
    assert linha["Variação (R$)"] == pytest.approx(600_000)
    assert linha["Variação (%)"] == pytest.approx(0.40)
    assert df["Data de assinatura"].dtype.kind == "M"


def test_alertas_encontram_os_casos_propositais():
    alertas = gerar_alertas(contratos_para_tabela(gerar()))
    tipos = set(alertas["Tipo de alerta"])
    assert {"Acréscimo acima de 25%", "Valor ausente ou zerado",
            "Vigência inconsistente", "Valor fora do padrão"} <= tipos
    acrescimos = alertas[alertas["Tipo de alerta"] == "Acréscimo acima de 25%"]
    assert list(acrescimos["Número"]) == ["009022026"]


def test_resumo_por_fornecedor_soma_100_por_cento():
    resumo = resumo_por_fornecedor(contratos_para_tabela(gerar()))
    assert resumo["% do total"].sum() == pytest.approx(1.0)
    assert resumo["Valor total (R$)"].is_monotonic_decreasing


def test_lista_vazia_nao_quebra(tmp_path):
    df = contratos_para_tabela([])
    assert df.empty
    gerar_planilha(df, tmp_path / "vazio.xlsx", {})


# ---------- planilha ----------

def test_planilha_tem_todas_as_abas_e_formato_moeda(tmp_path):
    destino = gerar_planilha(contratos_para_tabela(gerar()), tmp_path / "teste.xlsx", {"Modo": "teste"})
    wb = load_workbook(destino)
    assert wb.sheetnames == ["Painel", "Contratos", "Por fornecedor", "Por mês", "Por modalidade", "Alertas", "Sobre"]
    ws = wb["Contratos"]
    cabecalho = [c.value for c in ws[1]]
    col = cabecalho.index("Valor final (R$)") + 1
    assert "R$" in ws.cell(row=2, column=col).number_format
    assert len(wb["Por fornecedor"]._charts) == 1


# ---------- cliente da API (sem internet: respostas simuladas) ----------

class RespostaFalsa:
    def __init__(self, status, dados=None):
        self.status_code, self._dados, self.text = status, dados, str(dados)

    def json(self):
        return self._dados


class SessaoFalsa(requests.Session):
    def __init__(self, respostas):
        super().__init__()
        self.respostas, self.chamadas = list(respostas), []

    def get(self, url, params=None, timeout=None):
        self.chamadas.append(params)
        return self.respostas.pop(0)


@pytest.fixture(autouse=True)
def sem_espera(monkeypatch):
    monkeypatch.setattr(cliente_api.time, "sleep", lambda s: None)


def cliente(respostas):
    return ClientePortalTransparencia(Config(chave_api="chave-de-teste"), SessaoFalsa(respostas))


def test_pagina_ate_receber_lista_vazia():
    c = cliente([RespostaFalsa(200, [{"id": 1}, {"id": 2}]), RespostaFalsa(200, [{"id": 3}]), RespostaFalsa(200, [])])
    contratos = c.buscar_contratos("26000", date(2026, 1, 1), date(2026, 1, 31))
    assert [x["id"] for x in contratos] == [1, 2, 3]
    assert c.sessao.chamadas[0]["dataInicial"] == "01/01/2026"
    assert [p["pagina"] for p in c.sessao.chamadas] == [1, 2, 3]
    assert c.sessao.headers["chave-api-dados"] == "chave-de-teste"


def test_tenta_de_novo_quando_api_limita_requisicoes():
    c = cliente([RespostaFalsa(429), RespostaFalsa(503), RespostaFalsa(200, [{"id": 1}]), RespostaFalsa(200, [])])
    assert len(c.buscar_contratos("26000", date(2026, 1, 1), date(2026, 1, 31))) == 1


def test_desiste_apos_varias_falhas():
    c = cliente([RespostaFalsa(500)] * 4)
    with pytest.raises(SystemException):
        c.buscar_contratos("26000", date(2026, 1, 1), date(2026, 1, 31))


def test_chave_recusada_nao_tenta_de_novo():
    c = cliente([RespostaFalsa(401, {"erro": "chave inválida"})])
    with pytest.raises(BusinessException):
        c.buscar_contratos("26000", date(2026, 1, 1), date(2026, 1, 31))
    assert len(c.sessao.chamadas) == 1


def test_sem_chave_avisa_como_obter():
    with pytest.raises(ChaveApiAusente, match="cadastrar-email"):
        ClientePortalTransparencia(Config(chave_api=""))


def test_periodo_invertido_e_erro_de_negocio():
    with pytest.raises(BusinessException):
        cliente([]).buscar_contratos("26000", date(2026, 2, 1), date(2026, 1, 1))


def test_formato_brl():
    from robo.tratamento import brl
    assert brl(1500000.5) == "R$ 1.500.000,50"
