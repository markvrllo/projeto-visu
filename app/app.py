"""App Dash: perfil socioeconômico de quem entra na USP, antes e depois das cotas.

Visões, uma por arquivo em app/visoes/:
  1. serie.py              Série temporal 2013–2026 da USP e das 3 áreas (Q1).
  2. funil.py              Funil inscritos -> convocados -> matriculados, comparando dois anos (Q2).
  4a. heatmap.py           Razão de representação por indicador e ano, USP ou área, 2013–2026 (Q4). [2ª entrega]
  3. paralelas.py          Coordenadas paralelas com todas as carreiras de um ano (Q3).
  4b. heatmap.py           Razão de representação por carreira e ano, até 2022 (Q4). [2ª entrega]
  5. barras_modalidade.py  EP e PPI em relação à ampla concorrência (Q5).           [2ª entrega]
  6. vias.py               Fuvest × ENEM-USP × Provão Paulista (Q6).                [2ª entrega]
  7. dispersao.py          Carreiras: inscrito × matriculado; origem do brushing (Q4). [2ª entrega]
  painel_carreira.py       Detalhes sob demanda da carreira em foco (I5).          [2ª entrega]

O app tem dois blocos: o panorama (1, 2, 4a, 6), que cobre 2013–2026, e o detalhe por carreira e modalidade
(3, 4b, 5, 7), que só existe até 2022 porque o QASE deixou de ser publicado.

Visões coordenadas (2ª entrega): um único estado, num dcc.Store (ver app/estado.py).
  - Uma função só, `atualizar_estado`, recebe todas as interações e escreve no estado.
  - Cada visão tem um callback que só lê o estado e redesenha o gráfico.

Rodar:  python app/app.py   e abrir http://127.0.0.1:8050
"""
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html
from dash.exceptions import PreventUpdate

from dados import (ANO_MAX, ANO_MIN, AREAS, ETAPAS, INDICADORES, MODALIDADES, NIVEL_IDS, NIVEL_PARA_AREA,
                   NOMES_CARREIRA, USANDO_DEMO, VIAS, anos_carreira, df, rep)
from estado import ESTADO_INICIAL, aplicar, resumo
from visoes.barras_modalidade import criar_barras_modalidade
from visoes.dispersao import criar_dispersao
from visoes.funil import criar_grafico_funil
from visoes.heatmap import criar_heatmap, criar_heatmap_indicadores
from visoes.painel_carreira import criar_painel
from visoes.paralelas import criar_grafico_paralelas
from visoes.serie import criar_grafico_serie
from visoes.vias import criar_vias

app = Dash(__name__, title="Quem entra na USP?")

OPCOES_CARREIRAS = [{"label": f"{n} ({c})", "value": c} for c, n in sorted(NOMES_CARREIRA.items(), key=lambda x: x[1])]


def controle(rotulo, componente, largura="1 1 260px"):
    return html.Div([
        html.Label(rotulo, style={"fontWeight": "bold", "display": "block", "marginBottom": "6px"}),
        componente,
    ], style={"flex": largura, "minWidth": "240px", "boxSizing": "border-box"})


def secao(titulo, texto, grafico_id, interacoes):
    return html.Div(style={"marginBottom": "20px"}, children=[
        html.H3(titulo, style={"marginBottom": "6px"}),
        html.P(texto, style={"margin": "0 0 4px", "lineHeight": "1.45"}),
        html.P("Interações: " + interacoes,
               style={"fontSize": "13px", "color": "#555", "margin": "0 0 10px", "lineHeight": "1.4"}),
        dcc.Graph(id=grafico_id, config={"displaylogo": False}),
    ])


BOTAO = {"margin": "0", "padding": "5px 11px", "cursor": "pointer"}

