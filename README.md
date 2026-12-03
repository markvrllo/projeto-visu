# Quem entra na USP: o perfil dos ingressantes antes e depois das cotas (2013–2026)

Projeto de SCC0252 Visualização Computacional (ICMC-USP, 2026/2).

Integrantes: Fabio Kauê Araujo da Silva (16311045), João Victor De Bortoli Prado (13672071), Marcos Vinicius Reballo (7576746) e Pyerry Klyzlow Xavier (15484839).

Usamos o Questionário de Avaliação Socioeconômica (QASE) da Fuvest de 2013 a 2022, por carreira, e o Anuário Estatístico da USP de 2022 a 2026, para o total da USP e as três áreas. O objetivo é ver como o perfil dos ingressantes (escola pública, PPI, renda, escolaridade dos pais) mudou ao longo dos anos, antes e depois das cotas, em que etapa do vestibular o perfil muda e quais carreiras mudaram mais.

## Para abrir o app (os dados já estão incluídos)

```bash
pip install -r requirements.txt
python app/app.py          # abre em http://127.0.0.1:8050
```

O app lê `data/processed/indicadores.csv` e `data/processed/representacao.csv` e mostra as visões ligadas em dois blocos. O panorama de 2013 a 2026 tem a série temporal (Q1), o funil do inscrito ao matriculado (Q2), o heatmap da razão de representação por indicador (Q4) e as vias de ingresso (Q6). O detalhe por carreira e modalidade, que para em 2022, tem as coordenadas paralelas das carreiras (Q3), o heatmap da razão por carreira (Q4), as barras EP e PPI contra a ampla concorrência (Q5) e a dispersão de carreiras (Q4). As visões compartilham o estado em `dcc.Store` (filtros globais, *brushing* temporal na série, *brushing* nas coordenadas paralelas e na dispersão, clique de carreira + ano no heatmap, seleção de via nas barras e *drill-down* por área; detalhes em [docs/interacoes.md](docs/interacoes.md)). Os 22 recortes do Anuário usados estão em `data/raw/anuario/`. Os PDFs do QASE (3.875 arquivos, depois de separados por carreira) não foram incluídos por causa do tamanho; as URLs estão em `data/fontes_qase.csv`, e os passos abaixo refazem tudo a partir deles.

## Como refazer os dados a partir dos PDFs

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. coletar os PDFs nas páginas de acervo da Fuvest (lista em data/fontes_coletadas.csv)
python scripts/coletar_fuvest.py --anos 2010-2022

