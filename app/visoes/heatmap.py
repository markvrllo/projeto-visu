"""Visão 4 (frente B): heatmap carreira × ano da razão de representação (Q4).

razão = % do grupo entre os matriculados ÷ % entre os inscritos (data/processed/representacao.csv).
1 = proporcional; abaixo de 1 o grupo encolheu do inscrito ao matriculado. O limiar 0,8 (regra dos 4/5
do disparate impact) entra só como régua de leitura. A medida mostra disparidade no resultado, não a causa.

Lê do estado: período, área (drill-down), indicador, modalidade, mínimo de respondentes e a seleção.
Escreve no estado: clicar numa célula põe a carreira em foco e na seleção (I1 e I5).
"""
import numpy as np
import plotly.graph_objects as go

from dados import AREA_CARREIRA, AREAS, INDICADORES, anos_carreira, br, figura_vazia, nome_curto

# escala divergente laranja–branco–azul (segura para daltonismo), centrada em razão 1.
# A cor usa log2(razão): 0,5 e 2 ficam à mesma distância do 1, o que não acontece na razão crua.
ESCALA = [[0, "#B35806"], [0.25, "#F1A340"], [0.5, "#F7F7F7"], [0.75, "#67A9CF"], [1, "#2166AC"]]
MARCAS = [0.5, 0.8, 1, 1.25, 2]
MAX_LINHAS_COM_TEXTO = 45


def _dados(rep, estado):
    ini, fim = anos_carreira(estado["periodo"])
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

    # I1: as carreiras selecionadas ganham uma moldura vermelha; a carreira em foco, uma moldura preta
    for i, c in enumerate(cods):
        if c == estado["foco"] or c in estado["carreiras"]:
            fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=i - 0.5, y1=i + 0.5,
                          line=dict(color="black" if c == estado["foco"] else "#D55E00", width=3))
    # linha entre as áreas
    areas_linha = [AREA_CARREIRA.get(c) for c in cods]
    for i in range(1, len(cods)):
        if areas_linha[i] != areas_linha[i - 1]:
            fig.add_shape(type="line", xref="paper", x0=0, x1=1, y0=i - 0.5, y1=i - 0.5,
                          line=dict(color="black", width=1.5))
    if "2018" in anos:
        fig.add_shape(type="line", x0=anos.index("2018") - 0.5, x1=anos.index("2018") - 0.5, yref="paper",
                      y0=0, y1=1, line=dict(color="black", width=2, dash="dash"))
        fig.add_annotation(x=anos.index("2018") - 0.5, y=0, yref="paper", yanchor="top", xanchor="left",
                           text="← antes | cotas a partir de 2018 →", showarrow=False, font=dict(size=11),
                           xshift=-118, yshift=-4)

    nivel = estado["area"] or "USP inteira (todas as áreas)"
    fig.update_layout(
        title=f"Razão de representação: {INDICADORES[estado['indicador']]} · {nivel} · modalidade "
              f"{estado['modalidade']}", plot_bgcolor="#DDDDDD", separators=",.",
        height=max(380, 17 * len(cods) + 170), margin=dict(l=260, r=40, t=90, b=85),
        yaxis=dict(autorange="reversed", tickfont=dict(size=10)), xaxis=dict(side="top"))
    fig.add_annotation(text=("Cinza: sem dado ou menos matriculados que o mínimo. Esmaecida: diferença dentro da "
                             "margem de 95%." + ("" if com_texto else "<br>▼ = razão abaixo de 0,8. "
                                                 "Escolha uma área para ver os valores.")),
                       x=0, y=0, yref="paper", xref="paper", yshift=-48, showarrow=False, xanchor="left",
                       font=dict(size=11, color="#444"))
    return fig