app.layout = html.Div(style={"fontFamily": "sans-serif", "maxWidth": "1200px", "margin": "auto", "padding": "0 16px"}, children=[
    dcc.Store(id="estado", data=ESTADO_INICIAL),
    html.H2("Quem entra na USP: o perfil dos ingressantes antes e depois das cotas (2013–2026)"),
    html.Div("DADOS FICTÍCIOS DE DEMONSTRAÇÃO: rode o pipeline para usar os dados da Fuvest.",
             style={"background": "#D55E00", "color": "white", "padding": "8px", "fontWeight": "bold"})
    if USANDO_DEMO else None,
    html.P("Fontes: QASE da Fuvest (2013–2022, por carreira e, desde 2019, por modalidade) e Anuário Estatístico "
           "da USP (2022–2026, total e por área, com ENEM-USP e Provão Paulista). As porcentagens vêm de contagens "
           "somadas. Todas as visões estão ligadas: o que você escolhe numa muda as outras."),

    # I3: filtros globais (dynamic query); todos escrevem no estado
    html.Div(style={"display": "flex", "gap": "18px 20px", "flexWrap": "wrap", "padding": "8px 0 14px",
                    "alignItems": "flex-start"}, children=[
        controle("Indicador", dcc.Dropdown(
            id="indicador", options=[{"label": v, "value": k} for k, v in INDICADORES.items()],
            value=ESTADO_INICIAL["indicador"], clearable=False), "2 1 300px"),
        controle("Etapa (visões 1, 3 e 5)", dcc.RadioItems(
            id="etapa", options=[{"label": v, "value": k} for k, v in ETAPAS.items()],
            value=ESTADO_INICIAL["etapa"], inline=True,
            labelStyle={"marginRight": "12px", "display": "inline-block", "whiteSpace": "nowrap"}), "1 1 300px"),
        controle("Período (também dá para arrastar na visão 1)", html.Div(dcc.RangeSlider(
            id="periodo", min=ANO_MIN, max=ANO_MAX, step=1, value=ESTADO_INICIAL["periodo"], allowCross=True,
            marks={a: str(a) if a % 2 == 1 or a == ANO_MAX else "" for a in range(ANO_MIN, ANO_MAX + 1)}),
            style={"paddingBottom": "16px"}), "3 1 460px"),
        controle("Modalidade (2019–2022)", dcc.RadioItems(
            id="modalidade", options=[{"label": k, "value": k} for k in MODALIDADES], value="Todas", inline=True,
            labelStyle={"marginRight": "12px", "display": "inline-block", "whiteSpace": "nowrap"}), "1 1 260px"),
        controle("Via de ingresso", dcc.RadioItems(
            id="ingresso", options=[{"label": v, "value": k} for k, v in VIAS.items()], value="fuvest", inline=True,
            labelStyle={"marginRight": "12px", "display": "inline-block", "whiteSpace": "nowrap"}), "1 1 340px"),
        controle("Mínimo de respondentes por carreira", html.Div(dcc.Slider(
            id="min_resp", min=0, max=300, step=10, value=ESTADO_INICIAL["min_resp"],
            marks={0: "0", 20: "20", 100: "100", 200: "200", 300: "300"}),
            style={"paddingBottom": "16px"}), "2 1 260px"),
        controle("Carreiras selecionadas", dcc.Dropdown(id="lista_carreiras", options=OPCOES_CARREIRAS, multi=True,
                                                        placeholder="Escolha carreiras ou selecione na visão 7"),
                 "3 1 460px"),
    ]),

    # faixa fixa no topo: o estado atual e o breadcrumb do drill-down (I2)
    html.Div(style={"position": "sticky", "top": 0, "background": "white", "zIndex": 10, "padding": "8px 0",
                    "borderBottom": "1px solid #ddd", "borderTop": "1px solid #ddd"}, children=[
        html.Div(style={"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "8px"}, children=[
            html.Div(id="breadcrumb", style={"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "6px",
                                             "marginRight": "10px"}),
            html.Button("Carreiras do ICMC", id="icmc", style=BOTAO),
            html.Button("Limpar seleção", id="limpar", style=BOTAO),
            html.Button("Recomeçar", id="reiniciar", style=BOTAO),
        ]),
        html.Div(id="resumo", style={"fontSize": "13px", "color": "#333", "marginTop": "6px", "lineHeight": "1.4"}),
    ]),

    html.H2("Panorama da USP, 2013–2026", style={"marginTop": "24px", "borderBottom": "2px solid #333"}),
    html.P("USP inteira e as três áreas, do QASE (até 2022) e do Anuário (2022–2026). Estas visões cobrem o "
           "período todo, antes e depois das cotas."),
    secao("1. Evolução ao longo dos anos (Q1)",
          "Linha cheia: QASE. Linha pontilhada e marcador vazado: Anuário. Em 2022 aparecem as duas fontes.",
          "serie", "arrastar sobre os anos define o período de todas as visões (I4); clicar numa linha de área "
                   "detalha a área (I2); carreiras selecionadas aparecem em vermelho (I1)."),
    secao("2. Funil do vestibular (Q2)",
          "Quanto mais a linha desce do inscrito ao matriculado, mais o vestibular filtrou aquele grupo.",
          "funil", "os dois anos são o início e o fim do período; clicar numa área detalha a área (I2)."),
    secao("4a. Quais grupos encolhem do inscrito ao matriculado, ano a ano? (Q4)",
          "Cada célula é a razão de representação de um grupo: % entre os matriculados ÷ % entre os inscritos. "
          "Laranja (abaixo de 1): o grupo perdeu espaço; azul (acima de 1): ganhou. A medida mostra a "
          "disparidade no resultado, não a causa.",
          "heatmap_ind", "clicar numa linha troca o indicador de todas as visões; segue o período (I3, I4), a área "
                         "(I2) e a via de ingresso."),
    secao("6. As vias novas trazem outro perfil? Fuvest × ENEM-USP × Provão Paulista (Q6)",
          "Barra: matriculados. Traço preto: inscritos da mesma via. Cada via publica um conjunto diferente de "
          "perguntas, então só entram os indicadores de pelo menos duas vias.",
          "vias", "clicar numa barra escolhe a via, que passa a valer nas visões 1, 2 e 4a; com uma área "
                  "escolhida, os painéis mostram a área (I2)."),

    html.H2("Detalhe por carreira e modalidade, 2013–2022", style={"marginTop": "32px", "borderBottom": "2px solid #333"}),
    html.P(id="aviso_detalhe", style={"background": "#F0F0F0", "padding": "8px"}),
    secao("3. Comparação entre carreiras (Q3)",
          "Cada linha é uma carreira. Arraste sobre um ou mais eixos para filtrar e destacar carreiras.",
          "paralelas", "arrastar sobre os eixos seleciona carreiras em todas as visões (I1); com uma área escolhida, só as dela (I2)."),
    secao("4b. Em quais carreiras o grupo encolheu do inscrito ao matriculado? (Q4)",
          "A mesma razão da visão 4a, agora por carreira, para o indicador escolhido.",
          "heatmap", "clicar numa célula seleciona carreira + ano em todas as visões e abre a ficha (I1, I5); clique de novo na mesma célula para desfazer."),
    secao("5. Quanto o perfil de EP e PPI difere da ampla concorrência? (Q5)",
          "Diferença em pontos percentuais em relação aos alunos de AC (2019–2022). A barra é o fim do período; o "
          "losango vazado, o início.",
          "barras_modalidade", "mostra a USP, a área escolhida (I2) ou a carreira em foco (I5)."),
    secao("7. Carreiras: inscritos × matriculados (Q4)",
          "Cada ponto é uma carreira; o tamanho é o número de matriculados. Abaixo da diagonal o grupo encolheu.",
          "dispersao", "laço ou caixa selecionam carreiras em todas as visões (I1); clicar num ponto abre a ficha (I5)."),

    # I5: painel lateral com a ficha da carreira em foco
    html.Div(id="painel", style={"display": "none"}, children=[
        html.Button("Fechar ✕", id="fechar_painel", style={**BOTAO, "float": "right"}),
        html.Div(id="painel_conteudo"),
    ]),
])

