"""Estado compartilhado do app (2ª entrega): um dicionário guardado num dcc.Store.

Regra do app: **as interações só escrevem no estado e as visões só leem o estado.**
Toda interação passa pela função `aplicar`, que recebe o estado atual, o nome do gatilho (qual
controle ou gráfico disparou) e o valor que ele mandou, e devolve o estado novo. Ela não depende do
Dash, então dá para testar sem abrir o navegador (tests/test_estado.py).

Campos do estado:
    periodo     [ano inicial, ano final]          I3 (slider) e I4 (arrastar na visão 1)
    area        None (USP inteira) ou uma área    I2 (drill-down)
    carreiras   lista de códigos selecionados     I1 (laço na visão 7, clique no heatmap, lista)
    foco        código da carreira do painel      I5 (detalhes sob demanda)
    modalidade  Todas, AC, EP ou PPI              I3
    ingresso    fuvest, enem-usp, provao-paulista I3 e clique na visão 6
    indicador, etapa, min_resp                    controles que já existiam na 1ª entrega
"""
import math

from dados import ANO_MAX, ANO_MIN, AREAS, CARREIRAS_ICMC, INDICADORES, NOMES_CARREIRA, VIAS

ESTADO_INICIAL = {
    "periodo": [ANO_MIN, ANO_MAX],
    "area": None,
    "carreiras": [],
    "foco": None,
    "modalidade": "Todas",
    "ingresso": "fuvest",
    "indicador": "pct_escola_publica",
    "etapa": "matriculados",
    "min_resp": 20,
}

# gatilhos que só copiam o valor do controle para o campo de mesmo nome
_SIMPLES = {"modalidade", "ingresso", "indicador", "etapa", "min_resp"}


def _pontos(evento):
    return (evento or {}).get("points") or []


def _focar(estado, cod):
    """Clique numa carreira: abre o painel dela (I5) e a inclui na seleção (I1).
    Clicar de novo na carreira que já está em foco desfaz as duas coisas."""
    cod = int(cod)
    if estado["foco"] == cod:
        estado["foco"] = None
        estado["carreiras"] = [c for c in estado["carreiras"] if c != cod]
    else:
        estado["foco"] = cod
        if cod not in estado["carreiras"]:
            estado["carreiras"] = estado["carreiras"] + [cod]
    return estado


def _clique_em_grupo(estado, chave):
    """Clique numa linha da visão 1 ou 2: USP ou área fazem o drill-down (I2); carreira abre o painel (I5)."""
    if chave in AREAS:
        estado["area"] = None if estado["area"] == chave else chave
    elif chave == "USP":
        estado["area"] = None
    elif chave is not None:
        estado = _focar(estado, chave)
    return estado


def aplicar(estado, gatilho, valor):
    estado = {**ESTADO_INICIAL, **(estado or {})}
    estado["carreiras"] = list(estado["carreiras"])

    if gatilho in _SIMPLES:
        if valor is not None:
            estado[gatilho] = valor
    elif gatilho == "periodo":                      # I3: range slider
        if valor:
            estado["periodo"] = sorted(int(v) for v in valor)
    elif gatilho == "brush_serie":                  # I4: arrastar um intervalo de anos na visão 1
        faixa = ((valor or {}).get("range") or {}).get("x")
        if faixa:
            ini = max(ANO_MIN, math.ceil(min(faixa)))
            fim = min(ANO_MAX, math.floor(max(faixa)))
            if ini <= fim:
                estado["periodo"] = [ini, fim]
    elif gatilho == "nivel":                        # I2: botões do breadcrumb
        estado["area"] = valor if valor in AREAS else None
    elif gatilho in ("clique_serie", "clique_funil"):
        pontos = _pontos(valor)
        if pontos and isinstance(pontos[0].get("customdata"), list):
            estado = _clique_em_grupo(estado, pontos[0]["customdata"][-1])
    elif gatilho == "laco_dispersao":               # I1: laço ou caixa na visão 7
        # o plotly manda uma seleção vazia quando o gráfico é redesenhado; para limpar há o botão
        cods = {int(p["customdata"][0]) for p in _pontos(valor) if p.get("customdata")}
        if cods:
            estado["carreiras"] = sorted(cods)
            if estado["foco"] not in cods:
                estado["foco"] = None
    elif gatilho in ("clique_dispersao", "clique_heatmap"):
        pontos = _pontos(valor)
        if pontos:
            cd = pontos[0].get("customdata")
            cod = cd[0] if isinstance(cd, list) else cd
            if cod is not None and not (isinstance(cod, float) and math.isnan(cod)):
                estado = _focar(estado, cod)
    elif gatilho == "clique_heatmap_ind":           # clique numa linha da visão 4a troca o indicador
        pontos = _pontos(valor)
        if pontos and pontos[0].get("customdata") in INDICADORES:
            estado["indicador"] = pontos[0]["customdata"]
    elif gatilho == "clique_vias":                  # clique numa barra da visão 6 escolhe a via
        pontos = _pontos(valor)
        if pontos and pontos[0].get("customdata") in VIAS:
            estado["ingresso"] = pontos[0]["customdata"]
    elif gatilho == "lista_carreiras":              # I1 pelo teclado: lista de carreiras
        estado["carreiras"] = [int(c) for c in (valor or [])]
        if estado["foco"] not in estado["carreiras"]:
            estado["foco"] = None
    elif gatilho == "icmc":
        estado["carreiras"] = sorted(c for c in CARREIRAS_ICMC if c in NOMES_CARREIRA)
    elif gatilho == "limpar":
        estado["carreiras"], estado["foco"] = [], None
    elif gatilho == "fechar_painel":
        estado["foco"] = None
    elif gatilho == "reiniciar":
        estado = {**ESTADO_INICIAL, "carreiras": []}
    return estado


def resumo(estado):
    """Uma linha com o estado atual, mostrada no topo do app (o usuário sempre sabe o que está filtrado)."""
    partes = [f"Período {estado['periodo'][0]}–{estado['periodo'][1]}",
              f"Nível: {estado['area'] or 'USP inteira'}",
              f"Via: {VIAS[estado['ingresso']]}",
              f"Modalidade: {estado['modalidade']}"]
    n = len(estado["carreiras"])
    if n:
        partes.append(f"{n} carreira{'s' if n > 1 else ''} selecionada{'s' if n > 1 else ''}")
    if estado["foco"] is not None:
        partes.append(f"em foco: {NOMES_CARREIRA.get(estado['foco'], estado['foco'])}")
    return " · ".join(partes)
