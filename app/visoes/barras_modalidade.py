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
    difs, pequeno = {}, []
    for mod in ("EP", "PPI"):
        for ano in sorted({ini, fim}):
            base = d[d["ano"] == ano].set_index("modalidade")
            if not {"AC", mod} <= set(base.index):
                continue
            if base.loc[mod, "respondentes"] < estado["min_resp"]:
                pequeno.append(f"{mod} {ano}")
            difs[(mod, ano)] = {c: base.loc[mod, c] - base.loc["AC", c] for c in INDICADORES
                                if c not in CRITERIO[mod]}
    mods = [m for m in ("EP", "PPI") if (m, fim) in difs]
    if not mods:
        return figura_vazia(f"Sem as modalidades AC, EP e PPI para {nome} em {fim}")

    def valor(mod, ano, c):
        v = difs.get((mod, ano), {}).get(c)
        return None if v is None or v != v else float(v)

    # só os indicadores com algum valor (escola pública, critério das duas cotas, some)
    anos = sorted({ini, fim})
    usados = [c for c in INDICADORES if any(valor(m, a, c) is not None for m in mods for a in anos)]
    linha = {c: i for i, c in enumerate(usados)}
    # cada modalidade na sua faixa da linha; o losango fica na mesma faixa da barra que ele compara
    desloc = {"EP": -0.2, "PPI": 0.2} if len(mods) == 2 else {mods[0]: 0.0}
    fig = go.Figure()
    todos = []
    for mod in mods:
        cs = [c for c in usados if valor(mod, fim, c) is not None]
        xs = [valor(mod, fim, c) for c in cs]
        ys = [linha[c] + desloc[mod] for c in cs]
        fig.add_trace(go.Bar(
            y=ys, x=xs, orientation="h", width=0.38, name=f"{mod} − AC em {fim}", marker=ESTILO[mod],
            customdata=[CURTOS[c] for c in cs],
            hovertemplate=f"{mod} − AC, %{{customdata}}: %{{x:.1f}} p.p. ({fim})<extra></extra>"))
        todos += xs
        antes = {}
        if ini != fim and (mod, ini) in difs:
            antes = {c: valor(mod, ini, c) for c in usados if valor(mod, ini, c) is not None}
            fig.add_trace(go.Scatter(
                y=[linha[c] + desloc[mod] for c in antes], x=list(antes.values()), mode="markers",
                name=f"{mod} − AC em {ini}", customdata=[CURTOS[c] for c in antes],
                # losango de miolo branco: aparece tanto sobre a barra da mesma cor quanto sobre o fundo
                marker=dict(symbol="diamond", size=12, color="white", line=dict(color=ESTILO[mod]["color"], width=2.5)),
                hovertemplate=f"{mod} − AC, %{{customdata}}: %{{x:.1f}} p.p. ({ini})<extra></extra>"))
            todos += list(antes.values())
        # o valor vai depois da marca mais distante do zero (barra ou losango do mesmo lado), sem cobrir o losango
        for c, x, y in zip(cs, xs, ys):
            ponta = x
            x0 = antes.get(c)
            if x0 is not None and x0 * x > 0 and abs(x0) > abs(x):
                ponta = x0
            positivo = x >= 0
            fig.add_annotation(x=ponta, y=y, text=f"{br(x)} pp", showarrow=False,
                               xanchor="left" if positivo else "right", xshift=9 if positivo else -9,
                               font=dict(size=12))
    folga = max(abs(v) for v in todos) * 1.35
    fig.update_xaxes(range=[-folga, folga])
    fig.add_vline(x=0, line_color="black", line_width=1.5)
    fig.add_annotation(x=0, y=1.0, yref="paper", yanchor="bottom", text="0 = igual à AC", showarrow=False,
                       font=dict(size=11))
    aviso = (f"<br><sup>Atenção: poucos respondentes ({', '.join(pequeno)}); a diferença oscila muito.</sup>"
             if pequeno else "")
    fig.update_layout(
        title=f"Quanto EP e PPI diferem da ampla concorrência · {nome} · {etapa}{aviso}",
        plot_bgcolor="white", separators=",.", height=480, margin=dict(l=110, r=40, t=90, b=60),
        legend=dict(orientation="h", y=-0.12), xaxis=dict(title="diferença em relação à AC (p.p.)",
                                                          zeroline=False, gridcolor="LightGray"),
        yaxis=dict(tickvals=list(range(len(usados))), ticktext=[CURTOS[c] for c in usados],
                   range=[len(usados) - 0.5, -0.5], showgrid=False))
    fig.add_annotation(text="Escola pública e PPI ficam de fora onde são o critério da própria cota.",
                       x=0, y=0, xref="paper", yref="paper", yshift=-75, xanchor="left", showarrow=False,
                       font=dict(size=11, color="#444"))
    return fig
