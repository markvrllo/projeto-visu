"""Gera as figuras de todas as visões para o relatório, com simulação de daltonismo.

    python scripts/gerar_figuras.py            (precisa de: pip install kaleido)

Salva em docs/figuras/ um PNG por visão e, para cada um, as versões simuladas de deuteranopia,
protanopia e tritanopia (matrizes de Machado, Oliveira e Fernandes, 2009, severidade máxima).
Cada figura é desenhada pelo mesmo código do app, a partir de um estado (app/estado.py).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "app"))

from dados import INDICADORES, df, rep  # noqa: E402
from estado import ESTADO_INICIAL, aplicar  # noqa: E402
from visoes.barras_modalidade import criar_barras_modalidade  # noqa: E402
from visoes.dispersao import criar_dispersao  # noqa: E402
from visoes.funil import criar_grafico_funil  # noqa: E402
from visoes.heatmap import criar_heatmap, criar_heatmap_indicadores  # noqa: E402
from visoes.paralelas import criar_grafico_paralelas  # noqa: E402
from visoes.serie import criar_grafico_serie  # noqa: E402
from visoes.vias import criar_vias  # noqa: E402

SAIDA = RAIZ / "docs" / "figuras"

# Machado et al. (2009), severidade 1.0, aplicadas em RGB linear
MATRIZES = {
    "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                     [-0.011820, 0.042940, 0.968881]],
    "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
                   [-0.003882, -0.048116, 1.051998]],
    "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602],
                   [0.004733, 0.691367, 0.303900]],
}


def simular(caminho):
    rgb = np.asarray(Image.open(caminho).convert("RGB"), dtype=float) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    for nome, m in MATRIZES.items():
        sim = np.clip(linear @ np.array(m).T, 0, 1)
        srgb = np.where(sim <= 0.0031308, sim * 12.92, 1.055 * sim ** (1 / 2.4) - 0.055)
        Image.fromarray((srgb * 255).round().astype("uint8")).save(caminho.with_name(f"{caminho.stem}__{nome}.png"))


def estado(**mudanca):
    return {**ESTADO_INICIAL, "carreiras": [], **mudanca}


def serie(dados, est):
    return criar_grafico_serie(dados, est, INDICADORES[est["indicador"]])


def funil(dados, est):
    return criar_grafico_funil(dados, est, INDICADORES[est["indicador"]])


def paralelas(dados, est):
    """Visão 3 como o app a desenha: ano final do período, etapa, mínimo de respondentes e destaque."""
    destaque = set(est["carreiras"]) | ({est["foco"]} if est["foco"] is not None else set())
    return criar_grafico_paralelas(dados, min(est["periodo"][1], 2022), est["etapa"], est["min_resp"], destaque,
                                   est["area"], est["modalidade"])


FIGURAS = {
    # Q1: escola pública dos matriculados, USP e áreas, 2013–2026
    "visao1_serie": (serie, df, estado(), 920),
    # Q2: funil antes das cotas (2017, QASE) e no último ano (2026, Anuário)
    "visao2_funil": (funil, df, estado(periodo=[2017, 2026]), 920),
    # Q3: carreiras em 2022, cor por área, e o mesmo gráfico com as carreiras do ICMC destacadas
    "visao3_paralelas": (paralelas, df, estado(periodo=[2013, 2022]), 920),
    "visao3_paralelas_icmc": (paralelas, df, aplicar(estado(periodo=[2013, 2022]), "icmc", None), 920),
    # Q4: todos os grupos, ano a ano, 2013–2026 (USP inteira)
    "visao4a_heatmap_indicadores": (criar_heatmap_indicadores, rep, estado(), 1100),
    # Q4: todas as carreiras (com ▼ abaixo de 0,8) e o detalhe de uma área, com os valores escritos
    "visao4_heatmap": (criar_heatmap, rep, estado(periodo=[2013, 2022]), 1000),
    "visao4_heatmap_exatas": (criar_heatmap, rep, estado(periodo=[2013, 2022], area="Exatas"), 1000),
    # Q5: USP inteira, matriculados, 2022 (barra) contra 2019 (losango)
    "visao5_modalidades": (criar_barras_modalidade, df, estado(periodo=[2019, 2022]), 900),
    # Q6: as três vias em 2026
    "visao6_vias": (criar_vias, df, estado(periodo=[2013, 2026]), 1000),
    # Q4: escola pública por carreira, antes (2017) e depois (2022) das cotas
    "visao7_dispersao": (criar_dispersao, rep, estado(periodo=[2017, 2022]), 1100),
}

if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    for nome, (criar, dados, est, largura) in FIGURAS.items():
        fig = criar(dados, est)
        caminho = SAIDA / f"{nome}.png"
        fig.write_image(caminho, width=largura, height=fig.layout.height or 500, scale=2)
        simular(caminho)
        print("ok", caminho.relative_to(RAIZ))
