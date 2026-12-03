"""Visão 4 (frente B): heatmaps da razão de representação (Q4).

4a. indicador × ano, USP ou área, 2013–2026 (criar_heatmap_indicadores, no fim do arquivo).
4b. carreira × ano, 2013–2022 (criar_heatmap).

razão = % do grupo entre os matriculados ÷ % entre os inscritos (data/processed/representacao.csv).
1 = proporcional; abaixo de 1 o grupo encolheu do inscrito ao matriculado. O limiar 0,8 (regra dos 4/5
do disparate impact) entra só como régua de leitura. A medida mostra disparidade no resultado, não a causa.

Lê do estado: período, área (drill-down), indicador, modalidade, mínimo de respondentes e a seleção.
Escreve no estado: clicar numa célula põe a carreira em foco e na seleção (I1 e I5).
"""
import numpy as np
import plotly.graph_objects as go

from dados import AREA_CARREIRA, AREAS, CURTOS, INDICADORES, anos_carreira, br, figura_vazia, nome_curto

# escala divergente laranja–branco–azul (segura para daltonismo), centrada em razão 1.
# A cor usa log2(razão): 0,5 e 2 ficam à mesma distância do 1, o que não acontece na razão crua.
ESCALA = [[0, "#B35806"], [0.25, "#F1A340"], [0.5, "#F7F7F7"], [0.75, "#67A9CF"], [1, "#2166AC"]]
MARCAS = [0.5, 0.8, 1, 1.25, 2]
MAX_LINHAS_COM_TEXTO = 45


def _dados(rep, estado):
    periodo = (estado.get("periodo_antes_heatmap")
               if estado.get("ano_foco") is not None and estado.get("periodo_antes_heatmap")
               else estado["periodo"])
    ini, fim = anos_carreira(periodo)
    d = rep[(rep["nivel"] == "carreira") & (rep["fonte"] == "qase") & (rep["indicador"] == estado["indicador"])
            & (rep["modalidade"] == estado["modalidade"]) & rep["ano"].between(ini, fim)].copy()
    if estado["area"]:
        d = d[d["area"] == estado["area"]]
    d["cod_carreira"] = d["cod_carreira"].astype(int)
    # célula com poucos matriculados fica vazia: a razão de 10 alunos oscila demais
    d.loc[d["respondentes_matriculados"] < estado["min_resp"], "razao"] = np.nan
    return d


