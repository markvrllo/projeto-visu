"""Carrega o indicadores.csv uma vez e guarda o que as visões compartilham (rótulos, cores, carreiras do ICMC)."""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
REAL = RAIZ / "data" / "processed" / "indicadores.csv"
DEMO = RAIZ / "data" / "processed" / "indicadores_DEMO.csv"
USANDO_DEMO = not REAL.exists()
df = pd.read_csv(DEMO if USANDO_DEMO else REAL)

INDICADORES = {
    "pct_escola_publica": "% escola pública (ensino médio)",
    "pct_PPI": "% pretos, pardos e indígenas",
    "pct_renda_ate_3SM": "% renda familiar até 3 SM",
    "pct_renda_mais_10SM": "% renda familiar acima de 10 SM",
    "pct_pai_superior": "% pai com ensino superior",
    "pct_mae_superior": "% mãe com ensino superior",
    "pct_cursinho": "% fez cursinho",
    "pct_mulheres": "% mulheres",
    "pct_tecnico": "% ensino médio técnico",
}
CURTOS = {"pct_escola_publica": "Esc. pública", "pct_PPI": "PPI", "pct_renda_ate_3SM": "Renda ≤3 SM",
          "pct_renda_mais_10SM": "Renda >10 SM", "pct_pai_superior": "Pai superior",
          "pct_mae_superior": "Mãe superior", "pct_cursinho": "Cursinho", "pct_mulheres": "Mulheres",
          "pct_tecnico": "Técnico"}
ETAPAS = {"inscritos": "Inscritos", "convocados": "Convocados", "matriculados": "Matriculados"}

# Okabe-Ito (segura para daltonismo); as mesmas cores por área em todas as visões
CORES_AREA = {"USP": "#000000", "Biológicas": "#009E73", "Exatas": "#0072B2", "Humanas": "#E69F00"}
SIMBOLOS_AREA = {"USP": "circle", "Biológicas": "diamond", "Exatas": "triangle-up", "Humanas": "square"}

# a coluna `unidade` vem vazia (os PDFs por carreira não trazem a unidade), então o ICMC sai pelo código
CARREIRAS_ICMC = {710, 765, 791, 810, 815, 835, 875}

ANOS = sorted(df["ano"].unique())
ANOS_CARREIRA = sorted(df.loc[df["nivel"] == "carreira", "ano"].unique())


def fuvest_total(d):
    """Só a Fuvest e o total das modalidades: a base comum às 3 visões da 1ª entrega."""
    return d[(d["ingresso"] == "fuvest") & (d["modalidade"] == "Todas")]


def espalhar(valores, folga):
    """Posições y para rótulos próximos: afasta cada um do anterior em pelo menos `folga`, mantendo o centro."""
    if len(valores) <= 1:
        return list(valores)
    ordem = sorted(range(len(valores)), key=lambda i: valores[i])
    pos = list(valores)
    # relaxamento simétrico para não empurrar todo o bloco só para cima
    for _ in range(len(ordem) * 2):
        for anterior, atual in zip(ordem, ordem[1:]):
            dif = pos[atual] - pos[anterior]
            if dif < folga:
                ajuste = (folga - dif) / 2
                pos[anterior] -= ajuste
                pos[atual] += ajuste
    # garantia estrita de separação mínima
    for anterior, atual in zip(ordem, ordem[1:]):
        pos[atual] = max(pos[atual], pos[anterior] + folga)
    return pos


# ---------------------------------------------------------------------------------------------
# 2ª entrega: o que as visões novas e o estado compartilhado usam
# ---------------------------------------------------------------------------------------------
REP_CSV = RAIZ / "data" / "processed" / "representacao.csv"
rep = pd.read_csv(REP_CSV) if REP_CSV.exists() else pd.DataFrame(columns=["ano", "nivel", "indicador"])

AREAS = ["Biológicas", "Exatas", "Humanas"]
# Dash serializa IDs de dict com json.dumps(ensure_ascii=True), enquanto o navegador envia UTF-8 literal;
# usar chave ASCII no ID evita que "Biológicas" falhe no match de ctx.triggered_id.
NIVEL_IDS = {"USP": "USP", "Biológicas": "Biologicas", "Exatas": "Exatas", "Humanas": "Humanas"}
NIVEL_PARA_AREA = {v: k for k, v in NIVEL_IDS.items()}
VIAS = {"fuvest": "Fuvest", "enem-usp": "ENEM-USP", "provao-paulista": "Provão Paulista"}
MODALIDADES = {"Todas": "Todas", "AC": "Ampla concorrência (AC)", "EP": "Escola pública (EP)",
               "PPI": "Escola pública + PPI"}
# Okabe-Ito: o vermelhão marca o que o usuário selecionou, em todas as visões; o cinza é o "resto"
COR_SELECAO, COR_FUNDO = "#D55E00", "#BBBBBB"
CORES_VIA = {"fuvest": "#56B4E9", "enem-usp": "#CC79A7", "provao-paulista": "#555555"}

_carreiras = df[df["nivel"] == "carreira"].sort_values("ano")
# o nome de uma carreira muda um pouco entre os anos: fica o mais recente
NOMES_CARREIRA = {int(c): n for c, n in zip(_carreiras["cod_carreira"], _carreiras["carreira"])}
AREA_CARREIRA = {int(c): a for c, a in zip(_carreiras["cod_carreira"], _carreiras["area"])}
ANO_MIN, ANO_MAX = int(min(ANOS)), int(max(ANOS))
ANO_MIN_CARREIRA, ANO_MAX_CARREIRA = int(min(ANOS_CARREIRA)), int(max(ANOS_CARREIRA))


def limitar(ano, minimo, maximo):
    return max(minimo, min(int(ano), maximo))


def anos_carreira(periodo):
    """Início e fim do período, trazidos para os anos em que há dado por carreira (QASE, 2013–2022)."""
    return (limitar(periodo[0], ANO_MIN_CARREIRA, ANO_MAX_CARREIRA),
            limitar(periodo[1], ANO_MIN_CARREIRA, ANO_MAX_CARREIRA))


def nome_curto(cod, tamanho=34):
    nome = NOMES_CARREIRA.get(int(cod), str(cod))
    return nome if len(nome) <= tamanho else nome[:tamanho - 1] + "…"


def br(valor, casas=1):
    """Número no formato brasileiro (vírgula decimal, sinal de menos tipográfico)."""
    return f"{valor:.{casas}f}".replace(".", ",").replace("-", "−")


def figura_vazia(texto, altura=300):
    import plotly.graph_objects as go
    fig = go.Figure()
    fig.add_annotation(text=texto, showarrow=False, x=0.5, y=0.5, xref="paper", yref="paper",
                       font=dict(color="gray", size=14))
    fig.update_layout(height=altura, plot_bgcolor="white", xaxis_visible=False, yaxis_visible=False)
    return fig
