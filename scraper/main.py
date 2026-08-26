import argparse
import logging
import sys
from scraper.api_collector import buscar_noticias_g1
from scraper.browser_collector import coletar_noticias_browser
from scraper.storage import criar_caminho_saida, salvar_csv, salvar_json

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


def executar_coleta(
    termo: str, limite: int = 50, estrategia: str = "api", formato: str = "csv"
):
    logger.info(
        "🔎 Iniciando coleta para o termo '%s' [Estratégia: %s, Limite: %d]...",
        termo,
        estrategia,
        limite,
    )

    if estrategia.lower() == "api":
        noticias = buscar_noticias_g1(termo_busca=termo, limite=limite)
        sufixo = "api"
    elif estrategia.lower() == "browser":
        noticias = coletar_noticias_browser(termo_busca=termo, max_scrolls=5, limite=limite)
        sufixo = "playwright"
    elif estrategia.lower() == "both":
        logger.info("Executando estratégia API...")
        noticias_api = buscar_noticias_g1(termo_busca=termo, limite=limite)
        caminho_api = criar_caminho_saida(termo, sufixo="api", formato="csv")
        salvar_csv(noticias_api, caminho_api)

        logger.info("Executando estratégia Playwright Browser...")
        noticias_browser = coletar_noticias_browser(termo_busca=termo, max_scrolls=5, limite=limite)
        caminho_browser = criar_caminho_saida(termo, sufixo="playwright", formato="csv")
        salvar_csv(noticias_browser, caminho_browser)

        print(f"✅ Coleta completa finalizada para ambas as estratégias do termo '{termo}'.")
        return
    else:
        logger.error("Estratégia inválida: %s. Use 'api', 'browser' ou 'both'.", estrategia)
        return

    if not noticias:
        logger.warning("Nenhum resultado obtido para o termo '%s'.", termo)
        return

    # Salvamento de arquivos
    if formato.lower() in ("csv", "both"):
        caminho_csv = criar_caminho_saida(termo, sufixo=sufixo, formato="csv")
        salvar_csv(noticias, caminho_csv)
        print(f"✅ Salvo {len(noticias)} notícias em CSV: {caminho_csv}")

    if formato.lower() in ("json", "both"):
        caminho_json = criar_caminho_saida(termo, sufixo=sufixo, formato="json")
        salvar_json(noticias, caminho_json)
        print(f"✅ Salvo {len(noticias)} notícias em JSON: {caminho_json}")


def main():
    parser = argparse.ArgumentParser(
        description="Scraper modular de notícias do portal G1 (NetLab UFRJ)"
    )
    parser.add_argument(
        "--query",
        "-q",
        nargs="+",
        required=True,
        help="Termo(s) para busca de notícias no G1",
    )
    parser.add_argument(
        "--limit",
        "-l",
        type=int,
        default=50,
        help="Quantidade máxima de resultados desejados por termo (padrão: 50)",
    )
    parser.add_argument(
        "--strategy",
        "-s",
        choices=["api", "browser", "both"],
        default="api",
        help="Estratégia de coleta: 'api' (REST), 'browser' (Playwright) ou 'both'",
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=["csv", "json", "both"],
        default="csv",
        help="Formato do arquivo de saída (padrão: csv)",
    )

    args = parser.parse_args()

    for termo in args.query:
        executar_coleta(
            termo=termo,
            limite=args.limit,
            estrategia=args.strategy,
            formato=args.format,
        )


if __name__ == "__main__":
    main()
