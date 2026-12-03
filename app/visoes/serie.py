import plotly.graph_objects as go
import pandas as pd

from dados import AREA_CARREIRA, COR_FUNDO, COR_SELECAO, ANO_MAX, ANO_MIN, VIAS, espalhar, nome_curto


def _linhas_carreiras(df, etapa, modalidade, cods):
    d = df[(df['nivel'] == 'carreira') & (df['etapa'] == etapa) & (df['modalidade'] == modalidade)
           & df['cod_carreira'].isin(cods)]
    return d.sort_values('ano')


def criar_grafico_serie(df, estado, rotulo=None):
    """
    Cria a Visão 1: Série temporal (2013-2026) para a USP e as 3 áreas.

    2ª entrega: a visão lê o estado compartilhado.
      - I2 (drill-down): com uma área escolhida, mostra a área, a USP como referência e as carreiras da área.
      - I1: carreiras selecionadas aparecem como linhas vermelhas.
      - I4 (brushing temporal): arrastar sobre os anos define o período de todas as visões; fora do
        período o gráfico fica esmaecido.
      - I3: via de ingresso e modalidade filtram as linhas.
    """
    indicador, etapa = estado['indicador'], estado['etapa']
    area_escolhida, periodo = estado['area'], estado['periodo']
    # só um grupo de pessoas por linha: a via e a modalidade escolhidas
    df_q1 = df[(df['etapa'] == etapa) & (df['nivel'].isin(['usp', 'area']))
               & (df['ingresso'] == estado['ingresso']) & (df['modalidade'] == estado['modalidade'])].copy()
    df_q1['area_plot'] = df_q1.apply(lambda x: 'USP' if x['nivel'] == 'usp' else x['area'], axis=1)
    if area_escolhida:
        df_q1 = df_q1[df_q1['area_plot'].isin(['USP', area_escolhida])]
    # já sobra uma linha por ano, fonte e área; as % vêm das contagens, então não se tira média
    df_agg = df_q1[['ano', 'fonte', 'area_plot', 'respondentes', indicador]].dropna(subset=[indicador])
    rotulo = rotulo or indicador

    fig = go.Figure()
    if df_agg.empty:
        fig.add_annotation(text="Sem dados para este indicador nesta etapa, via e modalidade", showarrow=False,
                           x=0.5, y=0.5, xref="paper", yref="paper")
        return fig

    cores = {
        'USP': '#000000',
        'Biológicas': '#009E73',
        'Exatas': '#0072B2',
        'Humanas': '#E69F00'
    }
    # no drill-down a USP vira só referência, em cinza
    if area_escolhida:
        cores['USP'] = '#888888'
    # forma do marcador por área, para não depender só da cor
    simbolos = {'USP': 'circle', 'Biológicas': 'diamond', 'Exatas': 'triangle-up', 'Humanas': 'square'}
    hover = '%{x}: %{y:.1f}%<br>%{customdata[0]} respondentes<extra>%{fullData.name}</extra>'

    areas = df_agg['area_plot'].unique()
    rotulos = []

    # carreiras: no drill-down, todas as da área em cinza (contexto); as selecionadas em vermelho, por cima
    selecionadas = [c for c in estado['carreiras'] if not area_escolhida or AREA_CARREIRA.get(c) == area_escolhida]
    if estado['ingresso'] == 'fuvest':
        contexto = [c for c, a in AREA_CARREIRA.items() if a == area_escolhida] if area_escolhida else []
        d_car = _linhas_carreiras(df, etapa, estado['modalidade'], set(contexto) | set(selecionadas))
        d_car = d_car.dropna(subset=[indicador])
        d_car = d_car[d_car['respondentes'] >= estado['min_resp']]
        for cod, g in sorted(d_car.groupby('cod_carreira'), key=lambda x: int(x[0]) in selecionadas):
            cod = int(cod)
            marcada = cod in selecionadas
            fig.add_trace(go.Scatter(
                x=g['ano'], y=g[indicador], mode='lines+markers' if marcada else 'lines',
                name=nome_curto(cod), showlegend=False,
                line=dict(color=COR_SELECAO if marcada else COR_FUNDO, width=(4 if cod == estado['foco'] else 2.5)
                          if marcada else 1),
                opacity=1 if marcada else 0.6, marker=dict(size=6),
                customdata=[[r, cod] for r in g['respondentes']], hovertemplate=hover))
            # rótulo direto só com poucas carreiras; com muitas, os nomes ficam no hover e na lista do topo
            if marcada and len(selecionadas) <= 3:
                rotulos.append((nome_curto(cod, 22), g['ano'].iloc[-1], g[indicador].iloc[-1], COR_SELECAO))

    for area in areas:
        df_area = df_agg[df_agg['area_plot'] == area].sort_values('ano')
        cor = cores.get(area, '#333333')
        largura = 2 if (area_escolhida and area == 'USP') else 3

        df_qase = df_area[df_area['fonte'] == 'qase']
        if not df_qase.empty:
            fig.add_trace(go.Scatter(
                x=df_qase['ano'], y=df_qase[indicador],
                mode='lines+markers', name=f'{area} (QASE)',
                line=dict(color=cor, width=largura), marker=dict(size=8, symbol=simbolos.get(area)),
                customdata=[[r, area] for r in df_qase['respondentes']], hovertemplate=hover,
                showlegend=False
            ))

        df_anuario = df_area[df_area['fonte'] == 'anuario']
        if not df_anuario.empty:
            # ano sem dado (ex.: áreas em 2023) vira NaN para a linha não ligar por cima da lacuna
            anos = range(df_anuario['ano'].min(), df_anuario['ano'].max() + 1)
            df_anuario = df_anuario.set_index('ano').reindex(anos).rename_axis('ano').reset_index()
            fig.add_trace(go.Scatter(
                x=df_anuario['ano'], y=df_anuario[indicador],
                mode='lines+markers', name=f'{area} (Anuário)',
                line=dict(color=cor, width=largura, dash='dot'),
                marker=dict(size=8, symbol=simbolos.get(area, 'circle') + '-open', line=dict(width=2)),
                customdata=[[r, area] for r in df_anuario['respondentes'].fillna(0)], hovertemplate=hover,
                showlegend=False
            ))

        ultimo_ano = df_area['ano'].max()
        ultimo_valor = df_area[df_area['ano'] == ultimo_ano][indicador].values[-1]
        rotulos.append((area, ultimo_ano, ultimo_valor, cor))

    # rótulo direto no fim de cada linha, agrupado por ano final para não sobrepor rótulos no mesmo x
    valores_y = [y for t in fig.data for y in t.y if y is not None and y == y]
    folga = 0.085 * (max(valores_y) - min(valores_y) or 1)
    por_ano = {}
    for item in rotulos:
        por_ano.setdefault(item[1], []).append(item)
    for ultimo_ano, grupo in por_ano.items():
        ys = espalhar([r[2] for r in grupo], folga)
        for (area, ano_lbl, _, cor), y in zip(grupo, ys):
            fig.add_annotation(
                x=ano_lbl + 0.25, y=y,
                text=f"<b>{area}</b>", showarrow=False,
                bgcolor="rgba(255,255,255,0.82)", borderpad=1,
                font=dict(color=cor, size=12), xanchor='left', yanchor='middle'
            )

    # 2022 está nas duas fontes: os dois pontos aparecem, e a diferença entre eles é de método
    fig.add_vline(x=2022, line_width=1.5, line_dash="dash", line_color="gray")
    # os textos ficam em faixas verticais distintas acima da área de plotagem para nunca colidirem
    fig.add_annotation(
        x=2022.1, y=1, yref="paper", yshift=20, text="Troca de fonte: QASE → Anuário",
        showarrow=False, xanchor='left', yanchor='bottom',
        font=dict(size=11, color="gray")
    )

    if indicador in ['pct_escola_publica', 'pct_PPI']:
        cotas_info = {2018: '37%', 2019: '40%', 2020: '45%', 2021: '50%'}
        fig.add_vrect(
            x0=2017.5, x1=2021.5,
            fillcolor="#F0E442", opacity=0.15, layer="below", line_width=0
        )
        fig.add_annotation(
            x=2019.5, y=1, yref="paper", yshift=2, text="Implantação das cotas (2018–2021)",
            showarrow=False, xanchor='center', yanchor='bottom', font=dict(size=11, color="#555555")
        )
        for ano, pct in cotas_info.items():
            fig.add_annotation(
                x=ano, y=0.02, yref="paper",
                text=f"Meta:<br>{pct}", showarrow=False,
                bgcolor="rgba(255,255,255,0.78)", borderpad=1,
                font=dict(size=9, color="#555555"), yanchor='bottom'
            )

    # I4: o que fica fora do período escolhido é coberto por um véu branco
    if periodo[0] > ANO_MIN:
        fig.add_vrect(x0=ANO_MIN - 0.5, x1=periodo[0] - 0.5, fillcolor="white", opacity=0.7,
                      layer="above", line_width=0)
    if periodo[1] < ANO_MAX:
        fig.add_vrect(x0=periodo[1] + 0.5, x1=ANO_MAX + 0.5, fillcolor="white", opacity=0.7,
                      layer="above", line_width=0)

    nivel = area_escolhida or "USP e áreas"
    extra = "" if estado['ingresso'] == 'fuvest' else f" · via {VIAS[estado['ingresso']]}"
    if estado['modalidade'] != 'Todas':
        extra += f" · modalidade {estado['modalidade']}"
    fig.update_layout(
        title=f"Evolução Temporal: {rotulo} ({etapa.title()}) · {nivel}{extra}"
              "<br><sup>Arraste sobre os anos para escolher o período; clique numa área para detalhá-la.</sup>",
        xaxis_title="Ano", yaxis_title=rotulo if "%" in rotulo else f"{rotulo} (%)",
        margin=dict(l=65, r=185, t=120, b=60), plot_bgcolor='white', separators=",.",
        hovermode="closest", dragmode="select", selectdirection="h", height=500
    )

    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray', fixedrange=True, automargin=True)
    fig.update_xaxes(showgrid=False, range=[ANO_MIN - 0.5, ANO_MAX + 1.8], dtick=1, automargin=True)

    return fig
