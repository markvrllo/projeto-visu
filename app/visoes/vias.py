"""Visão 6 (frente C): small multiples por via de ingresso, Fuvest × ENEM-USP × Provão Paulista (Q6).

Anuário USP 2025–2026, total da USP ou de uma área (drill-down, I2). Um painel por indicador, com a mesma
escala de 0 a 100% em todos, para comparar painéis entre si. A barra é o matriculado e o traço preto é o
inscrito da mesma via: a distância entre eles é o funil daquela via.
Só aparecem os indicadores que pelo menos duas vias publicam (cada via tem um questionário diferente).

Lê do estado: período (ano final; antes de 2025 usa 2026), área e via escolhida.
Escreve no estado: clicar numa barra escolhe a via, e as visões 1 e 2 passam a mostrar essa via.
"""
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dados import CORES_VIA, CURTOS, INDICADORES, VIAS, br, figura_vazia

POR_LINHA = 3


def criar_vias(df, estado):
    ano = 2025 if estado["periodo"][1] == 2025 else 2026
    d = df[(df["fonte"] == "anuario") & (df["ano"] == ano) & (df["modalidade"] == "Todas")]
    d = d[(d["nivel"] == "area") & (d["area"] == estado["area"])] if estado["area"] else d[d["nivel"] == "usp"]
    if d.empty:
        return figura_vazia(f"Sem dados do Anuário {ano} para este nível")
    mat = d[d["etapa"] == "matriculados"].set_index("ingresso")
    ins = d[d["etapa"] == "inscritos"].set_index("ingresso")
    vias = [v for v in VIAS if v in mat.index]
    indicadores = [c for c in INDICADORES if mat[c].notna().sum() >= 2]
    if not indicadores:
        return figura_vazia("As vias deste ano não têm indicadores em comum")

    linhas = -(-len(indicadores) // POR_LINHA)
    fig = make_subplots(rows=linhas, cols=POR_LINHA, subplot_titles=[CURTOS[c] for c in indicadores],
                        shared_yaxes=True, vertical_spacing=0.16, horizontal_spacing=0.05)
    escolhida = estado["ingresso"]
    for i, c in enumerate(indicadores):
        lin, col = i // POR_LINHA + 1, i % POR_LINHA + 1
        valores = [mat.loc[v, c] for v in vias]
        fig.add_trace(go.Bar(
            x=[VIAS[v] for v in vias], y=valores, customdata=vias, showlegend=False,
            marker=dict(color=[CORES_VIA[v] for v in vias],
                        opacity=[1 if v == escolhida else 0.45 for v in vias],
                        line=dict(color=["black" if v == escolhida else "rgba(0,0,0,0)" for v in vias], width=2.5)),
            text=[("" if x != x else f"{br(x)}%") for x in valores], textposition="inside",
            insidetextanchor="start", textfont=dict(color="black"), constraintext="none",
            hovertemplate="%{x}, matriculados: %{y:.1f}%<extra>" + CURTOS[c] + "</extra>"), row=lin, col=col)
        # via sem o indicador: aviso escrito no lugar da barra, para a falta não ser lida como zero
        for v, x in zip(vias, valores):
            if x != x:
                fig.add_annotation(x=VIAS[v], y=3, yanchor="bottom", text="sem dado", showarrow=False,
                                   font=dict(size=12, color="#555555"), row=lin, col=col)
        fig.add_trace(go.Scatter(
            x=[VIAS[v] for v in vias], y=[ins.loc[v, c] if v in ins.index else None for v in vias],
            customdata=vias, mode="markers", showlegend=(i == 0), name="inscritos (traço)",
            marker=dict(symbol="line-ew-open", size=34, color="black", line=dict(width=3)),
            hovertemplate="%{x}, inscritos: %{y:.1f}%<extra>" + CURTOS[c] + "</extra>"), row=lin, col=col)
    fig.update_yaxes(range=[0, 105], ticksuffix="%", gridcolor="LightGray")
    fig.update_xaxes(tickfont=dict(size=10))
    nivel = estado["area"] or "USP inteira"
    fig.update_layout(title=f"Perfil dos matriculados por via de ingresso · {nivel} · Anuário {ano}",
                      plot_bgcolor="white", separators=",.", height=260 * linhas + 120,
                      margin=dict(l=60, r=30, t=100, b=85),
                      # legenda embaixo, longe dos títulos dos painéis
                      legend=dict(orientation="h", y=0, yref="container", yanchor="bottom", x=0.5,
                                  xanchor="center", font=dict(size=12)))
    return fig