ESTILO_PAINEL = {"position": "fixed", "top": 0, "right": 0, "width": "380px", "maxWidth": "92vw", "height": "100vh",
                 "overflowY": "auto", "background": "white", "boxShadow": "-4px 0 12px rgba(0,0,0,0.2)",
                 "padding": "12px 16px", "zIndex": 20, "boxSizing": "border-box"}

# --------------------------------------------------------------------------------------------------
# Escrita: todas as interações passam por aqui (ver estado.aplicar)
# --------------------------------------------------------------------------------------------------
GATILHOS = {
    "indicador": ("indicador", "value"), "etapa": ("etapa", "value"), "periodo": ("periodo", "value"),
    "modalidade": ("modalidade", "value"), "ingresso": ("ingresso", "value"), "min_resp": ("min_resp", "value"),
    "lista_carreiras": ("lista_carreiras", "value"), "icmc": ("icmc", "n_clicks"),
    "limpar": ("limpar", "n_clicks"), "reiniciar": ("reiniciar", "n_clicks"),
    "fechar_painel": ("fechar_painel", "n_clicks"),
    "brush_serie": ("serie", "selectedData"), "clique_serie": ("serie", "clickData"),
    "brush_paralelas": ("paralelas", "restyleData"),
    "clique_funil": ("funil", "clickData"), "clique_heatmap": ("heatmap", "clickData"),
    "clique_heatmap_ind": ("heatmap_ind", "clickData"),
    "clique_vias": ("vias", "clickData"), "laco_dispersao": ("dispersao", "selectedData"),
    "clique_dispersao": ("dispersao", "clickData"),
}


