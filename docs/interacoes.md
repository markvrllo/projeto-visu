# Interações e visões ligadas (2ª entrega)

## Como as visões se ligam

Um único estado, guardado num `dcc.Store` (`app/estado.py`), com: período, área, carreiras selecionadas, carreira em foco, modalidade, via de ingresso, indicador, etapa e mínimo de respondentes.

- **Escrita.** Toda interação (controle ou gráfico) dispara a mesma função, `atualizar_estado` em `app/app.py`, que chama `estado.aplicar(estado, gatilho, valor)` e devolve o estado novo. Ela também devolve os valores dos controles, para eles acompanharem o que foi feito nos gráficos (o slider de anos segue o arraste na visão 1; a lista de carreiras segue o laço na visão 7).
- **Leitura.** Cada visão tem um callback com uma só entrada, o estado, e redesenha o gráfico a partir dele.

Assim nenhuma visão conversa com outra diretamente, não há callbacks em círculo e dá para testar as interações sem navegador (`tests/test_app.py`).

## As cinco interações novas

| # | Interação | Onde o usuário faz | O que muda | Questão |
|---|---|---|---|---|
| I1 | **Brushing + linking de carreiras** | Laço ou caixa na visão 7; clique numa célula da visão 4; lista "Carreiras selecionadas"; botão "Carreiras do ICMC" | As carreiras ficam em vermelho (#D55E00) nas visões 1, 2, 3 e 7 e com moldura na 4; o resto fica cinza | Q4 |
| I2 | **Drill-down por área** | Botões USP › área no topo; clique numa linha de área nas visões 1 ou 2 (clicar de novo volta) | Visão 1: a área, a USP em cinza como referência e as carreiras da área. Visões 2, 3, 4, 5, 6 e 7 passam a mostrar só a área | Q4, Q5, Q6 |
| I3 | Filtros globais (dynamic query) | Slider de período, modalidade (Todas/AC/EP/PPI), via de ingresso, indicador, etapa, mínimo de respondentes | Todas as visões | todas |
| I4 | **Brushing temporal** | Arrastar sobre os anos na visão 1 | Vira o período de todas as visões: véu branco fora do período na 1, anos comparados no funil (2) e na dispersão (7), colunas do heatmap (4), anos das barras (5), ano das paralelas (3). O slider acompanha | Q4, Q5 |
| I5 | **Detalhes sob demanda ligados** | Clique numa carreira (célula da visão 4, ponto da 7, linha de carreira na 1 ou 2) | Abre a ficha da carreira à direita (mini-funil ano a ano, todos os indicadores com diferença e razão, matriculados por modalidade) e, ao mesmo tempo, a destaca em todas as visões; a visão 5 passa a comparar as modalidades dentro dela | Q4, Q5 |

Clique na visão 6 escolhe a via de ingresso, que passa a valer nas visões 1 e 2 (as visões por carreira continuam na Fuvest, a única via com dado por carreira).

## Visões novas

| # | Arquivo | Dado | Codificação |
|---|---|---|---|
| V4 | `app/visoes/heatmap.py` | `representacao.csv`, carreiras, 2013–2022 | Cor divergente laranja–branco–azul em log2(razão), centro 1; valor escrito na célula (ou ▼ abaixo de 0,8 quando há muitas linhas); véu branco onde a diferença está dentro da margem de 95%; cinza onde há menos matriculados que o mínimo |
| V5 | `app/visoes/barras_modalidade.py` | `indicadores.csv`, modalidades 2019–2022 | Barras horizontais divergentes em p.p. contra a AC; EP lisa e PPI hachurada; losango vazado = ano inicial |
| V6 | `app/visoes/vias.py` | Anuário 2025–2026 | Small multiples com eixo comum 0–100%; barra = matriculados, traço = inscritos; via escolhida com contorno preto |
| V7 | `app/visoes/dispersao.py` | `representacao.csv`, carreiras | Posição (x inscritos, y matriculados), tamanho = matriculados, forma = área; diagonal e razão 0,8 como referência; dois painéis (início e fim do período) |

Nada depende só da cor: áreas têm forma de marcador, modalidades têm hachura, a seleção tem moldura e espessura, o limiar 0,8 tem ▼. As simulações de daltonismo estão em `docs/figuras/*__deuteranopia.png`, `__protanopia.png` e `__tritanopia.png` (`python scripts/gerar_figuras.py`).

## Questões

- **Q4.** Em quais carreiras e anos alunos de escola pública e PPI ficaram mais sub-representados entre os matriculados em relação aos inscritos? Isso mudou depois das cotas? (V4, V7; I1, I2, I4, I5)
- **Q5.** Quanto o perfil de quem entra por EP e PPI difere da ampla concorrência, além do critério da própria cota? (V5; I2, I4, I5)
- **Q6.** As vias novas (ENEM-USP, Provão Paulista) trazem um perfil diferente do da Fuvest? (V6; I2)
