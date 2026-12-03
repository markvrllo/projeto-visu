"""Estado compartilhado do app (2ª entrega): um dicionário guardado num dcc.Store.

Regra do app: **as interações só escrevem no estado e as visões só leem o estado.**
Toda interação passa pela função `aplicar`, que recebe o estado atual, o nome do gatilho (qual
controle ou gráfico disparou) e o valor que ele mandou, e devolve o estado novo. Ela não depende do
Dash, então dá para testar sem abrir o navegador (tests/test_app.py).

Campos do estado:
    periodo                [ano inicial, ano final]          I3 (slider), I4 (arrastar na visão 1) e clique no heatmap
    area                   None (USP inteira) ou uma área    I2 (drill-down)
    carreiras              lista de códigos selecionados     I1 (laço na visão 7, brush nas paralelas, clique no heatmap, lista)
    foco                   código da carreira do painel      I5 (detalhes sob demanda)
    ano_foco               ano selecionado no heatmap        clique na célula (carreira × ano) do heatmap
    periodo_antes_heatmap  período guardado antes do clique  restaurado ao desmarcar a célula do heatmap
    paralelas_filtros      {coluna: [[min, max], ...]}       brushing ativo nos eixos das coordenadas paralelas
    modalidade             Todas, AC, EP ou PPI              I3
    ingresso               fuvest, enem-usp, provao-paulista I3 e clique na visão 6
    indicador, etapa, min_resp                               controles que já existiam na 1ª entrega
"""
import math

from dados import ANO_MAX, ANO_MIN, AREAS, CARREIRAS_ICMC, INDICADORES, NIVEL_PARA_AREA, NOMES_CARREIRA, VIAS, anos_carreira, df
from visoes.paralelas import _dados_paralelas, carreiras_filtradas_paralelas, extrair_filtros_paralelas

ESTADO_INICIAL = {
    "periodo": [ANO_MIN, ANO_MAX],
    "area": None,
    "carreiras": [],
    "foco": None,
    "ano_foco": None,
    "periodo_antes_heatmap": None,
    "paralelas_filtros": {},
    "modalidade": "Todas",
    "ingresso": "fuvest",
    "indicador": "pct_escola_publica",
    "etapa": "matriculados",
    "min_resp": 20,
}

# gatilhos que só copiam o valor do controle para o campo de mesmo nome
_SIMPLES = {"modalidade", "ingresso", "indicador", "etapa", "min_resp"}
_RECALCULAR_PARALELAS = {"periodo", "brush_serie", "nivel", "clique_serie", "clique_funil", "area", "etapa",
                         "modalidade", "min_resp"}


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


def _extrair_carreira_e_ano_heatmap(ponto):
    """Extrai (cod_carreira, ano) de um ponto clicado no heatmap (aceita customdata escalar ou [cod, ano])."""
    cd = ponto.get("customdata")
    cod = cd[0] if isinstance(cd, (list, tuple)) else cd
    ano = None
    if isinstance(cd, (list, tuple)) and len(cd) >= 2 and cd[1] is not None:
        try:
            ano = int(cd[1])
        except (TypeError, ValueError):
            ano = None
    elif ponto.get("x") is not None:
        try:
            ano = int(str(ponto["x"]).split("<")[0])
        except (TypeError, ValueError):
            ano = None
    if ano is not None and not (ANO_MIN <= ano <= ANO_MAX):
        ano = None
    return cod, ano


def _focar_heatmap(estado, cod, ano):
    """Clique numa célula do heatmap: seleciona carreira e ano; clicar na mesma célula desfaz."""
    cod = int(cod)
    estado["paralelas_filtros"] = {}
    mesma_celula = estado["foco"] == cod and (ano is None or estado.get("ano_foco") == ano)
    if mesma_celula:
        estado["foco"] = None
        estado["carreiras"] = [c for c in estado["carreiras"] if c != cod]
        if estado.get("ano_foco") is not None:
            estado["ano_foco"] = None
            estado["periodo"] = list(estado.get("periodo_antes_heatmap") or [ANO_MIN, ANO_MAX])
            estado["periodo_antes_heatmap"] = None
    else:
        estado["foco"] = cod
        if cod not in estado["carreiras"]:
            estado["carreiras"] = estado["carreiras"] + [cod]
        if ano is not None:
            if estado.get("periodo_antes_heatmap") is None:
                estado["periodo_antes_heatmap"] = list(estado["periodo"])
            estado["ano_foco"] = ano
            estado["periodo"] = [ano, ano]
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


def _aplicar_filtros_paralelas(estado):
    """Atualiza `carreiras` a partir dos filtros ativos nas coordenadas paralelas."""
    etapa = estado["etapa"] if estado["etapa"] in ("inscritos", "matriculados") else "matriculados"
    _, ano = anos_carreira(estado["periodo"])
    d, _ = _dados_paralelas(df, ano, etapa, estado["min_resp"], estado["area"], estado["modalidade"])
    cods = carreiras_filtradas_paralelas(d, estado["paralelas_filtros"])
    estado["carreiras"] = cods
    if estado["foco"] not in cods:
        estado["foco"] = None
    return estado