@app.callback(
    Output("estado", "data"),
    # os controles também são atualizados, para ficarem iguais ao estado (ex.: o slider acompanha o arraste
    # na visão 1, a lista acompanha o laço na visão 7)
    Output("periodo", "value"), Output("lista_carreiras", "value"), Output("ingresso", "value"),
    Output("indicador", "value"), Output("etapa", "value"), Output("modalidade", "value"), Output("min_resp", "value"),
    [Input(c, p) for c, p in GATILHOS.values()],
    Input({"tipo": "nivel", "area": ALL}, "n_clicks"),
    State("estado", "data"),
    prevent_initial_call=True,
)
def atualizar_estado(*args):
    estado = args[-1]
    gatilho = ctx.triggered_id
    if isinstance(gatilho, dict):                 # botão do breadcrumb (I2)
        if ctx.triggered[0]["value"]:
            area = NIVEL_PARA_AREA.get(gatilho.get("area"), gatilho.get("area"))
            estado = aplicar(estado, "nivel", area)
        else:
            raise PreventUpdate
    else:
        nome = next((n for n, (c, p) in GATILHOS.items() if c == gatilho
                     and ctx.triggered[0]["prop_id"].endswith(p)), None)
        if not nome:
            raise PreventUpdate
        novo = aplicar(estado, nome, ctx.triggered[0]["value"])
        if novo == estado:
            raise PreventUpdate
        estado = novo
    return (estado, estado["periodo"], estado["carreiras"], estado["ingresso"], estado["indicador"],
            estado["etapa"], estado["modalidade"], estado["min_resp"])


# --------------------------------------------------------------------------------------------------
# Leitura: cada visão só lê o estado
# --------------------------------------------------------------------------------------------------
@app.callback(Output("serie", "figure"), Input("estado", "data"))
def desenhar_serie(estado):
    return criar_grafico_serie(df, estado, INDICADORES[estado["indicador"]])


@app.callback(Output("funil", "figure"), Input("estado", "data"))
def desenhar_funil(estado):
    return criar_grafico_funil(df, estado, INDICADORES[estado["indicador"]])


@app.callback(Output("paralelas", "figure"), Input("estado", "data"))
def desenhar_paralelas(estado):
    # convocados só existe no Anuário (sem carreiras): nesse caso a visão usa matriculados
    etapa = estado["etapa"] if estado["etapa"] in ("inscritos", "matriculados") else "matriculados"
    _, ano = anos_carreira(estado["periodo"])
    destaque = set(estado["carreiras"]) | ({estado["foco"]} if estado["foco"] is not None else set())
    return criar_grafico_paralelas(df, ano, etapa, estado["min_resp"], destaque, estado["area"], estado["modalidade"],
                                   filtros=estado.get("paralelas_filtros"))


@app.callback(Output("heatmap", "figure"), Input("estado", "data"))
def desenhar_heatmap(estado):
    return criar_heatmap(rep, estado)


@app.callback(Output("heatmap_ind", "figure"), Input("estado", "data"))
def desenhar_heatmap_ind(estado):
    return criar_heatmap_indicadores(rep, estado)


@app.callback(Output("aviso_detalhe", "children"), Input("estado", "data"))
def desenhar_aviso(estado):
    ini, fim = anos_carreira(estado["periodo"])
    texto = (f"Os dados por carreira e por modalidade (QASE da Fuvest) só existem até 2022; de 2023 em diante o "
             f"Anuário traz só a USP e as áreas. Aqui o período usado é {ini}–{fim}.")
    if estado["ingresso"] != "fuvest":
        texto += " Estas visões mostram sempre a Fuvest, a única via com dado por carreira."
    return texto


@app.callback(Output("barras_modalidade", "figure"), Input("estado", "data"))
def desenhar_barras(estado):
    return criar_barras_modalidade(df, estado)


@app.callback(Output("vias", "figure"), Input("estado", "data"))
def desenhar_vias(estado):
    return criar_vias(df, estado)


@app.callback(Output("dispersao", "figure"), Input("estado", "data"))
def desenhar_dispersao(estado):
    return criar_dispersao(rep, estado)


@app.callback(Output("painel", "style"), Output("painel_conteudo", "children"), Input("estado", "data"))
def desenhar_painel(estado):
    if estado["foco"] is None:
        return {"display": "none"}, []
    return ESTILO_PAINEL, criar_painel(df, rep, estado)


@app.callback(Output("breadcrumb", "children"), Output("resumo", "children"), Input("estado", "data"))
def desenhar_breadcrumb(estado):
    """I2: USP › área. Cada nível é um botão; o nível atual fica em negrito."""
    itens = [html.B("Nível: ")]
    for i, nivel in enumerate(["USP"] + AREAS):
        atual = (estado["area"] or "USP") == nivel
        itens.append(html.Button(nivel, id={"tipo": "nivel", "area": NIVEL_IDS[nivel]}, style={
            **BOTAO, "fontWeight": "bold" if atual else "normal",
            "border": "2px solid black" if atual else "1px solid #999", "background": "#eee" if atual else "white"}))
        if i == 0:
            itens.append(html.Span("› ", style={"margin": "0 4px"}))
    return itens, resumo(estado)


if __name__ == "__main__":
    # debug desligado: a barra de ferramentas do Dash não aparece na apresentação ao vivo nem nos prints
    app.run(debug=False)
