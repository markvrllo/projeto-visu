"""Visão 2: funil do vestibular (slope chart) inscritos -> convocados -> matriculados, comparando dois anos."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dados import AREA_CARREIRA, COR_SELECAO, CORES_AREA, ETAPAS, SIMBOLOS_AREA, espalhar, nome_curto


def _dados_do_ano(df, ano, indicador, estado):
    # até 2022 usamos o QASE (mesma fonte da série de carreiras); de 2023 em diante só existe o Anuário,
    # que tem também a etapa de convocados
    fonte = "qase" if ano <= 2022 else "anuario"
    d = df[(df["ingresso"] == estado["ingresso"]) & (df["modalidade"] == estado["modalidade"])]
    d = d[(d["ano"] == ano) & (d["fonte"] == fonte)]
    area = estado["area"]
    # I2: no drill-down ficam a USP (referência) e a área escolhida
    blocos = d[d["nivel"].isin(["usp", "area"])].copy()
    blocos["grupo"] = blocos["area"].where(blocos["nivel"] == "area", "USP")
    if area:
        blocos = blocos[blocos["grupo"].isin(["USP", area])]
    # I1: carreiras selecionadas (só há carreira no QASE, até 2022)
    cods = [c for c in estado["carreiras"] if not area or AREA_CARREIRA.get(c) == area]
    car = d[(d["nivel"] == "carreira") & d["cod_carreira"].isin(cods)].copy()
    # a carreira entra inteira (todas as etapas) só se tiver o mínimo de respondentes entre os matriculados
    ok = car.loc[(car["etapa"] == "matriculados") & (car["respondentes"] >= estado["min_resp"]), "cod_carreira"]
    car = car[car["cod_carreira"].isin(ok)]
    car["grupo"] = car["cod_carreira"].astype(int)
    return pd.concat([blocos, car]).dropna(subset=[indicador]), fonte


def criar_grafico_funil(df, estado, rotulo=None):
    """Um painel por ano. Cada linha liga o valor do indicador nas etapas, para a USP e cada área.

    A inclinação mostra o filtro do vestibular: linha descendo = o grupo perde espaço até a matrícula.
    2ª entrega: os dois anos comparados são o início e o fim do período (I3/I4); a área escolhida (I2)
    e as carreiras selecionadas (I1, em vermelho) entram como linhas. Clicar numa linha de área detalha a área.
    """
    indicador = estado["indicador"]
    anos = sorted({estado["periodo"][0], estado["periodo"][1]})
    rotulo = rotulo or indicador
    paineis = [(ano, *_dados_do_ano(df, ano, indicador, estado)) for ano in anos]
    valores_globais = [v for _, d_ano, _ in paineis if not d_ano.empty for v in d_ano[indicador].dropna()]
    y_min = min(valores_globais) if valores_globais else 0
    y_max = max(valores_globais) if valores_globais else 100
    span_global = (y_max - y_min) or 1
    folga = 0.095 * span_global

    fig = make_subplots(rows=1, cols=len(anos), shared_yaxes=True,
                        horizontal_spacing=0.26 if len(anos) > 1 else 0.08,
                        subplot_titles=[str(a) for a in anos])
    for col, (ano, d, fonte) in enumerate(paineis, start=1):
        # os títulos dos painéis são as primeiras anotações da figura
        fig.layout.annotations[col - 1].text = f"{ano} ({'QASE' if fonte == 'qase' else 'Anuário'})"
        if d.empty:
            fig.add_annotation(text="Sem dados deste indicador<br>neste ano", showarrow=False,
                               x=0.5, y=0.5, xref=f"x{col if col > 1 else ''} domain",
                               yref=f"y{col if col > 1 else ''} domain", font=dict(color="gray", size=13))
            continue
        etapas = [e for e in ETAPAS if e in set(d["etapa"])]
        rotulos = []
        for grupo, g in d.groupby("grupo", sort=False):
            g = g.set_index("etapa").reindex(etapas)
            carreira = not isinstance(grupo, str)
            nome = nome_curto(grupo, 22) if carreira else grupo
            # a USP fica por cima e mais grossa; as áreas, mais finas; no drill-down a USP vira referência cinza
            largura = 4 if grupo == "USP" and not estado["area"] else 2.5
            cor = COR_SELECAO if carreira else ("#888888" if grupo == "USP" and estado["area"] else CORES_AREA[grupo])
            if carreira and grupo == estado["foco"]:
                largura = 4
            fig.add_trace(go.Scatter(
                x=[ETAPAS[e] for e in etapas], y=g[indicador], name=nome, legendgroup=nome,
                showlegend=False, mode="lines+markers",
                line=dict(color=cor, width=largura, dash="solid" if not carreira else "dashdot"),
                marker=dict(size=9, symbol="x" if carreira else SIMBOLOS_AREA[grupo]),
                customdata=[[r, grupo] for r in g["respondentes"].fillna(0)],
                hovertemplate=f"{nome}, %{{x}}: %{{y:.1f}}%<br>%{{customdata[0]}} respondentes<extra></extra>",
            ), row=1, col=col)
            # rótulo direto na ponta da linha: o nome do grupo e a variação do inscrito ao matriculado
            # (é a resposta da Q2); substitui a legenda
            ultimo = g[indicador].dropna()
            # com mais de 3 carreiras, os nomes delas ficam só no hover (não cabem como rótulo)
            if ultimo.empty or (carreira and d["grupo"].map(lambda x: not isinstance(x, str)).sum() > 3 * len(etapas)):
                continue
            texto = f"<b>{nome}</b>"
            if {"inscritos", "matriculados"} <= set(etapas):
                delta = g.loc["matriculados", indicador] - g.loc["inscritos", indicador]
                if delta == delta:
                    texto += f" {delta:+.1f} pp".replace(".", ",").replace("-", "−")
            rotulos.append((cor, ETAPAS[ultimo.index[-1]], ultimo.iloc[-1], texto))
        for (cor, x, _, texto), y in zip(rotulos, espalhar([v for _, _, v, _ in rotulos], folga)):
            fig.add_annotation(x=x, y=y, text=texto, showarrow=False, xanchor="left", xshift=8,
                               bgcolor="rgba(255,255,255,0.82)", borderpad=1,
                               font=dict(color=cor, size=11), row=1, col=col)
    nivel = estado["area"] or "USP e áreas"
    fig.update_layout(title=f"Do inscrito ao matriculado: {rotulo} · {nivel}"
                            "<br><sup>Os dois anos são o início e o fim do período. Clique numa área para detalhá-la.</sup>",
                      plot_bgcolor="white", showlegend=False,
                      margin=dict(l=70, r=200, t=115, b=55), height=490, separators=",.")
    fig.update_yaxes(title_text=rotulo, row=1, col=1)
    fig.update_yaxes(showgrid=True, gridcolor="LightGray", ticksuffix="%", automargin=True,
                     range=[y_min - 0.10 * span_global, y_max + 0.14 * span_global] if valores_globais else None)
    fig.update_xaxes(automargin=True)
    return fig