def aplicar(estado, gatilho, valor):
    estado = {**ESTADO_INICIAL, **(estado or {})}
    estado["carreiras"] = list(estado["carreiras"])
    estado["periodo"] = list(estado["periodo"])
    estado["paralelas_filtros"] = {k: [list(r) for r in v] for k, v in (estado.get("paralelas_filtros") or {}).items()}
    if estado.get("periodo_antes_heatmap") is not None:
        estado["periodo_antes_heatmap"] = list(estado["periodo_antes_heatmap"])

    if gatilho in _SIMPLES:
        if valor is not None:
            estado[gatilho] = valor
    elif gatilho == "periodo":                      # I3: range slider
        if valor:
            estado["periodo"] = sorted(int(v) for v in valor)
            estado["ano_foco"] = None
            estado["periodo_antes_heatmap"] = None
    elif gatilho == "brush_serie":                  # I4: arrastar um intervalo de anos na visão 1
        faixa = ((valor or {}).get("range") or {}).get("x")
        if faixa:
            ini = max(ANO_MIN, math.ceil(min(faixa)))
            fim = min(ANO_MAX, math.floor(max(faixa)))
            if ini <= fim:
                estado["periodo"] = [ini, fim]
                estado["ano_foco"] = None
                estado["periodo_antes_heatmap"] = None
    elif gatilho == "nivel":                        # I2: botões do breadcrumb
        area_norm = NIVEL_PARA_AREA.get(valor, valor)
        estado["area"] = area_norm if area_norm in AREAS else None
    elif gatilho in ("clique_serie", "clique_funil"):
        pontos = _pontos(valor)
        if pontos and isinstance(pontos[0].get("customdata"), list):
            estado = _clique_em_grupo(estado, pontos[0]["customdata"][-1])
    elif gatilho == "brush_paralelas":              # I1: arrastar faixas nos eixos das coordenadas paralelas
        etapa = estado["etapa"] if estado["etapa"] in ("inscritos", "matriculados") else "matriculados"
        _, ano = anos_carreira(estado["periodo"])
        _, eixos = _dados_paralelas(df, ano, etapa, estado["min_resp"], estado["area"], estado["modalidade"])
        filtros, alterou = extrair_filtros_paralelas(valor, eixos, estado["paralelas_filtros"])
        if alterou:
            estado["paralelas_filtros"] = filtros
            if not filtros:
                estado["carreiras"] = []
                estado["foco"] = None
            else:
                estado = _aplicar_filtros_paralelas(estado)
    elif gatilho == "laco_dispersao":               # I1: laço ou caixa na visão 7
        # o plotly manda uma seleção vazia quando o gráfico é redesenhado; para limpar há o botão
        cods = {int(p["customdata"][0]) for p in _pontos(valor) if p.get("customdata")}
        if cods:
            estado["paralelas_filtros"] = {}
            estado["carreiras"] = sorted(cods)
            if estado["foco"] not in cods:
                estado["foco"] = None
    elif gatilho == "clique_dispersao":
        pontos = _pontos(valor)
        if pontos:
            cd = pontos[0].get("customdata")
            cod = cd[0] if isinstance(cd, (list, tuple)) else cd
            if cod is not None and not (isinstance(cod, float) and math.isnan(cod)):
                estado["paralelas_filtros"] = {}
                estado = _focar(estado, cod)
    elif gatilho == "clique_heatmap":
        pontos = _pontos(valor)
        if pontos:
            cod, ano = _extrair_carreira_e_ano_heatmap(pontos[0])
            if cod is not None and not (isinstance(cod, float) and math.isnan(cod)):
                estado = _focar_heatmap(estado, cod, ano)
    elif gatilho == "clique_heatmap_ind":           # clique numa linha da visão 4a troca o indicador
        pontos = _pontos(valor)
        if pontos and pontos[0].get("customdata") in INDICADORES:
            estado["indicador"] = pontos[0]["customdata"]
    elif gatilho == "clique_vias":                  # clique numa barra da visão 6 escolhe a via
        pontos = _pontos(valor)
        if pontos and pontos[0].get("customdata") in VIAS:
            estado["ingresso"] = pontos[0]["customdata"]
    elif gatilho == "lista_carreiras":              # I1 pelo teclado: lista de carreiras
        estado["paralelas_filtros"] = {}
        estado["carreiras"] = [int(c) for c in (valor or [])]
        if estado["foco"] not in estado["carreiras"]:
            estado["foco"] = None
    elif gatilho == "icmc":
        estado["paralelas_filtros"] = {}
        estado["carreiras"] = sorted(c for c in CARREIRAS_ICMC if c in NOMES_CARREIRA)
    elif gatilho == "limpar":
        estado["carreiras"], estado["foco"] = [], None
        estado["paralelas_filtros"] = {}
        if estado.get("ano_foco") is not None:
            estado["ano_foco"] = None
            estado["periodo"] = list(estado.get("periodo_antes_heatmap") or [ANO_MIN, ANO_MAX])
            estado["periodo_antes_heatmap"] = None
    elif gatilho == "fechar_painel":
        estado["foco"] = None
    elif gatilho == "reiniciar":
        estado = {**ESTADO_INICIAL, "carreiras": [], "paralelas_filtros": {}}

    if gatilho in _RECALCULAR_PARALELAS and estado["paralelas_filtros"]:
        estado = _aplicar_filtros_paralelas(estado)
    return estado


def resumo(estado):
    """Uma linha com o estado atual, mostrada no topo do app (o usuário sempre sabe o que está filtrado)."""
    ini, fim = estado["periodo"]
    rotulo_periodo = f"Ano {ini}" if ini == fim else f"Período {ini}–{fim}"
    partes = [rotulo_periodo,
              f"Nível: {estado['area'] or 'USP inteira'}",
              f"Via: {VIAS[estado['ingresso']]}",
              f"Modalidade: {estado['modalidade']}"]
    n = len(estado["carreiras"])
    if n:
        partes.append(f"{n} carreira{'s' if n > 1 else ''} selecionada{'s' if n > 1 else ''}")
    if estado["foco"] is not None:
        partes.append(f"em foco: {NOMES_CARREIRA.get(estado['foco'], estado['foco'])}")
    return " · ".join(partes)
