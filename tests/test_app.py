"""Testes do estado compartilhado (app/estado.py) e das visões da 2ª entrega, sem abrir o navegador."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from dados import ANO_MAX, ANO_MIN, df, rep  # noqa: E402
from estado import ESTADO_INICIAL, aplicar  # noqa: E402
from visoes.heatmap import criar_heatmap  # noqa: E402
from visoes.paralelas import _dados_paralelas, criar_grafico_paralelas, normalizar_intervalos  # noqa: E402


def clique(*customdata, **extras):
    ponto = {"customdata": list(customdata) if len(customdata) > 1 else customdata[0]}
    ponto.update(extras)
    return {"points": [ponto]}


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


def test_clique_no_heatmap_seleciona_carreira_e_ano_e_faz_toggle():
    e = aplicar(ESTADO_INICIAL, "clique_heatmap", clique(710, 2019))
    assert e["foco"] == 710
    assert e["carreiras"] == [710]
    assert e["ano_foco"] == 2019
    assert e["periodo"] == [2019, 2019]

    # clicar em outro ano da mesma carreira atualiza o ano sem desfocar
    e2 = aplicar(e, "clique_heatmap", {"points": [{"customdata": [710], "x": "2021"}]})
    assert e2["foco"] == 710
    assert e2["ano_foco"] == 2021
    assert e2["periodo"] == [2021, 2021]

    # o heatmap mantém todas as colunas visíveis e destaca a célula clicada
    fig = criar_heatmap(rep, e2)
    assert len(fig.data[0].x) > 1
    # o Dash descarta customdata em lista no clique do heatmap: cada célula guarda só o código da carreira
    assert all(not isinstance(v, (list, tuple)) for v in fig.data[0].customdata[0])
    # o clique como o navegador manda (código escalar e ano no x) também seleciona carreira e ano
    e_nav = aplicar(ESTADO_INICIAL, "clique_heatmap", {"points": [{"customdata": 710, "x": "2019"}]})
    assert (e_nav["foco"], e_nav["ano_foco"], e_nav["periodo"]) == (710, 2019, [2019, 2019])

    # clicar de novo na mesma célula desfaz seleção de carreira e restaura o período anterior
    e3 = aplicar(e2, "clique_heatmap", clique(710, 2021))
    assert e3["foco"] is None
    assert e3["carreiras"] == []
    assert e3["ano_foco"] is None
    assert e3["periodo"] == [ANO_MIN, ANO_MAX]


def test_normalizar_intervalos_paralelas():
    assert normalizar_intervalos(None) == []
    assert normalizar_intervalos([None]) == []
    assert normalizar_intervalos([20, 50]) == [[20.0, 50.0]]
    assert normalizar_intervalos([[50, 20]]) == [[20.0, 50.0]]
    assert normalizar_intervalos([[10, 20], [70, 90]]) == [[10.0, 20.0], [70.0, 90.0]]
    assert normalizar_intervalos([[[10, 20], [70, 90]]]) == [[10.0, 20.0], [70.0, 90.0]]


def test_brushing_paralelas_simples_multiplo_e_limpeza():
    d, eixos = _dados_paralelas(df, 2022, "matriculados", 20, None, "Todas")
    idx_ep = eixos.index("pct_escola_publica") + 1
    idx_mul = eixos.index("pct_mulheres") + 1

    # 1. faixa simples no eixo escola pública (em 2022 o máximo é ~57,7%)
    e1 = aplicar(ESTADO_INICIAL, "brush_paralelas", [{f"dimensions[{idx_ep}].constraintrange": [[45, 60]]}, [0]])
    esperado1 = sorted(int(c) for c in d.loc[d["pct_escola_publica"].between(45, 60), "cod_carreira"])
    assert e1["carreiras"] == esperado1 and len(esperado1) > 0

    # 2. segunda faixa simultânea (múltiplos intervalos aninhados no segundo eixo)
    e2 = aplicar(e1, "brush_paralelas", [{f"dimensions[{idx_mul}].constraintrange": [[[0, 35], [75, 100]]]}, [0]])
    mask2 = d["pct_escola_publica"].between(45, 60) & (
        d["pct_mulheres"].between(0, 35) | d["pct_mulheres"].between(75, 100)
    )
    esperado2 = sorted(int(c) for c in d.loc[mask2, "cod_carreira"])
    assert e2["carreiras"] == esperado2 and len(esperado2) > 0

    # figura redesenhada preserva constraintrange nos eixos filtrados
    fig = criar_grafico_paralelas(df, 2022, "matriculados", 20, e2["carreiras"], None, "Todas",
                                  filtros=e2["paralelas_filtros"])
    assert list(fig.data[0].dimensions[idx_ep].constraintrange) == [45.0, 60.0]
    assert [list(r) for r in fig.data[0].dimensions[idx_mul].constraintrange] == [[0.0, 35.0], [75.0, 100.0]]

    # 3. remover um eixo mantém o outro; remover todos limpa a seleção
    e3 = aplicar(e2, "brush_paralelas", [{f"dimensions[{idx_ep}].constraintrange": [None]}, [0]])
    assert list(e3["paralelas_filtros"].keys()) == ["pct_mulheres"]
    e4 = aplicar(e3, "brush_paralelas", [{f"dimensions[{idx_mul}].constraintrange": None}, [0]])
    assert e4["paralelas_filtros"] == {}
    assert e4["carreiras"] == []


def test_clique_no_heatmap_de_indicadores_troca_o_indicador():
    assert aplicar(ESTADO_INICIAL, "clique_heatmap_ind", clique("pct_PPI"))["indicador"] == "pct_PPI"
    assert aplicar(ESTADO_INICIAL, "clique_heatmap_ind", clique("lixo"))["indicador"] == "pct_escola_publica"


def test_clique_na_via():
    assert aplicar(ESTADO_INICIAL, "clique_vias", clique("enem-usp"))["ingresso"] == "enem-usp"


def test_estado_inicial_nao_muda():
    aplicar(ESTADO_INICIAL, "lista_carreiras", [710])
    aplicar(ESTADO_INICIAL, "clique_heatmap", clique(710, 2019))
    assert ESTADO_INICIAL["carreiras"] == []
    assert ESTADO_INICIAL["ano_foco"] is None
    assert ESTADO_INICIAL["paralelas_filtros"] == {}


@pytest.mark.parametrize("mudanca", [
    {}, {"area": "Exatas", "carreiras": [710, 875], "foco": 710, "periodo": [2017, 2022]},
    {"foco": 710, "carreiras": [710], "ano_foco": 2019, "periodo": [2019, 2019], "periodo_antes_heatmap": [2013, 2026]},
    {"paralelas_filtros": {"pct_escola_publica": [[40.0, 80.0]]}},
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
