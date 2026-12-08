"""Transforma o JSON da API em tabelas organizadas e aplica as regras de análise."""

import pandas as pd

# Pela Lei 14.133/2021 (art. 125), acréscimos em contratos costumam ser limitados a 25%.
LIMITE_ACRESCIMO = 0.25
# Fornecedor que concentra mais que isto do valor total do período gera alerta.
LIMITE_CONCENTRACAO = 0.30
# Contratos acima deste percentil de valor são marcados como "fora do padrão".
PERCENTIL_OUTLIER = 0.95
MIN_CONTRATOS_PARA_OUTLIER = 20


def _pegar(dado: dict | None, *chaves, padrao=None):
    """Lê um campo aninhado com segurança: _pegar(c, 'fornecedor', 'nome')."""
    for chave in chaves:
        if not isinstance(dado, dict):
            return padrao
        dado = dado.get(chave)
    return padrao if dado in (None, "") else dado


def brl(valor: float) -> str:
    """Formata no padrão brasileiro: 1500000.5 -> 'R$ 1.500.000,50'."""
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _para_data(serie: pd.Series) -> pd.Series:
    """Aceita datas no formato AAAA-MM-DD ou DD/MM/AAAA."""
    iso = pd.to_datetime(serie, format="%Y-%m-%d", errors="coerce")
    br = pd.to_datetime(serie, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(br)


def contratos_para_tabela(contratos: list[dict]) -> pd.DataFrame:
    linhas = []
    for c in contratos:
        fornecedor = c.get("fornecedor") or {}
        linhas.append({
            "ID": c.get("id"),
            "Número": _pegar(c, "numero"),
            "Objeto": (_pegar(c, "objeto", padrao="") or "").strip(),
            "Situação": _pegar(c, "situacaoContrato"),
            "Modalidade": _pegar(c, "modalidadeCompra", padrao="Não informada"),
            "Órgão superior": _pegar(c, "unidadeGestora", "orgaoMaximo", "nome"),
            "Órgão": _pegar(c, "unidadeGestora", "orgaoVinculado", "nome"),
            "Unidade gestora": _pegar(c, "unidadeGestora", "nome"),
            "Fornecedor": _pegar(fornecedor, "razaoSocialReceita") or _pegar(fornecedor, "nome", padrao="Não informado"),
            "CNPJ/CPF": _pegar(fornecedor, "cnpjFormatado") or _pegar(fornecedor, "cpfFormatado"),
            "Tipo de fornecedor": _pegar(fornecedor, "tipo"),
            "Data de assinatura": _pegar(c, "dataAssinatura"),
            "Início da vigência": _pegar(c, "dataInicioVigencia"),
            "Fim da vigência": _pegar(c, "dataFimVigencia"),
            "Valor inicial (R$)": c.get("valorInicialCompra"),
            "Valor final (R$)": c.get("valorFinalCompra"),
        })

    colunas = ["ID", "Número", "Objeto", "Situação", "Modalidade", "Órgão superior", "Órgão",
               "Unidade gestora", "Fornecedor", "CNPJ/CPF", "Tipo de fornecedor", "Data de assinatura",
               "Início da vigência", "Fim da vigência", "Valor inicial (R$)", "Valor final (R$)"]
    df = pd.DataFrame(linhas, columns=colunas)
    if df.empty:
        return df.assign(**{"Variação (R$)": [], "Variação (%)": [], "Duração (dias)": [], "Mês de assinatura": []})

    # A mesma página pode repetir contratos quando a coleta é refeita: remove duplicados.
    df = df.drop_duplicates(subset="ID", keep="last").reset_index(drop=True)

    for coluna in ("Data de assinatura", "Início da vigência", "Fim da vigência"):
        df[coluna] = _para_data(df[coluna])
    for coluna in ("Valor inicial (R$)", "Valor final (R$)"):
        df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

    df["Variação (R$)"] = df["Valor final (R$)"] - df["Valor inicial (R$)"]
    inicial_valido = df["Valor inicial (R$)"].where(df["Valor inicial (R$)"] > 0)
    df["Variação (%)"] = df["Variação (R$)"] / inicial_valido
    df["Duração (dias)"] = (df["Fim da vigência"] - df["Início da vigência"]).dt.days
    df["Mês de assinatura"] = df["Data de assinatura"].dt.to_period("M").astype(str).replace("NaT", "Sem data")

    return df.sort_values("Valor final (R$)", ascending=False, na_position="last").reset_index(drop=True)


def indicadores(df: pd.DataFrame) -> pd.DataFrame:
    valores = df["Valor final (R$)"] if not df.empty else pd.Series(dtype=float)
    maior = df.loc[valores.idxmax()] if valores.notna().any() else None
    dados = [
        ("Quantidade de contratos", len(df)),
        ("Quantidade de fornecedores", df["CNPJ/CPF"].nunique() if not df.empty else 0),
        ("Valor total (R$)", float(valores.sum())),
        ("Valor médio por contrato (R$)", float(valores.mean()) if valores.notna().any() else 0.0),
        ("Valor mediano por contrato (R$)", float(valores.median()) if valores.notna().any() else 0.0),
        ("Maior contrato (R$)", float(maior["Valor final (R$)"]) if maior is not None else 0.0),
        ("Fornecedor do maior contrato", maior["Fornecedor"] if maior is not None else "-"),
    ]
    return pd.DataFrame(dados, columns=["Indicador", "Valor"])


def resumo_por_fornecedor(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["Fornecedor", "CNPJ/CPF", "Contratos", "Valor total (R$)", "Valor médio (R$)", "% do total"])
    resumo = (df.groupby(["Fornecedor", "CNPJ/CPF"], dropna=False)
                .agg(**{"Contratos": ("ID", "count"),
                        "Valor total (R$)": ("Valor final (R$)", "sum"),
                        "Valor médio (R$)": ("Valor final (R$)", "mean")})
                .reset_index()
                .sort_values("Valor total (R$)", ascending=False))
    total = resumo["Valor total (R$)"].sum()
    resumo["% do total"] = resumo["Valor total (R$)"] / total if total else 0.0
    return resumo.reset_index(drop=True)


def resumo_por(df: pd.DataFrame, coluna: str, ordenar_por_valor: bool = True) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[coluna, "Contratos", "Valor total (R$)"])
    resumo = (df.groupby(coluna, dropna=False)
                .agg(**{"Contratos": ("ID", "count"), "Valor total (R$)": ("Valor final (R$)", "sum")})
                .reset_index())
    ordem = "Valor total (R$)" if ordenar_por_valor else coluna
    return resumo.sort_values(ordem, ascending=not ordenar_por_valor).reset_index(drop=True)


