"""Visão 3: coordenadas paralelas com todas as carreiras de um ano (QASE, 2013–2022)."""
import re

import pandas as pd
import plotly.graph_objects as go

from dados import CORES_AREA, CURTOS, INDICADORES

AREAS = ["Biológicas", "Exatas", "Humanas"]
COR_DESTAQUE, COR_OUTROS = "#D55E00", "#BBBBBB"
_DIM_RE = re.compile(r"^dimensions\[(\d+)\]\.constraintrange$")


def _eh_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x


def _eh_par(x):
    return isinstance(x, (list, tuple)) and len(x) == 2 and _eh_numero(x[0]) and _eh_numero(x[1])


def normalizar_intervalos(valor):
    """Converte o constraintrange do Plotly (simples, aninhado ou nulo) em lista de pares [min, max]."""
    if valor is None or not isinstance(valor, (list, tuple)):
        return []
    # O restyleData do Plotly costuma embrulhar o valor do traço em uma lista externa de tamanho 1
    if len(valor) == 1:
        interno = valor[0]
        if interno is None:
            return []
        if isinstance(interno, (list, tuple)):
            valor = interno
    if _eh_par(valor):
        a, b = float(valor[0]), float(valor[1])
        return [[min(a, b), max(a, b)]]
    return [[min(float(p[0]), float(p[1])), max(float(p[0]), float(p[1]))]
            for p in valor if _eh_par(p)]


def _dados_paralelas(df, ano, etapa, min_respondentes=20, area=None, modalidade="Todas"):
    """Filtra as carreiras válidas e retorna (DataFrame, eixos) na ordem exibida pelo Parcoords."""
    d = df[(df["ingresso"] == "fuvest") & (df["modalidade"] == modalidade)]
    d = d[(d["nivel"] == "carreira") & (d["ano"] == ano) & (d["etapa"] == etapa)
          & (d["respondentes"] >= min_respondentes)].copy()
    if area:
        d = d[d["area"] == area]
    # eixos: só os indicadores que existem neste ano (pai e mãe somem em 2022)
    eixos = [c for c in INDICADORES if d[c].notna().any()]
    d = d.dropna(subset=eixos)
    if not d.empty:
        d["area_num"] = d["area"].map({a: i for i, a in enumerate(AREAS)})
    return d, eixos


def extrair_filtros_paralelas(restyle_data, eixos, filtros_atuais=None):
    """Atualiza o mapa {coluna: [[min, max], ...]} a partir de um evento restyleData do go.Parcoords."""
    filtros = {k: [list(r) for r in v] for k, v in (filtros_atuais or {}).items()}
    if not isinstance(restyle_data, (list, tuple)) or not restyle_data or not isinstance(restyle_data[0], dict):
        return filtros, False
    colunas = ["area_num"] + list(eixos)
    edicoes = restyle_data[0]
    alterou = False

    def _aplicar_dim(idx, val):
        nonlocal alterou
        if 0 <= idx < len(colunas):
            col = colunas[idx]
            intervalos = normalizar_intervalos(val)
            if intervalos:
                filtros[col] = intervalos
            else:
                filtros.pop(col, None)
            alterou = True

    for chave, val in edicoes.items():
        m = _DIM_RE.match(str(chave))
        if m:
            _aplicar_dim(int(m.group(1)), val)
        elif chave == "dimensions" and isinstance(val, (list, tuple)):
            dims = val[0] if len(val) == 1 and isinstance(val[0], (list, tuple)) else val
            for idx, dim in enumerate(dims):
                if isinstance(dim, dict) and "constraintrange" in dim:
                    _aplicar_dim(idx, dim["constraintrange"])
    return filtros, alterou


def carreiras_filtradas_paralelas(d, filtros):
    """Retorna os cod_carreira em `d` que satisfazem todos os intervalos ativos em `filtros`."""
    if d.empty or not filtros:
        return []
    mascara = pd.Series(True, index=d.index)
    for col, intervalos in filtros.items():
        if col not in d.columns or not intervalos:
            continue
        ok_eixo = pd.Series(False, index=d.index)
        for lo, hi in intervalos:
            ok_eixo = ok_eixo | d[col].between(lo, hi)
        mascara = mascara & ok_eixo
    return sorted(int(c) for c in d.loc[mascara, "cod_carreira"])


def criar_grafico_paralelas(df, ano, etapa, min_respondentes=20, destaque=(), area=None, modalidade="Todas",
                            filtros=None):
    """destaque: códigos das carreiras selecionadas no estado (I1). Vazio = cor por área.
    area: com o drill-down (I2), só as carreiras da área.
    filtros: intervalos ativos por eixo (constraintrange) preservados ao redesenhar."""
    d, eixos = _dados_paralelas(df, ano, etapa, min_respondentes, area, modalidade)
    alvo = set(destaque)
    destaque = "selecao" if (alvo or filtros) else "area"
    if d.empty:
        fig = go.Figure()
        fig.add_annotation(text="Sem carreiras para este filtro", showarrow=False, x=0.5, y=0.5,
                           xref="paper", yref="paper", font=dict(color="gray", size=14))
        fig.update_layout(height=300, xaxis_visible=False, yaxis_visible=False, plot_bgcolor="white")
        return fig
    if destaque != "area":
        # as carreiras destacadas vão para o fim, para serem desenhadas por cima das outras
        d = d.assign(_dest=d["cod_carreira"].isin(alvo)).sort_values("_dest")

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

    def _faixa(col):
        intervalos = (filtros or {}).get(col)
        if not intervalos:
            return {}
        return {"constraintrange": intervalos[0] if len(intervalos) == 1 else intervalos}

    # o 1º eixo é a área: serve de legenda e permite filtrar uma área arrastando sobre ele
    dimensoes = [dict(label="Área", values=d["area_num"], tickvals=[0, 1, 2], ticktext=AREAS, **_faixa("area_num"))]
    dimensoes += [dict(label=CURTOS[c] + " (%)", values=d[c], range=[0, 100], **_faixa(c)) for c in eixos]
    # rangefont transparente: esconde os "0" e "100" repetidos em cima e embaixo de cada eixo
    fig = go.Figure(go.Parcoords(line=cor, dimensions=dimensoes,
                                 rangefont=dict(color="rgba(0,0,0,0)"),
                                 labelfont=dict(size=10),
                                 domain=dict(x=[0.02, 0.98], y=[0.10, 0.86])))
    fig.update_layout(title=dict(text=f"{len(d)} carreiras em {ano} · {area or 'USP inteira'} ({etapa}, mín. {min_respondentes} "
                                     "respondentes)<br><sup>O ano é o fim do período (até 2022). Arraste sobre um eixo para "
                                     "filtrar e destacar nas demais visões.</sup>", y=0.97, yanchor="top"),
                      margin=dict(l=70, r=50, t=115, b=45), height=540, font=dict(size=12))
    # legenda embaixo do gráfico (as coordenadas paralelas do plotly não têm legenda própria)
    fig.add_annotation(text=legenda, x=0, y=-0.06, xref="paper", yref="paper", xanchor="left",
                       showarrow=False, font=dict(size=12))
    return fig


def opcoes_carreiras(df, ano):
    d = df[(df["nivel"] == "carreira") & (df["ano"] == ano)].drop_duplicates("cod_carreira")
    return [{"label": f"{int(c)} {n}", "value": int(c)} for c, n in sorted(zip(d["cod_carreira"], d["carreira"]))]
