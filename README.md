# NetLab UFRJ — Scraper de Notícias do G1

![Scrapy](https://img.shields.io/badge/scrapy-%2360a839.svg?style=for-the-badge&logo=scrapy&logoColor=d1d2d3)
![Python](https://img.shields.io/badge/python-%233670A0.svg?style=for-the-badge&logo=python&logoColor=ffdd54)
![Pytest](https://img.shields.io/badge/pytest-%23ffffff.svg?style=for-the-badge&logo=pytest&logoColor=2f9fe3)
![GitHub Actions](https://img.shields.io/badge/github%20actions-%232671E5.svg?style=for-the-badge&logo=githubactions&logoColor=white)
[![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup-4.x-orange.svg)](https://www.crummy.com/software/BeautifulSoup/)
[![Playwright](https://img.shields.io/badge/playwright-v1.40%2B-green.svg)](https://playwright.dev/python/)

![Logo do Projeto](docs/image.png)



Solução de coleta de notícias do portal G1 por termo de busca, desenvolvida como parte do processo seletivo do **NetLab UFRJ**. O projeto implementa duas estratégias complementares de scraping (API REST interna + Playwright com scroll dinâmico), módulos de parsing, armazenamento e avaliação de qualidade dos dados coletados.

---

## Documentação

A documentação está organizada em quatro documentos na pasta [`docs/`](docs/), escritos em ordem cronológica de desenvolvimento. **Leia na sequência** para entender as decisões tomadas em cada etapa.

| # | Documento | Quando ler |
|---|---|---|
| 1 | [Análise Exploratória](docs/1.%20%5B%20An%C3%A1lise%20Explorat%C3%B3ria%20%5D%20Entendendo%20o%20c%C3%B3digo.md) | Para entender por que o código original parou de funcionar e quais foram os problemas identificados |
| 2 | [Planejamento](docs/2.%20%5B%20Planejamento%20%5D%20O%20que%20ser%C3%A1%20desenvolvido%3F.md) | Para entender as decisões técnicas e de arquitetura tomadas antes de escrever o código |
| 3 | [Documentação Técnica](docs/3.%20%5B%20Documenta%C3%A7%C3%A3o%20%5D%20Ententendo%20e%20analisando%20o%20que%20foi%20implementado.md) | Para entender como cada módulo funciona, o esquema do CSV e a comparação entre as duas estratégias de coleta |
| 4 | [Discovery — LLM](docs/4.%20%5B%20Discovery%20%5D%20LLM%20na%20cria%C3%A7%C3%A3o%20e%20manuten%C3%A7%C3%A3o%20da%20automa%C3%A7%C3%A3o.md) | Para entender como LLMs podem ser usados para criar, monitorar e manter a automação — inclui exemplos práticos de integração com MCP, banco de execuções e CI/CD |

---

## Estrutura do projeto

```
netlab-ufrj-scraper/
├── .github/
│   └── workflows/
│       ├── ci.yml                    # Roda os testes em todo push e pull request
│       ├── scheduled-collection.yml  # Coleta diária agendada (LGPD, 9h UTC)
│       └── manual-collection.yml     # Coleta sob demanda acionada de forma manual
├── scraper/
│   ├── main.py               # Ponto de entrada — CLI e orquestração
│   ├── api_collector.py      # Estratégia via API REST interna do G1
│   ├── browser_collector.py  # Estratégia via Playwright + scroll dinâmico
│   ├── parser.py             # Parsing e limpeza dos dados coletados
│   ├── storage.py            # Persistência em CSV e JSON
│   └── quality/
│       └── evaluator.py      # Avaliação de qualidade dos dados
├── tests/
│   ├── fixtures/             # HTMLs e JSONs de exemplo para testes offline
│   ├── test_parser.py
│   ├── test_evaluator.py
│   └── test_browser_collector.py
├── data/                     # Saída dos arquivos coletados (não versionado)
├── docs/                     # Documentação do projeto
├── requirements.txt
└── README.md
```

---

## Instalação

**Pré-requisitos:** Python 3.10+

```bash
# 1. Clone o repositório
git clone https://github.com/melcodelab/netlab-ufrj-scraper.git
cd netlab-ufrj-scraper

# 2. Crie e ative um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Instale o Chromium (necessário apenas para a estratégia --browser)
playwright install chromium
```

---

## Execução

```bash
# Coleta via API (padrão) — 50 resultados para o termo "lgpd"
python -m scraper.main --query lgpd

# Coleta via Playwright (navegador headless + scroll dinâmico)
python -m scraper.main --query lgpd --strategy browser

# Múltiplos termos, ambas as estratégias, saída em CSV e JSON
python -m scraper.main --query lgpd anpd --strategy both --format both --limit 100
```

| Argumento | Abreviação | Padrão | Opções |
|---|---|---|---|
| `--query` | `-q` | obrigatório | Um ou mais termos de busca |
| `--limit` | `-l` | `50` | Número inteiro |
| `--strategy` | `-s` | `api` | `api`, `browser`, `both` |
| `--format` | `-f` | `csv` | `csv`, `json`, `both` |

Os arquivos gerados são salvos em `data/` com o nome `g1_<termo>_<estratégia>.<formato>`.

---

## Testes Unitários

```bash
pytest -v
```

Os testes rodam completamente offline usando fixtures mockadas em `tests/fixtures/`.

---

## Avaliação de Qualidade

O módulo `scraper/quality/evaluator.py` calcula métricas sobre os dados coletados (completude de campos, unicidade, consistência de timestamps etc.):

```bash
# Apenas métricas intrínsecas
python -m scraper.quality.evaluator -c data/g1_lgpd_api.csv

# Com amostra de referência e salvando relatório em Markdown (-o)
python -m scraper.quality.evaluator -c data/g1_lgpd_api.csv -r data/amostra_referencia.csv -o data/relatorio_qualidade.md
```

O relatório Markdown gerado é salvo em `data/relatorio_qualidade.md` e também exibido automaticamente no **Step Summary** dos workflows do GitHub Actions.

---

## Automação (GitHub Actions)

O projeto tem três workflows em `.github/workflows/`. Eles podem ser visualizados e acionados na aba **Actions** do repositório no GitHub.

### Demonstração

O GIF abaixo mostra como iniciar uma coleta manual pelo GitHub Actions:

![Execução manual pelo GitHub Actions](docs/video%20scrapy.gif)

### `ci.yml` — Integração contínua

Roda os testes automaticamente em todo `push` e `pull request`. Garante que nenhuma alteração quebra a suíte de testes antes de ser integrada.

| Gatilho | O que roda |
|---|---|
| `push` em qualquer branch | `pytest -v` |
| Abertura ou atualização de `pull request` | `pytest -v` |

### `scheduled-collection.yml` — Coleta diária agendada

Coleta notícias sobre LGPD no G1 automaticamente todos os dias às **9h UTC** (6h no horário de Brasília). Os dados coletados são publicados como **artifact** do GitHub Actions e ficam disponíveis por 30 dias.

| Parâmetro fixo | Valor |
|---|---|
| Termo de busca | `lgpd` |
| Estratégia | `api` |
| Formato | `csv` e `json` |
| Limite | `50` resultados |

O workflow também pode ser disparado manualmente pela aba Actions (botão **Run workflow**).

### `manual-collection.yml` — Coleta sob demanda

Permite disparar uma coleta com parâmetros customizáveis diretamente pelo GitHub, sem precisar rodar o projeto localmente. Útil para coletar termos pontuais ou testar diferentes configurações.

Para acionar: **Actions → Coleta manual de notícias → Run workflow** e preencher os campos:

| Campo | Opções | Padrão |
|---|---|---|
| Termo(s) de busca | texto livre (separar por espaço) | — |
| Estratégia | `api`, `browser`, `both` | `api` |
| Formato | `csv`, `json`, `both` | `csv` |
| Limite por termo | número inteiro | `50` |

Os arquivos gerados ficam disponíveis como artifact por 30 dias na própria execução do workflow.

### Como executar pelo GitHub Actions

1. Acesse o repositório no GitHub e abra a aba **Actions**.
2. No menu lateral, selecione **Coleta manual de notícias no G1**.
3. Clique em **Run workflow**.
4. Escolha a branch que contém o workflow e preencha o termo ou os termos de busca.
5. Selecione a estratégia, o formato dos arquivos e o limite de resultados.
6. Clique novamente em **Run workflow** para iniciar a execução.
7. Clique na execução que aparecer na lista para acompanhar os passos em tempo real.

O campo de busca aceita mais de um termo separado por espaço, por exemplo `lgpd anpd`. Para termos com espaços, como `proteção de dados`, execute uma busca por vez ou use a execução local, pois cada palavra é interpretada pela CLI como um termo separado.

### Como acessar os resultados

Na página da execução concluída:

- **Summary**: exibe o relatório de qualidade gerado pelo workflow, com métricas de completude, unicidade, consistência, rastreabilidade, cobertura e precisão.
- **Artifacts**: na parte inferior da página, clique em `noticias-<número-da-execução>` para baixar um arquivo ZIP com os CSVs, JSONs e o relatório Markdown.
- **Logs**: clique em cada etapa para consultar mensagens da coleta, quantidade de notícias encontradas e eventuais falhas.

![logs da coleta](docs/logs.png)

Os artifacts ficam disponíveis por **30 dias**. Depois de baixar e descompactar o ZIP, os dados estarão nos arquivos `g1_<termo>_<estratégia>.<formato>` e o relatório em `relatorio_qualidade.md`.

### Coleta automática de LGPD

O workflow **Coleta de dados sobre a LGPD no G1** roda diariamente às 9h UTC, sem necessidade de intervenção. Para consultar uma execução automática, acesse **Actions → Coleta de dados sobre a LGPD no G1**, abra a execução mais recente e use o **Summary** ou o artifact `noticias-lgpd-<número-da-execução>`.