def gerar_alertas(df: pd.DataFrame) -> pd.DataFrame:
    """Regras de negócio que apontam contratos que merecem uma olhada mais atenta.

    Um alerta NÃO significa irregularidade: é só um ponto de atenção para análise humana.
    """
    alertas = []

    def adicionar(tipo, linha, detalhe):
        alertas.append({
            "Tipo de alerta": tipo,
            "Número": linha["Número"],
            "Fornecedor": linha["Fornecedor"],
            "Valor final (R$)": linha["Valor final (R$)"],
            "Detalhe": detalhe,
        })

    if df.empty:
        return pd.DataFrame(columns=["Tipo de alerta", "Número", "Fornecedor", "Valor final (R$)", "Detalhe"])

    for _, linha in df[df["Variação (%)"] > LIMITE_ACRESCIMO].iterrows():
        adicionar("Acréscimo acima de 25%", linha,
                  f"Valor subiu {linha['Variação (%)']:.0%} (de {brl(linha['Valor inicial (R$)'])} para {brl(linha['Valor final (R$)'])})")

    if len(df) >= MIN_CONTRATOS_PARA_OUTLIER:
        corte = df["Valor final (R$)"].quantile(PERCENTIL_OUTLIER)
        for _, linha in df[df["Valor final (R$)"] > corte].iterrows():
            adicionar("Valor fora do padrão", linha, f"Acima do percentil 95 do período ({brl(corte)})")

    for _, linha in df[df["Valor final (R$)"].isna() | (df["Valor final (R$)"] <= 0)].iterrows():
        adicionar("Valor ausente ou zerado", linha, "Contrato sem valor informado")

    for _, linha in df[df["Duração (dias)"] < 0].iterrows():
        adicionar("Vigência inconsistente", linha, "Fim da vigência é anterior ao início")

    fornecedores = resumo_por_fornecedor(df)
    if len(fornecedores) > 1:
        for _, f in fornecedores[fornecedores["% do total"] > LIMITE_CONCENTRACAO].iterrows():
            alertas.append({
                "Tipo de alerta": "Concentração em um fornecedor",
                "Número": "-",
                "Fornecedor": f["Fornecedor"],
                "Valor final (R$)": f["Valor total (R$)"],
                "Detalhe": f"Recebeu {f['% do total']:.0%} do valor total em {f['Contratos']} contrato(s)",
            })

    return pd.DataFrame(alertas, columns=["Tipo de alerta", "Número", "Fornecedor", "Valor final (R$)", "Detalhe"])
