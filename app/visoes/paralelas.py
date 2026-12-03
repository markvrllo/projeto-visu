"""Visão 3: coordenadas paralelas com todas as carreiras de um ano (QASE, 2013–2022)."""
import plotly.graph_objects as go

from dados import CORES_AREA, CURTOS, INDICADORES

AREAS = ["Biológicas", "Exatas", "Humanas"]
COR_DESTAQUE, COR_OUTROS = "#D55E00", "#BBBBBB"


def criar_grafico_paralelas(df, ano, etapa, min_respondentes=20, destaque=(), area=None, modalidade="Todas"):
    """destaque: códigos das carreiras selecionadas no estado (I1). Vazio = cor por área.
    area: com o drill-down (I2), só as carreiras da área."""
    d = df[(df["ingresso"] == "fuvest") & (df["modalidade"] == modalidade)]
    d = d[(d["nivel"] == "carreira") & (d["ano"] == ano) & (d["etapa"] == etapa)
          & (d["respondentes"] >= min_respondentes)].copy()
    if area:
        d = d[d["area"] == area]
    # eixos: só os indicadores que existem neste ano (pai e mãe somem em 2022)
    eixos = [c for c in INDICADORES if d[c].notna().any()]
    d = d.dropna(subset=eixos)
    alvo = set(destaque)
    destaque = "selecao" if alvo else "area"
    if d.empty:
        fig = go.Figure()
        fig.add_annotation(text="Sem carreiras para este filtro", showarrow=False, x=0.5, y=0.5,
                           xref="paper", yref="paper", font=dict(color="gray", size=14))
        fig.update_layout(height=300, xaxis_visible=False, yaxis_visible=False, plot_bgcolor="white")
        return fig
    if destaque != "area":
        # as carreiras destacadas vão para o fim, para serem desenhadas por cima das outras
        d = d.assign(_dest=d["cod_carreira"].isin(alvo)).sort_values("_dest")
    d["area_num"] = d["area"].map({a: i for i, a in enumerate(AREAS)})

    if destaque == "area":
        cor = dict(color=d["area_num"], cmin=0, cmax=2, colorscale=[
            [0, CORES_AREA["Biológicas"]], [1 / 3, CORES_AREA["Biológicas"]],
            [1 / 3, CORES_AREA["Exatas"]], [2 / 3, CORES_AREA["Exatas"]],
            [2 / 3, CORES_AREA["Humanas"]], [1, CORES_AREA["Humanas"]]])
        legenda = "cor = área"
    else:
        cor = dict(color=d["cod_carreira"].isin(alvo).astype(int), cmin=0, cmax=1,
                   colorscale=[[0, COR_OUTROS], [1, COR_DESTAQUE]])
        nomes = d.loc[d["cod_carreira"].isin(alvo), "carreira"].tolist()
        legenda = "em vermelho: " + ("; ".join(nomes) if nomes else "nenhuma carreira selecionada com dados neste filtro")
        if len(legenda) > 220:
            legenda = legenda[:217] + "…"
        # quebra a lista em linhas, para não passar da borda do gráfico
        partes, linha_atual = [], ""
        for pedaco in legenda.split("; "):
            if linha_atual and len(linha_atual) + len(pedaco) > 95:
                partes.append(linha_atual + ";")
                linha_atual = pedaco
            else:
                linha_atual = f"{linha_atual}; {pedaco}" if linha_atual else pedaco
        legenda = "<br>".join(partes + [linha_atual])

    # o 1º eixo é a área: serve de legenda e permite filtrar uma área arrastando sobre ele
    dimensoes = [dict(label="Área", values=d["area_num"], tickvals=[0, 1, 2], ticktext=AREAS)]
    dimensoes += [dict(label=CURTOS[c] + " (%)", values=d[c], range=[0, 100]) for c in eixos]
    # rangefont transparente: esconde os "0" e "100" repetidos em cima e embaixo de cada eixo
    fig = go.Figure(go.Parcoords(line=cor, dimensions=dimensoes,
                                 rangefont=dict(color="rgba(0,0,0,0)")))
    fig.update_layout(title=f"{len(d)} carreiras em {ano} · {area or 'USP inteira'} ({etapa}, mín. {min_respondentes} "
                            "respondentes)<br><sup>O ano é o fim do período (até 2022). Arraste sobre um eixo para "
                            "filtrar por faixa.</sup>",
                      margin=dict(l=70, r=50, t=130, b=90), height=580, font=dict(size=12))
    # legenda embaixo do gráfico (as coordenadas paralelas do plotly não têm legenda própria)
    fig.add_annotation(text=legenda, x=0, y=-0.15, xref="paper", yref="paper", xanchor="left",
                       showarrow=False, font=dict(size=12))
    return fig


def opcoes_carreiras(df, ano):
    d = df[(df["nivel"] == "carreira") & (df["ano"] == ano)].drop_duplicates("cod_carreira")
    return [{"label": f"{int(c)} {n}", "value": int(c)} for c, n in sorted(zip(d["cod_carreira"], d["carreira"]))]
