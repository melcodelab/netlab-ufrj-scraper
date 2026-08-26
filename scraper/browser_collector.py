import logging
from typing import Dict, List

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

from scraper.parser import parsear_html_playwright

logger = logging.getLogger(__name__)


def coletar_noticias_browser(
    termo_busca: str, max_scrolls: int = 5, limite: int = 50
) -> List[Dict[str, str]]:
    """Coleta notícias do G1 utilizando o Playwright para renderizar JavaScript e simular scroll dinâmico."""
    if sync_playwright is None:
        logger.error(
            "Playwright não está instalado no ambiente. Instale com 'pip install playwright' e 'playwright install'."
        )
        return []

    url = f"https://g1.globo.com/busca/?q={termo_busca}"
    logger.info("Iniciando Playwright (Chromium) para acessar URL: %s", url)

    resultados = []
    urls_coletadas = set()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent=(
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"
                )
            )

            logger.info("Navegando para a página de busca do G1...")
            page.goto(url, timeout=30000, wait_until="domcontentloaded")
            page.wait_for_timeout(2000)

            scroll_atual = 0
            qtd_anterior = 0

            while scroll_atual < max_scrolls and len(resultados) < limite:
                logger.info(
                    "Executando rolagem %d de %d...", scroll_atual + 1, max_scrolls
                )

                page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                page.wait_for_timeout(2000)

                html_conteudo = page.content()
                lote_resultados = parsear_html_playwright(
                    html_conteudo, lote=scroll_atual
                )

                novos_no_scroll = 0
                for item in lote_resultados:
                    if len(resultados) >= limite:
                        break
                    u = item.get("url", "")
                    if u and u not in urls_coletadas:
                        urls_coletadas.add(u)
                        resultados.append(item)
                        novos_no_scroll += 1

                logger.info(
                    "Rolagem %d finalizada: %d novos itens extraídos (total: %d).",
                    scroll_atual + 1,
                    novos_no_scroll,
                    len(resultados),
                )

                if len(resultados) == qtd_anterior and scroll_atual > 0:
                    logger.info("Nenhum novo card carregado após rolagem. Encerrando busca Web.")
                    break

                qtd_anterior = len(resultados)
                scroll_atual += 1

            browser.close()

    except Exception as erro:
        logger.error("Erro durante a execução do Playwright: %s", erro)

    logger.info(
        "Coleta Web/Playwright finalizada. Total de %d registros coletados.",
        len(resultados),
    )
    return resultados
