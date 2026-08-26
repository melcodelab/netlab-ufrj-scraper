import argparse
import logging
from typing import Dict, List

import requests

from scraper.parser import parsear_hit_api

API_URL = "https://busca.globo.com/v1/search"
LIMITE_PADRAO = 50
TAMANHO_PAGINA = 50

logger = logging.getLogger(__name__)


def criar_payload(termo: str, inicio: int = 0, tamanho: int = TAMANHO_PAGINA) -> List[Dict]:
    """Cria a estrutura de payload JSON exigida pela API REST da Globo."""
    return [
        {
            "search_profile": "sp_g1_globo_com",
            "query": "g1.info_query_recency",
            "params": {
                "q": termo,
                "from": inicio,
                "size": tamanho,
            },
        }
    ]


def buscar_noticias_g1(termo_busca: str, limite: int = LIMITE_PADRAO) -> List[Dict[str, str]]:
    """Coleta notícias da API do G1 utilizando paginação por offset (from/size) com resiliência a falhas."""
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "origin": "https://g1.globo.com",
        "referer": "https://g1.globo.com/",
        "user-agent": (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"
        ),
        "x-tenant-id": "g1",
        "x-track-urls": "true",
    }

    resultados = []
    urls_coletadas = set()
    offset = 0
    lote = 0

    logger.info("Iniciando coleta via API para o termo '%s'. Limite máximo: %d.", termo_busca, limite)

    while len(resultados) < limite:
        tamanho_requisicao = min(TAMANHO_PAGINA, limite - len(resultados))
        payload = criar_payload(termo=termo_busca, inicio=offset, tamanho=tamanho_requisicao)

        logger.info(
            "Enviando requisição (lote %d) com offset=%d e size=%d...",
            lote,
            offset,
            tamanho_requisicao,
        )

        try:
            resposta = requests.post(
                API_URL,
                json=payload,
                headers=headers,
                timeout=30,
            )
            resposta.raise_for_status()
            resposta_json = resposta.json()
        except requests.RequestException as erro:
            logger.error("Falha na requisição HTTP no lote %d: %s", lote, erro)
            break
        except ValueError:
            logger.error("Resposta do servidor no lote %d não continha JSON válido.", lote)
            break

        try:
            hits = resposta_json[0]["result"]["hits"]["hits"]
        except (IndexError, KeyError, TypeError):
            logger.error("Estrutura JSON inesperada na resposta da API (lote %d).", lote)
            break

        if not hits:
            logger.info("Sem mais resultados retornados pela API no lote %d.", lote)
            break

        novos_no_lote = 0
        for hit in hits:
            if len(resultados) >= limite:
                break

            registro = parsear_hit_api(hit, lote=lote)
            url = registro.get("url", "")

            if not url:
                logger.warning("Resultado descartado por falta de URL no lote %d.", lote)
                continue

            if url in urls_coletadas:
                logger.debug("URL duplicada descartada no lote %d: %s", lote, url)
                continue

            urls_coletadas.add(url)
            resultados.append(registro)
            novos_no_lote += 1

        logger.info(
            "Lote %d concluído: %d novos registros coletados neste lote (total acumulado: %d).",
            lote,
            novos_no_lote,
            len(resultados),
        )

        # Atualiza offset para a próxima requisição
        offset += len(hits)
        lote += 1

        # Se o lote retornou menos itens que o tamanho solicitado, a API não tem mais itens
        if len(hits) < tamanho_requisicao:
            logger.info("Fim dos resultados na API.")
            break

    logger.info("Coleta via API finalizada. Total de %d registros coletados.", len(resultados))
    return resultados


def obter_argumentos():
    parser = argparse.ArgumentParser(description="Coleta notícias do G1 via API REST.")
    parser.add_argument("termo", help="Termo para pesquisa")
    parser.add_argument(
        "--limite", "-l", type=int, default=LIMITE_PADRAO, help="Limite de resultados"
    )
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    args = obter_argumentos()
    do_collect = buscar_noticias_g1(args.termo, limite=args.limite)
    from scraper.storage import criar_caminho_saida, salvar_csv
    caminho = criar_caminho_saida(args.termo, sufixo="api")
    salvar_csv(do_collect, caminho)