"""Gera a planilha Excel final, já formatada e com gráficos."""

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import tratamento

COR_CABECALHO = "1F4E78"
FORMATO_MOEDA = '"R$" #,##0.00'
FORMATO_PCT = "0.0%"
FORMATO_DATA = "DD/MM/YYYY"


def gerar_planilha(df: pd.DataFrame, destino: Path, parametros: dict) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)

    abas = {
        "Painel": tratamento.indicadores(df),
        "Contratos": df,
        "Por fornecedor": tratamento.resumo_por_fornecedor(df),
        "Por mês": tratamento.resumo_por(df, "Mês de assinatura", ordenar_por_valor=False),
        "Por modalidade": tratamento.resumo_por(df, "Modalidade"),
        "Alertas": tratamento.gerar_alertas(df),
        "Sobre": pd.DataFrame(
            [("Fonte", "API do Portal da Transparência (CGU) - endpoint /contratos"),
             ("Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")),
             *[(k, str(v)) for k, v in parametros.items()],
             ("Observação", "Alertas são pontos de atenção para análise, não indicam irregularidade.")],
            columns=["Item", "Valor"]),
    }

    with pd.ExcelWriter(destino, engine="openpyxl") as writer:
        for nome, tabela in abas.items():
            tabela.to_excel(writer, sheet_name=nome, index=False)

    _formatar(destino, abas)
    return destino


def _formatar(caminho: Path, abas: dict[str, pd.DataFrame]) -> None:
    wb = load_workbook(caminho)

    for nome, tabela in abas.items():
        ws = wb[nome]
        ws.freeze_panes = "A2"
        if ws.max_row > 1:
            ws.auto_filter.ref = ws.dimensions

        for celula in ws[1]:
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill("solid", fgColor=COR_CABECALHO)
            celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for i, coluna in enumerate(tabela.columns, start=1):
            letra = get_column_letter(i)
            formato = None
            if "(R$)" in coluna:
                formato = FORMATO_MOEDA
            elif "(%)" in coluna or coluna == "% do total":
                formato = FORMATO_PCT
            elif coluna.startswith(("Data", "Início", "Fim")):
                formato = FORMATO_DATA
            if formato:
                for (celula,) in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                    celula.number_format = formato

            maior_texto = max([len(str(coluna))] + [len(str(v)) for v in tabela[coluna].head(200)])
            ws.column_dimensions[letra].width = min(max(12, maior_texto + 2), 60)

    # No Painel, valores em reais ficam formatados como moeda.
    painel = wb["Painel"]
    for linha in painel.iter_rows(min_row=2):
        if "(R$)" in str(linha[0].value):
            linha[1].number_format = FORMATO_MOEDA
    painel.column_dimensions["B"].width = 45

    _grafico_barras(wb, "Por fornecedor", titulo="Top 10 fornecedores por valor (R$)",
                    coluna_rotulo=1, coluna_valor=4, max_linhas=10, ancora="H2")
    _grafico_barras(wb, "Por mês", titulo="Valor contratado por mês (R$)",
                    coluna_rotulo=1, coluna_valor=3, max_linhas=60, ancora="E2", horizontal=False)

    wb.save(caminho)


def _grafico_barras(wb, aba, titulo, coluna_rotulo, coluna_valor, max_linhas, ancora, horizontal=True):
    ws = wb[aba]
    ultima = min(ws.max_row, max_linhas + 1)
    if ultima < 2:
        return
    grafico = BarChart()
    grafico.type = "bar" if horizontal else "col"
    grafico.title = titulo
    grafico.legend = None
    grafico.height, grafico.width = 9, 18
    grafico.add_data(Reference(ws, min_col=coluna_valor, min_row=1, max_row=ultima), titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=coluna_rotulo, min_row=2, max_row=ultima))
    if horizontal:
        grafico.y_axis.number_format = '#,##0'
        grafico.x_axis.scaling.orientation = "maxMin"  # maior no topo
    ws.add_chart(grafico, ancora)
