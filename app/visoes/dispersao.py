"""Visão 7 (frente C): dispersão de carreiras, % no inscrito (x) × % no matriculado (y) (Q4).

Cada ponto é uma carreira (QASE); o tamanho é o nº de matriculados que responderam. Sobre a diagonal o
grupo tem o mesmo peso nas duas etapas; abaixo dela o grupo encolheu no funil. A linha pontilhada é a
razão 0,8. Dois painéis: o ano inicial e o ano final do período, para ver as carreiras subirem.

É a origem principal do brushing (I1): o laço ou a caixa selecionam carreiras, e todas as visões as
destacam. Clicar num ponto abre o painel da carreira (I5).
"""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dados import AREAS, CORES_AREA, COR_FUNDO, COR_SELECAO, INDICADORES, SIMBOLOS_AREA, anos_carreira, \
    figura_vazia


def criar_dispersao(rep, estado):
    ini, fim = anos_carreira(estado["periodo"])
    anos = sorted({ini, fim})
    d = rep[(rep["nivel"] == "carreira") & (rep["fonte"] == "qase") & (rep["indicador"] == estado["indicador"])
            & (rep["modalidade"] == estado["modalidade"]) & rep["ano"].isin(anos)
            & (rep["respondentes_matriculados"] >= estado["min_resp"])].copy()
    if estado["area"]:
        d = d[d["area"] == estado["area"]]
    if d.empty:
        return figura_vazia("Sem carreiras para este filtro")
    d["cod_carreira"] = d["cod_carreira"].astype(int)
    selecao = set(estado["carreiras"])
    tem_selecao = bool(selecao)

    fig = make_subplots(rows=1, cols=len(anos), subplot_titles=[str(a) for a in anos], shared_yaxes=True,
                        horizontal_spacing=0.06)
    maior = max(d["pct_inscritos"].max(), d["pct_matriculados"].max()) * 1.08
    for col, ano in enumerate(anos, start=1):
        da = d[d["ano"] == ano]
        for area in AREAS:
            g = da[da["area"] == area]
            if g.empty:
                continue
            marcada = g["cod_carreira"].isin(selecao)
            if tem_selecao:
                cores = np.where(marcada, COR_SELECAO, COR_FUNDO)
                opac = np.where(marcada, 1.0, 0.35)
            else:
                cores, opac = CORES_AREA[area], 0.8
            borda = np.where(g["cod_carreira"] == estado["foco"], 3, 0.5)
            fig.add_trace(go.Scatter(
                x=g["pct_inscritos"], y=g["pct_matriculados"], mode="markers", name=area, legendgroup=area,
                showlegend=(col == 1),
                marker=dict(symbol=SIMBOLOS_AREA[area], color=cores, opacity=opac,
                            size=np.sqrt(g["respondentes_matriculados"]) * 1.6 + 4, line=dict(color="black", width=borda)),
                customdata=g[["cod_carreira", "carreira", "respondentes_matriculados", "razao"]].to_numpy(object),
                hovertemplate="%{customdata[1]} (%{customdata[0]})<br>inscritos %{x:.1f}% · matriculados %{y:.1f}%"
                              "<br>razão %{customdata[3]:.2f} · %{customdata[2]} matriculados<extra></extra>"),
                row=1, col=col)
        # referências: diagonal (proporcional) e razão 0,8
        fig.add_trace(go.Scatter(x=[0, maior], y=[0, maior], mode="lines", line=dict(color="black", width=1),
                                 hoverinfo="skip", showlegend=False), row=1, col=col)
        fig.add_trace(go.Scatter(x=[0, maior], y=[0, 0.8 * maior], mode="lines",
                                 line=dict(color="black", width=1, dash="dot"), hoverinfo="skip",
                                 showlegend=False), row=1, col=col)
        fig.add_annotation(x=maior * 0.97, y=maior * 0.97, text="proporcional", showarrow=False, xanchor="right",
                           yanchor="bottom", font=dict(size=10), row=1, col=col)
        # abaixo e à direita de um ponto da linha: como a linha sobe para a direita, o texto não a cruza
        fig.add_annotation(x=maior * 0.8, y=0.8 * maior * 0.8, text="razão 0,8", showarrow=False,
                           xanchor="left", yanchor="top", xshift=4, yshift=-4, font=dict(size=10), row=1, col=col)
    rotulo = INDICADORES[estado["indicador"]]
    # folga antes do zero, para os rótulos "0%" dos dois eixos não se encostarem na origem
    faixa = [-0.04 * maior, maior]
    fig.update_xaxes(range=faixa, title_text=f"{rotulo} entre os inscritos", ticksuffix="%",
                     gridcolor="LightGray", zeroline=False)
    fig.update_yaxes(range=faixa, ticksuffix="%", gridcolor="LightGray", zeroline=False)
    fig.update_yaxes(title_text="entre os matriculados", row=1, col=1)
    nivel = estado["area"] or "USP inteira"
    dica = "Arraste um laço ou uma caixa para selecionar carreiras; clique num ponto para ver a ficha."
    fig.update_layout(title=f"Carreiras abaixo da diagonal: o grupo encolheu no funil · {nivel}<br><sup>{dica}</sup>",
                      plot_bgcolor="white", separators=",.", height=520, dragmode="lasso",
                      margin=dict(l=70, r=30, t=100, b=60), legend=dict(orientation="h", y=-0.18))
    return fig