def criar_heatmap(rep, estado):
    d = _dados(rep, estado)
    if d["razao"].notna().sum() == 0:
        return figura_vazia("Sem razão de representação para este filtro<br>"
                            "(por modalidade só existe de 2019 a 2022; o critério da cota não tem razão)")
    z = d.pivot_table(index="cod_carreira", columns="ano", values="razao")
    clara = d.pivot_table(index="cod_carreira", columns="ano", values="diferenca_clara", aggfunc="max")
    z = z.dropna(how="all")
    # ordem das linhas: por área e, dentro dela, da carreira mais sub-representada (menor razão média) para a maior
    ordem = sorted(z.index, key=lambda c: (AREAS.index(AREA_CARREIRA.get(c, "Humanas")), z.loc[c].mean()))
    z = z.loc[ordem]
    clara = clara.reindex(index=z.index, columns=z.columns)
    cods = list(z.index)
    rotulos = [f"{nome_curto(c, 30)} · {c}" for c in cods]
    anos = [str(a) for a in z.columns]
    valores = z.to_numpy()

    with np.errstate(divide="ignore", invalid="ignore"):
        cor = np.clip(np.log2(valores), -1, 1)
    com_texto = len(cods) <= MAX_LINHAS_COM_TEXTO
    # com muitas linhas não cabe o número: a célula abaixo de 0,8 ganha um ▼, para o limiar não ficar só na cor
    texto = [[("" if np.isnan(v) else (br(v, 2) if com_texto else ("▼" if v < 0.8 else ""))) for v in linha]
             for linha in valores]
    # customdata escalar (o código da carreira): o Dash descarta customdata em lista nos cliques do heatmap.
    # O ano do clique vem do eixo x.
    custom = np.array([[c] * len(anos) for c in cods])

    fig = go.Figure(go.Heatmap(
        z=cor, x=anos, y=rotulos, zmin=-1, zmax=1, colorscale=ESCALA, text=texto, texttemplate="%{text}",
        textfont=dict(size=10 if com_texto else 9), customdata=custom, xgap=1, ygap=1,
        hovertext=[[("sem dado" if np.isnan(v) else f"razão {br(v, 2)}") for v in linha] for linha in valores],
        hovertemplate="%{y}<br>%{x}: %{hovertext}<extra></extra>",
        colorbar=dict(title=dict(text="razão", side="top"), tickvals=list(np.log2(MARCAS)),
                      ticktext=["0,5", "0,8 (4/5)", "1 = proporcional", "1,25", "2"], len=0.8)))
    # células sem diferença clara (o intervalo de 95% contém o zero) ficam esmaecidas por um véu branco
    veu = np.where(clara.to_numpy() == False, 1.0, np.nan)  # noqa: E712 (vem como objeto True/False/NaN)
    fig.add_trace(go.Heatmap(z=veu, x=anos, y=rotulos, zmin=0, zmax=1, showscale=False, hoverinfo="skip",
                             colorscale=[[0, "rgba(255,255,255,0)"], [1, "rgba(255,255,255,0.6)"]], xgap=1, ygap=1))

    # I1: as carreiras selecionadas ganham uma moldura vermelha; a carreira em foco, uma moldura preta;
    # quando há ano em foco (clique na célula), destaca também a célula exata (carreira × ano)
    ano_foco = str(estado.get("ano_foco")) if estado.get("ano_foco") is not None else None
    for i, c in enumerate(cods):
        if c == estado["foco"] or c in estado["carreiras"]:
            cor_linha = "black" if (c == estado["foco"] and ano_foco not in anos) else "#D55E00"
            fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=i - 0.5, y1=i + 0.5,
                          line=dict(color=cor_linha, width=3))
            if c == estado["foco"] and ano_foco in anos:
                j = anos.index(ano_foco)
                fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5,
                              line=dict(color="black", width=3.5))
    # linha entre as áreas
    areas_linha = [AREA_CARREIRA.get(c) for c in cods]
    for i in range(1, len(cods)):
        if areas_linha[i] != areas_linha[i - 1]:
            fig.add_shape(type="line", xref="paper", x0=0, x1=1, y0=i - 0.5, y1=i - 0.5,
                          line=dict(color="black", width=1.5))
    if "2018" in anos:
        idx_2018 = anos.index("2018")
        fig.add_shape(type="line", x0=idx_2018 - 0.5, x1=idx_2018 - 0.5, yref="paper",
                      y0=0, y1=1, line=dict(color="black", width=2, dash="dash"))
        if idx_2018 <= 1:
            texto_cotas, xshift_cotas = "cotas a partir de 2018 →", 4
        else:
            texto_cotas, xshift_cotas = "← antes | cotas a partir de 2018 →", -118
        fig.add_annotation(x=idx_2018 - 0.5, y=0, yref="paper", yanchor="top", xanchor="left",
                           text=texto_cotas, showarrow=False, font=dict(size=11),
                           xshift=xshift_cotas, yshift=-6)

    nivel = estado["area"] or "USP inteira (todas as áreas)"
    fig.update_layout(
        title=f"Razão de representação: {INDICADORES[estado['indicador']]} · {nivel} · modalidade "
              f"{estado['modalidade']}", plot_bgcolor="#DDDDDD", separators=",.",
        height=max(400, 17 * len(cods) + 205), margin=dict(l=260, r=40, t=105, b=105),
        yaxis=dict(autorange="reversed", tickfont=dict(size=10), automargin=True),
        xaxis=dict(side="top", automargin=True))
    fig.add_annotation(text=("Cinza: sem dado ou menos matriculados que o mínimo. Esmaecida: diferença dentro da "
                             "margem de 95%." + ("" if com_texto else "<br>▼ = razão abaixo de 0,8. "
                                                 "Escolha uma área para ver os valores.")),
                       x=0, y=0, yref="paper", xref="paper", yshift=-56, showarrow=False, xanchor="left",
                       font=dict(size=11, color="#444"))
    return fig


