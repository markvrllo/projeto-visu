"""Visão 5 (frente B): barras divergentes EP e PPI em relação à ampla concorrência (Q5).

Para cada indicador: % entre os alunos de EP (ou PPI) − % entre os de AC, em pontos percentuais. A barra
é o ano final do período; o losango vazado, o ano inicial, para ver se a distância diminuiu.
Indicadores que são o próprio critério da cota (escola pública em EP e PPI; PPI em PPI) ficam de fora,
porque valem ~100% por definição.

Lê do estado: período, área (I2), carreira em foco (I5), etapa e mínimo de respondentes.
"""
import plotly.graph_objects as go

from dados import CURTOS, INDICADORES, NOMES_CARREIRA, br, figura_vazia, limitar

CRITERIO = {"EP": {"pct_escola_publica"}, "PPI": {"pct_escola_publica", "pct_PPI"}}
ESTILO = {"EP": dict(color="#0072B2", pattern=dict(shape="")),
          "PPI": dict(color="#CC79A7", pattern=dict(shape="/", fgcolor="white"))}
ANO_INI, ANO_FIM = 2019, 2022  # modalidades só existem no QASE de 2019 a 2022


def _recorte(df, estado):
    """De onde sai a comparação: carreira em foco > área > USP inteira."""
    d = df[(df["fonte"] == "qase") & (df["ingresso"] == "fuvest")]
    etapa = estado["etapa"] if estado["etapa"] in ("inscritos", "matriculados") else "matriculados"
    d = d[d["etapa"] == etapa]
    if estado["foco"] is not None:
        return d[(d["nivel"] == "carreira") & (d["cod_carreira"] == estado["foco"])], \
            NOMES_CARREIRA.get(estado["foco"], str(estado["foco"])), etapa
    if estado["area"]:
        return d[(d["nivel"] == "area") & (d["area"] == estado["area"])], estado["area"], etapa
    return d[d["nivel"] == "usp"], "USP inteira", etapa


def criar_barras_modalidade(df, estado):
    d, nome, etapa = _recorte(df, estado)
    ini = limitar(estado["periodo"][0], ANO_INI, ANO_FIM)
    fim = limitar(estado["periodo"][1], ANO_INI, ANO_FIM)
    indicadores = list(INDICADORES)
    fig = go.Figure()
    todos = []
    algum = False
    pequeno = []
    for mod in ("EP", "PPI"):
        linhas = {}
        for ano in sorted({ini, fim}):
            base = d[d["ano"] == ano].set_index("modalidade")
            if not {"AC", mod} <= set(base.index):
                continue
            if base.loc[mod, "respondentes"] < estado["min_resp"]:
                pequeno.append(f"{mod} {ano}")
            linhas[ano] = {c: base.loc[mod, c] - base.loc["AC", c] for c in indicadores
                           if c not in CRITERIO[mod]}
        if fim not in linhas:
            continue
        todos += [v for ano in linhas for v in linhas[ano].values() if v == v and v is not None]
        algum = True
        ys = [CURTOS[c] for c in indicadores]
        xs = [linhas[fim].get(c) for c in indicadores]
        fig.add_trace(go.Bar(
            y=ys, x=xs, orientation="h", name=f"{mod} − AC em {fim}", marker=ESTILO[mod],
            text=[("" if v is None or v != v else f"{br(v)} pp") for v in xs], textposition="outside",
            hovertemplate=f"{mod} − AC, %{{y}}: %{{x:.1f}} p.p. ({fim})<extra></extra>"))
        if ini != fim and ini in linhas:
            fig.add_trace(go.Scatter(
                y=ys, x=[linhas[ini].get(c) for c in indicadores], mode="markers", name=f"{mod} − AC em {ini}",
                marker=dict(symbol="diamond-open", size=11, color=ESTILO[mod]["color"], line=dict(width=2)),
                hovertemplate=f"{mod} − AC, %{{y}}: %{{x:.1f}} p.p. ({ini})<extra></extra>"))
    if not algum:
        return figura_vazia(f"Sem as modalidades AC, EP e PPI para {nome} em {fim}")
    # some com os indicadores que nenhuma modalidade tem (ex.: escola pública, que é critério das duas)
    usados = {y for t in fig.data for y, x in zip(t.y, t.x) if x is not None and x == x}
    for t in fig.data:
        textos = t.text if t.text is not None else [None] * len(t.y)
        manter = [(y, x, tx) for y, x, tx in zip(t.y, t.x, textos) if y in usados]
        t.y, t.x = [m[0] for m in manter], [m[1] for m in manter]
        if t.text is not None:
            t.text = [m[2] for m in manter]
    folga = max(max(abs(v) for v in todos) * 1.4, 5.0)
    fig.update_xaxes(range=[-folga, folga], automargin=True)
    fig.add_vline(x=0, line_color="black", line_width=1.5)
    fig.add_annotation(x=0, y=1.01, yref="paper", yanchor="bottom", text="0 = igual à AC", showarrow=False,
                       font=dict(size=11))
    aviso = (f"<br><sup>Atenção: poucos respondentes ({', '.join(pequeno)}); a diferença oscila muito.</sup>"
             if pequeno else "")
    fig.update_layout(
        title=f"Quanto EP e PPI diferem da ampla concorrência · {nome} · {etapa}{aviso}", barmode="group",
        plot_bgcolor="white", separators=",.", height=520, margin=dict(l=135, r=50, t=115, b=115),
        legend=dict(orientation="h", y=-0.22, x=0.5, xanchor="center"),
        xaxis=dict(title="diferença em relação à AC (p.p.)", zeroline=False, gridcolor="LightGray"),
        yaxis=dict(autorange="reversed", automargin=True))
    fig.add_annotation(text="Escola pública e PPI ficam de fora onde são o critério da própria cota.",
                       x=0, y=0, xref="paper", yref="paper", yshift=-95, xanchor="left", showarrow=False,
                       font=dict(size=11, color="#444"))
    return fig
