import csv
import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Union

logger = logging.getLogger(__name__)

CAMPOS_PADRAO = [
    "titulo",
    "url",
    "resumo",
    "conteudo_completo",
    "data_publicacao",
    "pagina",
    "coletado_em",
]


def criar_caminho_saida(
    termo: str, sufixo: str = "api", formato: str = "csv", diretorio: str = "data"
) -> Path:
    """Gera um caminho padronizado para o arquivo de saída a partir do termo pesquisado."""
    termo_slug = re.sub(r"[^a-zA-Z0-9]+", "_", termo.lower()).strip("_")
    termo_slug = termo_slug or "busca"
    nome_arquivo = f"g1_{termo_slug}_{sufixo}.{formato.lower()}"
    return Path(diretorio) / nome_arquivo


def carregar_resultados_csv(caminho: Union[str, Path]) -> List[Dict[str, str]]:
    """Carrega registros de um arquivo CSV existente."""
    caminho_path = Path(caminho)
    if not caminho_path.exists():
        return []

    try:
        with caminho_path.open(newline="", encoding="utf-8-sig") as arquivo:
            leitor = csv.DictReader(arquivo)
            return list(leitor)
    except Exception as erro:
        logger.error("Erro ao carregar CSV de %s: %s", caminho_path, erro)
        return []


def extrair_urls_existentes(registros: List[Dict[str, str]]) -> Set[str]:
    """Retorna um conjunto de URLs não vazias presentes na lista de registros."""
    return {reg["url"] for reg in registros if reg.get("url")}


def deduplicar_resultados(
    novos: List[Dict[str, str]], existentes: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    """Filtra uma lista de novos registros removendo os que já existem no conjunto existente ou duplicados no lote."""
    urls_conhecidas = extrair_urls_existentes(existentes)
    unicos = []

    for item in novos:
        url = item.get("url", "").strip()
        if not url:
            logger.warning("Registro ignorado por não possuir URL: %s", item.get("titulo"))
            continue

        if url in urls_conhecidas:
            logger.debug("Registro duplicado ignorado (URL existente): %s", url)
            continue

        urls_conhecidas.add(url)
        unicos.append(item)

    return unicos


def salvar_csv(
    resultados: List[Dict[str, str]],
    caminho: Union[str, Path],
    campos: Optional[List[str]] = None,
) -> Path:
    """Salva os resultados em formato CSV com codificação utf-8-sig e deduplicação."""
    caminho_path = Path(caminho)
    caminho_path.parent.mkdir(parents=True, exist_ok=True)
    campos = campos or CAMPOS_PADRAO

    registros_existentes = carregar_resultados_csv(caminho_path)
    registros_filtrados = deduplicar_resultados(resultados, registros_existentes)
    todos_registros = registros_existentes + registros_filtrados

    with caminho_path.open("w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(todos_registros)

    logger.info(
        "Arquivo CSV salvo em '%s'. Adicionados %d novos registros (total: %d).",
        caminho_path,
        len(registros_filtrados),
        len(todos_registros),
    )
    return caminho_path


def salvar_json(
    resultados: List[Dict[str, str]], caminho: Union[str, Path]
) -> Path:
    """Salva os resultados em formato JSON estruturado."""
    caminho_path = Path(caminho)
    caminho_path.parent.mkdir(parents=True, exist_ok=True)

    with caminho_path.open("w", encoding="utf-8") as arquivo:
        json.dump(resultados, arquivo, ensure_ascii=False, indent=2)

    logger.info("Arquivo JSON salvo em '%s' com %d registros.", caminho_path, len(resultados))
    return caminho_path
