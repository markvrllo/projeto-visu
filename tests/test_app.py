"""Testes do estado compartilhado (app/estado.py) e das visões da 2ª entrega, sem abrir o navegador."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from estado import ESTADO_INICIAL, aplicar  # noqa: E402


def clique(*customdata):
    return {"points": [{"customdata": list(customdata) if len(customdata) > 1 else customdata[0]}]}


def test_brushing_temporal_vira_periodo():
    e = aplicar(ESTADO_INICIAL, "brush_serie", {"range": {"x": [2016.6, 2021.2]}})
    assert e["periodo"] == [2017, 2021]


def test_drill_down_e_volta():
    e = aplicar(ESTADO_INICIAL, "clique_serie", clique(500, "Exatas"))
    assert e["area"] == "Exatas"
    assert aplicar(e, "clique_serie", clique(500, "Exatas"))["area"] is None   # clicar de novo volta
    assert aplicar(e, "nivel", "USP")["area"] is None                          # breadcrumb


def test_laco_seleciona_e_selecao_vazia_nao_apaga():
    laco = {"points": [{"customdata": [710, "Computação", 50, 1.1]}, {"customdata": [875, "SI", 30, 0.9]}]}
    e = aplicar(ESTADO_INICIAL, "laco_dispersao", laco)
    assert e["carreiras"] == [710, 875]
    # o plotly manda uma seleção vazia ao redesenhar o gráfico
    assert aplicar(e, "laco_dispersao", {"points": []})["carreiras"] == [710, 875]
    assert aplicar(e, "limpar", 1)["carreiras"] == []


def test_clique_no_heatmap_foca_e_desfoca():
    e = aplicar(ESTADO_INICIAL, "clique_heatmap", clique(710))
    assert e["foco"] == 710 and e["carreiras"] == [710]
    e = aplicar(e, "clique_heatmap", clique(710))
    assert e["foco"] is None and e["carreiras"] == []


def test_clique_no_heatmap_de_indicadores_troca_o_indicador():
    assert aplicar(ESTADO_INICIAL, "clique_heatmap_ind", clique("pct_PPI"))["indicador"] == "pct_PPI"
    assert aplicar(ESTADO_INICIAL, "clique_heatmap_ind", clique("lixo"))["indicador"] == "pct_escola_publica"


def test_clique_na_via():
    assert aplicar(ESTADO_INICIAL, "clique_vias", clique("enem-usp"))["ingresso"] == "enem-usp"


def test_estado_inicial_nao_muda():
    aplicar(ESTADO_INICIAL, "lista_carreiras", [710])
    assert ESTADO_INICIAL["carreiras"] == []


@pytest.mark.parametrize("mudanca", [
    {}, {"area": "Exatas", "carreiras": [710, 875], "foco": 710, "periodo": [2017, 2022]},
    {"modalidade": "EP", "periodo": [2019, 2022]}, {"ingresso": "enem-usp", "periodo": [2025, 2026]},
    {"indicador": "pct_PPI", "etapa": "inscritos", "area": "Humanas"},
])
def test_todas_as_visoes_desenham(mudanca):
    pytest.importorskip("dash")
    import app as a
    e = {**ESTADO_INICIAL, **mudanca}
    for f in (a.desenhar_serie, a.desenhar_funil, a.desenhar_paralelas, a.desenhar_heatmap, a.desenhar_heatmap_ind, a.desenhar_aviso, a.desenhar_barras,
              a.desenhar_vias, a.desenhar_dispersao, a.desenhar_painel, a.desenhar_breadcrumb):
        f(e)