# 2. (opcional) separar cada PDF em um arquivo por carreira/curso
python scripts/picotar_pdfs.py data/raw/*qase*.pdf

# 3. extrair as tabelas dos PDFs do QASE -> data/processed/qase_longo.csv
#    (um CSV por PDF em data/processed/cache_qase/: mostra o progresso e retoma se for interrompido)
python -m src.qase_parser data/raw/por_carreira

# 4. extrair as tabelas dos recortes do Anuário -> data/processed/anuario_longo.csv
python -m src.anuario_parser data/raw/anuario

# 5. validar a extração -> docs/relatorio_validacao.md e data/processed/validacao_*.csv
python -m src.validacao --pdfs data/raw/por_carreira

# 6. tabela carreira -> área, indicadores do contrato e tabela ponte de 2022
python scripts/gerar_carreira_area.py
python -m src.harmonizacao              # -> data/processed/indicadores.csv
python -m src.ponte                     # -> data/processed/ponte_2022.csv
python -m src.representacao             # -> data/processed/representacao.csv e validacao_modalidades.csv

# 7. abrir o app em http://127.0.0.1:8050
python app/app.py
```

Para testar o app antes de ter os dados reais, rode `python scripts/gerar_dados_demo.py`. Ele gera números **fictícios**, e o app mostra um aviso enquanto estiver usando esses dados.

Testes: `python -m pytest`.

### Coleta (`scripts/coletar_fuvest.py`)

Abre a página de acervo de cada ano (`fuvest.br/acervo-vestibular-AAAA`) com requests + BeautifulSoup, classifica os links de PDF pelo nome do arquivo e pelo texto do link, e baixa os selecionados para `data/raw/`. O script respeita o `robots.txt` e espera 1 s entre pedidos.

```bash
python scripts/coletar_fuvest.py --anos 2013-2022 --etapas inscritos matriculados --nivel carreira   # prioridade da 1ª entrega
python scripts/coletar_fuvest.py --tipos nota_de_corte notas_minimas candidato_vaga --anos 2010-2026
python scripts/coletar_fuvest.py --so-listar     # só mostra o que encontrou
```

Se o site mudar e a coleta falhar, `scripts/baixar_pdfs.py` baixa a partir da lista fixa em `data/fontes_qase.csv`.

### Separação por curso (`scripts/picotar_pdfs.py`)

Os PDFs de "por curso" têm mais de 1000 páginas. O script lê o cabeçalho de cada página com pypdf e grava um PDF por carreira/curso em `data/raw/por_curso/`. As páginas de índice são descartadas. Os filtros servem para ficar só com o que interessa ou para mandar um trecho pequeno para alguém:

```bash
python scripts/picotar_pdfs.py data/raw/FUVEST_2021_qase_chamados_matricula_1_curso.pdf --unidade ICMC
python scripts/picotar_pdfs.py data/raw/*carreira*.pdf --carreira 710 875     # PDFs por carreira não têm a unidade no nome
```

### Anuário Estatístico da USP, 2023 em diante (`scripts/recortar_anuario.py`)

A Fuvest não publica o QASE em PDF desde 2023. O Anuário Estatístico da USP traz o mesmo questionário resumido (colunas Insc./Conv./Matr.), mas só para o total da USP e por área (Biológicas, Exatas, Humanas), sem carreira, curso ou modalidade. O script acha as tabelas de perfil pelo título (o número da tabela muda entre anuários) e grava um PDF por tabela em `data/raw/anuario/`: Fuvest em todos os anos, ENEM-USP a partir de 2025 e Provão Paulista em 2026.

```bash
python scripts/recortar_anuario.py AnuarioUSP_2023.pdf AnuarioUSP_2024.pdf AnuarioUSP_2025.pdf AnuarioUSP_2026.pdf
python scripts/recortar_anuario.py AnuarioUSP_2026.pdf --com-candidato-vaga     # inclui candidato/vaga por curso
```

## Estrutura

| Caminho | O que é |
|---|---|
| `data/fontes_qase.csv`, `data/fontes_notas.csv` | URLs de todos os PDFs da Fuvest usados |
| `docs/divisao_tarefas.md` | Divisão do trabalho entre os 4 perfis, questões e cronograma |
| `docs/lista_pdfs.md` | A mesma lista, legível, com a prioridade de download |
| `scripts/coletar_fuvest.py` | Coleta dos PDFs nas páginas de acervo (BeautifulSoup) |
| `scripts/picotar_pdfs.py` | Separa cada PDF do QASE em um arquivo por carreira/curso (pypdf) |
| `scripts/recortar_anuario.py` | Recorta do Anuário Estatístico da USP as tabelas de perfil dos candidatos (2023+) |
| `scripts/baixar_pdfs.py` | Plano B: download a partir da lista fixa |
| `src/qase_parser.py` | Extração das tabelas do QASE (pdfplumber + regex) |
| `src/harmonizacao.py` | Identificação das perguntas, reagrupamento das categorias e cálculo dos indicadores |
| `src/anuario_parser.py`, `src/validacao.py`, `src/ponte.py` | Extração do Anuário, validação da extração e tabela ponte de 2022 |
| `src/representacao.py` | Diferença e razão de representação (inscritos → matriculados) e validação das modalidades AC/EP/PPI ([docs/representacao.md](docs/representacao.md)) |
| `data/carreira_area.csv` | Área (Biológicas, Exatas, Humanas) de cada carreira em cada ano |
| `data/processed/indicadores.csv` | Tabela final usada pelo app (4.870 linhas); descrita em `docs/panorama_indicadores.md` |
| `app/app.py`, `app/dados.py` | App Dash: layout, filtros, leitura dos dados e os callbacks que ligam as visões |
| `app/estado.py` | Estado compartilhado (`dcc.Store`): toda interação passa por `aplicar` ([docs/interacoes.md](docs/interacoes.md)) |
| `app/visoes/serie.py`, `funil.py`, `paralelas.py` | As três visões da 1ª entrega (Q1, Q2 e Q3), agora ligadas ao estado |
| `app/visoes/heatmap.py`, `barras_modalidade.py`, `vias.py`, `dispersao.py` | As visões novas (Q4, Q5, Q6 e Q4) |
| `app/visoes/painel_carreira.py` | Ficha da carreira em foco (detalhes sob demanda, I5) |
| `scripts/gerar_figuras.py` | Prints das visões novas e simulações de daltonismo (`pip install kaleido`) |
| `docs/figuras/` | Prints das visões e simulações de daltonismo usados no relatório |

## Calibração do parser

O parser foi calibrado com páginas reais de `FUVEST_2021_qase_chamados_matricula_1_curso.pdf` (ver o trecho em `tests/test_pipeline.py`). Os indicadores conferem com a contagem feita à mão. Outros anos podem ter pequenas diferenças de layout. Se um PDF der "0 linhas" ou números estranhos, veja o texto extraído com:

```bash
python -m src.qase_parser --dump data/raw/ARQUIVO.pdf --paginas 3-6
```

e ajuste as regex do topo de `src/qase_parser.py`.

## Extração determinística e validação

Nenhum número é lido ou digitado à mão: tudo sai dos PDFs por código (pdfplumber + regras fixas), e cada linha
extraída guarda o `arquivo` e a `pagina` de origem. `src/validacao.py` confere cada pergunta (a soma das opções
bate com "N respostas"; a % impressa bate com a contagem; as 3 áreas do Anuário somam o total da USP). O que falha
é reprovado e o indicador fica vazio. O resumo está em `docs/relatorio_validacao.md`.

A tabela ponte de 2022 (`data/processed/ponte_2022.csv`) compara a soma das carreiras do QASE com o Anuário no
mesmo ano: nos inscritos as duas fontes coincidem (100.998 × 100.999 respondentes e indicadores iguais em todas as
áreas), o que confere os dois parsers e a regra carreira → área. Nos matriculados o Anuário tem ~5% mais pessoas
e os indicadores diferem até ~3 pp (provavelmente datas de corte diferentes).

Problemas encontrados nas próprias fontes (e tratados como dado ausente):
- Anuário 2023, tabela por área: repete as quantidades da tabela de 2022 (as áreas não somam o total de 2023).
- Anuário 2026: a tabela de renda não traz a faixa "acima de 50 SM"; renda de 2026 fica vazia.
- Anuário 2022/2023 por área: "Cinco pessoas" com 0 inscritos (pergunta fora dos indicadores).
- QASE 2022, matriculados: a seção do grupo PPI vem com o cabeçalho "Todas as Modalidades"; a modalidade é
  tirada das respostas da própria seção (100% PPI), e a troca fica registrada (check Q8).

## Pontos de atenção no pré-processamento

- **Carreira × curso:** até ~2018 os dados vêm por carreira (ex.: "710 Computação" junta vários cursos). "Chamados 1ª matrícula por curso" existe em todos os anos e é o recorte por curso mais consistente.
- **Renda:** as faixas são em salários mínimos e o SM muda a cada ano. Confira se algum ano usa reais.
- **Cobertura:** o QASE descreve só quem entrou pela Fuvest. As vagas do Sisu, do Enem-USP e do Provão Paulista ficam de fora, e isso deve ser discutido como limitação.
- **2023 em diante:** a Fuvest não publicou o QASE em PDF.
- **Modalidade (AC/EP/PPI):** de 2019 a 2022 os PDFs por carreira vêm separados por modalidade; a modalidade "Todas" é a soma das três (contagens, não porcentagens).
- **Pai e mãe:** a partir de 2022 (QASE e Anuário) a pergunta é sobre o "primeiro/segundo responsável (mãe, pai ou outra pessoa)"; `pct_pai_superior` e `pct_mae_superior` ficam vazios.
- **Treineiros:** as carreiras 399, 699 e 999 (treinamento) ficam fora de todos os níveis, como no Anuário.
- **Denominador:** respostas como "Não sei", "Não possuo pai" e "No exterior" ficam fora do cálculo do percentual.
