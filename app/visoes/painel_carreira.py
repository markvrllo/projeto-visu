"""Painel da carreira (I5, conteúdo da frente C): detalhes sob demanda da carreira em foco.

Abre quando o usuário clica numa carreira (heatmap, dispersão ou linhas das visões 1 e 2) e mostra:
  - a evolução do indicador escolhido entre inscritos e matriculados (um "mini-funil" ano a ano);
  - a ficha com todos os indicadores no ano final do período, com diferença e razão;
  - quantos matriculados vieram de cada modalidade (AC, EP, PPI) de 2019 a 2022.
Ao mesmo tempo, a carreira fica destacada em todas as visões (I1).
"""
import plotly.graph_objects as go
from dash import dcc, html

from dados import AREA_CARREIRA, COR_SELECAO, CURTOS, INDICADORES, NOMES_CARREIRA, anos_carreira, br

_CELULA = {"padding": "2px 6px", "borderBottom": "1px solid #eee", "textAlign": "right"}


def _mini_funil(df, cod, indicador):
    d = df[(df["nivel"] == "carreira") & (df["cod_carreira"] == cod) & (df["modalidade"] == "Todas")]
    fig = go.Figure()
    for etapa, cor, traco, simbolo in (("inscritos", "black", "dash", "circle-open"),
                                       ("matriculados", COR_SELECAO, "solid", "circle")):
        g = d[d["etapa"] == etapa].sort_values("ano")
        fig.add_trace(go.Scatter(x=g["ano"], y=g[indicador], name=etapa, mode="lines+markers",
                                 line=dict(color=cor, dash=traco, width=2.5), marker=dict(symbol=simbolo, size=7),
                                 hovertemplate=etapa + " %{x}: %{y:.1f}%<extra></extra>"))
    fig.add_vline(x=2017.5, line_dash="dot", line_color="gray")
    fig.update_layout(height=230, margin=dict(l=40, r=10, t=30, b=30), plot_bgcolor="white", separators=",.",
                      title=dict(text=CURTOS[indicador] + " (%)", font=dict(size=13)),
                      legend=dict(orientation="h", y=-0.25), yaxis=dict(gridcolor="LightGray", ticksuffix="%"))
    return fig


def _ficha(rep, cod, ano):
    d = rep[(rep["nivel"] == "carreira") & (rep["cod_carreira"] == cod) & (rep["modalidade"] == "Todas")]
    # o ano final do período; se a carreira não existe nele, o último ano anterior em que existe
    anos = d.loc[d["ano"] <= ano, "ano"]
    if anos.empty:
        return html.P(f"Sem dados desta carreira até {ano}.")
    ano = int(anos.max())
    d = d[d["ano"] == ano].set_index("indicador")
    cab = html.Tr([html.Th(t, style={**_CELULA, "textAlign": "left" if i == 0 else "right"})
                   for i, t in enumerate(["", "inscr.", "matr.", "dif. (pp)", "razão"])])
    linhas = []
    for c in INDICADORES:
        if c not in d.index:
            continue
        r = d.loc[c]
        razao = "" if r["razao"] != r["razao"] else br(r["razao"], 2)
        # razão abaixo de 0,8 em negrito e com ▼: o destaque não depende só da cor
        destaque = r["razao"] == r["razao"] and r["razao"] < 0.8
        linhas.append(html.Tr([
            html.Td(CURTOS[c], style={**_CELULA, "textAlign": "left"}),
            html.Td(br(r["pct_inscritos"]), style=_CELULA), html.Td(br(r["pct_matriculados"]), style=_CELULA),
            html.Td(br(r["diferenca_pp"]), style=_CELULA),
            html.Td(("▼ " if destaque else "") + razao, style={**_CELULA, "fontWeight": "bold" if destaque else "normal"}),
        ]))
    if not linhas:
        return html.P(f"Sem dados desta carreira em {ano}.")
    resp = int(d["respondentes_matriculados"].iloc[0])
    aviso = " Menos de 30 matriculados: leia com cuidado." if resp < 30 else ""
    return html.Div([html.P(f"{ano}: {resp} matriculados responderam o questionário.{aviso}",
                            style={"fontSize": "13px", "margin": "4px 0"}),
                     html.Table([cab] + linhas, style={"borderCollapse": "collapse", "fontSize": "13px",
                                                       "width": "100%"})])


def _modalidades(df, cod):
    d = df[(df["nivel"] == "carreira") & (df["cod_carreira"] == cod) & (df["etapa"] == "matriculados")
           & df["modalidade"].isin(["AC", "EP", "PPI"])]
    if d.empty:
        return html.P("Sem quebra por modalidade (só existe de 2019 a 2022).", style={"fontSize": "13px"})
    t = d.pivot_table(index="ano", columns="modalidade", values="respondentes", aggfunc="sum").fillna(0)
    cab = html.Tr([html.Th(x, style=_CELULA) for x in ["ano", "AC", "EP", "PPI", "% cotas"]])
    linhas = []
    for ano, r in t.iterrows():
        total = r.sum()
        cotas = (r.get("EP", 0) + r.get("PPI", 0)) / total * 100 if total else 0
        linhas.append(html.Tr([html.Td(str(ano), style=_CELULA)]
                              + [html.Td(str(int(r.get(m, 0))), style=_CELULA) for m in ("AC", "EP", "PPI")]
                              + [html.Td(br(cotas, 0) + "%", style=_CELULA)]))
    return html.Table([cab] + linhas, style={"borderCollapse": "collapse", "fontSize": "13px", "width": "100%"})


def criar_painel(df, rep, estado):
    cod = estado["foco"]
    if cod is None:
        return []
    _, fim = anos_carreira(estado["periodo"])
    return [
        html.H4(NOMES_CARREIRA.get(cod, str(cod)), style={"margin": "0 0 4px"}),
        html.P(f"Carreira {cod} · {AREA_CARREIRA.get(cod, '')} · Fuvest (QASE)", style={"margin": 0, "color": "#555"}),
        dcc.Graph(figure=_mini_funil(df, cod, estado["indicador"]), config={"displayModeBar": False}),
        html.H5("Todos os indicadores", style={"margin": "8px 0 0"}),
        _ficha(rep, cod, fim),
        html.H5("Matriculados por modalidade", style={"margin": "12px 0 4px"}),
        _modalidades(df, cod),
    ]
