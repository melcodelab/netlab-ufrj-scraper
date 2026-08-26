# NetLab UFRJ — Scraper de Notícias do G1

![Python Version](docs/image.png)

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/playwright-v1.40%2B-green.svg)](https://playwright.dev/python/)
[![Tests](https://img.shields.io/badge/tests-pytest-success.svg)](https://docs.pytest.org/)

Solução de coleta de notícias do portal G1 por termo de busca, desenvolvida como parte do processo seletivo do **NetLab UFRJ**. O projeto implementa duas estratégias complementares de scraping (API REST interna + Playwright com scroll dinâmico), módulos de parsing, armazenamento e avaliação de qualidade dos dados coletados.

---

## Documentação

A documentação detalhada do projeto está organizada na pasta [`docs/`](docs/):

| Documento | Conteúdo |
|---|---|
| [1. Análise Exploratória](docs/1.%20%5B%20An%C3%A1lise%20Explorat%C3%B3ria%20%5D%20Entendendo%20o%20c%C3%B3digo.md) | Diagnóstico do código legado — por que parou de funcionar |
| [2. Planejamento](docs/2.%20%5B%20Planejamento%20%5D%20O%20que%20ser%C3%A1%20desenvolvido%3F.md) | Decisões técnicas e arquitetura da solução |
| [3. Documentação Técnica](docs/3.%20%5B%20Documenta%C3%A7%C3%A3o%20%5D%20Ententendo%20e%20analisando%20o%20que%20foi%20implementado.md) | Como cada módulo funciona, esquema do CSV, comparação entre estratégias |
| [4. Discovery — LLM](docs/4.%20%5B%20Discovery%20%5D%20LLM%20na%20cria%C3%A7%C3%A3o%20e%20manuten%C3%A7%C3%A3o%20da%20automa%C3%A7%C3%A3o.md) | Proposta de uso de LLMs para criação, monitoramento e manutenção da automação |

---

## Instalação

**Pré-requisitos:** Python 3.10+

```bash
# 1. Clone o repositório
git clone https://github.com/usuario/netlab-ufrj-scraper.git
cd netlab-ufrj-scraper

# 2. Crie e ative um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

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

## Testes

```bash
pytest -v
```

Os testes rodam completamente offline usando fixtures mockadas em `tests/fixtures/`.

---

## Avaliação de Qualidade

```bash
# Apenas métricas intrínsecas (completude, unicidade, timestamps etc.)
python -m scraper.quality.evaluator -c data/g1_lgpd_api.csv

# Com amostra de referência (habilita métricas de cobertura e precisão)
python -m scraper.quality.evaluator -c data/g1_lgpd_api.csv -r data/amostra_referencia.csv
```