# ---------------------------------------------------------------------------------------------
# Visão 4a: indicador × ano, no nível da USP ou da área (período completo, 2013–2026)
# ---------------------------------------------------------------------------------------------
def criar_heatmap_indicadores(rep, estado):
    """Razão de representação de cada indicador, ano a ano, de 2013 a 2026, para a USP ou a área escolhida (I2).

    Até 2022 a fonte é o QASE e de 2022 em diante o Anuário. 2022 aparece duas vezes (uma coluna por fonte),
    como na visão 1, porque as fontes não coincidem nos matriculados. Clicar numa linha troca o indicador
    de todas as visões; a linha do indicador escolhido ganha moldura.
    """
    ini, fim = estado["periodo"]
    d = rep[(rep["ingresso"] == estado["ingresso"]) & (rep["modalidade"] == estado["modalidade"])
            & rep["ano"].between(ini, fim)]
    d = d[(d["nivel"] == "area") & (d["area"] == estado["area"])] if estado["area"] else d[d["nivel"] == "usp"]
    if d.empty:
        return figura_vazia("Sem razão de representação para este filtro<br>"
                            "(AC, EP e PPI só existem de 2019 a 2022; ENEM-USP e Provão só em 2025–2026)")
    d = d.assign(coluna=[f"{a}" if not (a == 2022) else f"2022<br>{'QASE' if f == 'qase' else 'Anuário'}"
                         for a, f in zip(d["ano"], d["fonte"])])
    # todas as colunas do período, mesmo sem dado (ex.: as áreas em 2023), para o buraco aparecer em cinza
    ordem_col = [c for a in range(ini, fim + 1)
                 for c in (["2022<br>QASE", "2022<br>Anuário"] if a == 2022 else [str(a)])]
    z = d.pivot_table(index="indicador", columns="coluna", values="razao").reindex(columns=ordem_col)
    clara = d.pivot_table(index="indicador", columns="coluna", values="diferenca_clara", aggfunc="max")
    linhas = [c for c in INDICADORES if c in z.index]
    z, clara = z.loc[linhas], clara.reindex(index=linhas, columns=ordem_col)
    valores = z.to_numpy()
    rotulos = [CURTOS[c] for c in linhas]
    with np.errstate(divide="ignore", invalid="ignore"):
        cor = np.clip(np.log2(valores), -1, 1)
    texto = [["" if np.isnan(v) else br(v, 2) for v in linha] for linha in valores]
    fig = go.Figure(go.Heatmap(
        z=cor, x=ordem_col, y=rotulos, zmin=-1, zmax=1, colorscale=ESCALA, text=texto, texttemplate="%{text}",
        textfont=dict(size=11), customdata=[[c] * len(ordem_col) for c in linhas], xgap=1, ygap=1,
        hovertemplate="%{y}, %{x}: razão %{text}<extra>clique para usar este indicador</extra>",
        colorbar=dict(title=dict(text="razão", side="top"), tickvals=list(np.log2(MARCAS)),
                      ticktext=["0,5", "0,8 (4/5)", "1 = proporcional", "1,25", "2"], len=0.9)))
    veu = np.where(clara.to_numpy() == False, 1.0, np.nan)  # noqa: E712
    fig.add_trace(go.Heatmap(z=veu, x=ordem_col, y=rotulos, zmin=0, zmax=1, showscale=False, hoverinfo="skip",
                             colorscale=[[0, "rgba(255,255,255,0)"], [1, "rgba(255,255,255,0.6)"]], xgap=1, ygap=1))
    if estado["indicador"] in linhas:
        i = linhas.index(estado["indicador"])
        fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=i - 0.5, y1=i + 0.5, line=dict(color="black", width=3))
    # troca de fonte (entre as duas colunas de 2022) e início das cotas
    presentes_marcas = [m for m in ("2018", "2022<br>Anuário") if m in ordem_col]
    for marca, texto_marca, traco in (("2022<br>Anuário", "troca de fonte →", "solid"), ("2018", "cotas →", "dash")):
        if marca in ordem_col:
            x = ordem_col.index(marca) - 0.5
            fig.add_shape(type="line", x0=x, x1=x, yref="paper", y0=0, y1=1, line=dict(color="black", width=2, dash=traco))
            deslocamento = (-22 if marca == "2022<br>Anuário" and len(presentes_marcas) == 2
                            and abs(ordem_col.index("2022<br>Anuário") - ordem_col.index("2018")) <= 2 else -6)
            fig.add_annotation(x=x, y=0, yref="paper", yanchor="top", xanchor="left", yshift=deslocamento, text=texto_marca,
                               showarrow=False, font=dict(size=11))
    nivel = estado["area"] or "USP inteira"
    via = {"fuvest": "Fuvest", "enem-usp": "ENEM-USP", "provao-paulista": "Provão Paulista"}[estado["ingresso"]]
    fig.update_layout(
        title=f"Razão de representação de cada grupo, ano a ano · {nivel} · {via} · modalidade {estado['modalidade']}"
              "<br><sup>Clique numa linha para usar o indicador em todas as visões. Cinza: o grupo não existe na "
              "fonte daquele ano.</sup>",
        plot_bgcolor="#DDDDDD", separators=",.", height=460, margin=dict(l=140, r=40, t=130, b=65),
        yaxis=dict(autorange="reversed", automargin=True),
        xaxis=dict(side="top", type="category", tickangle=0, automargin=True))
    return fig
