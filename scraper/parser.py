import logging
from datetime import datetime, timezone
from html import unescape
from typing import Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def extrair_url_original(url: str) -> str:
    """Extrai a URL real do parâmetro 'u' caso a URL fornecida seja um link de rastreamento da Globo."""
    if not url:
        return ""

    url_str = str(url).strip()
    try:
        parsed = urlparse(url_str)
        parametros = parse_qs(parsed.query)
        if "u" in parametros and parametros["u"]:
            url_desenvelopada = unquote(parametros["u"][0])
            return url_desenvelopada.strip()
    except Exception as erro:
        logger.warning("Falha ao desenvelopar URL '%s': %s", url_str, erro)

    return url_str


import re

PADROES_PROMOCIONAIS = [
    r"🗒️?\s*Tem alguma sugestão de reportagem\?\s*(Envie|Mande)\s+para\s+o\s+g1.*?",
    r"[✅📲📱➡️☎️💻]?\s*(Clique|Siga|Participe|Entre|Se inscreva|se inscreva|Favorite)\b.*?(WhatsApp|Instagram|Google|Telegram|g1|TV).*?",
    r"[✅📲📱➡️]?\s*(Veja mais|Leia mais|Veja outras)\s+notícias\s+(da região|sobre a região|em g1|no g1).*?",
    r"[✅📲📱➡️]?\s*(VÍDEOS|Vídeos|Assista aos vídeos)\s+(mais assistidos|do g1).*?",
    r"^\s*Agora no g1\s*$",
    r"^\s*LEIA TAMBÉM:?\s*$",
    r"^\s*Leia também:?\s*$",
    r"^\s*Telefone / WhatsApp:.*$",
]


def remover_mensagens_promocionais(texto: str) -> str:
    """Remove chamadas promocionais, vinhetas do WhatsApp/Instagram e bordões institucionais do G1."""
    if not texto:
        return ""

    linhas = str(texto).split("\n")
    linhas_limpas = []
    for linha in linhas:
        linha_processada = linha
        for padrao in PADROES_PROMOCIONAIS:
            linha_processada = re.sub(padrao, "", linha_processada, flags=re.IGNORECASE).strip()
        if linha_processada:
            linhas_limpas.append(linha_processada)

    return "\n".join(linhas_limpas).strip()


def limpar_html(texto: Optional[str]) -> str:
    """Remove marcações HTML (como <em>), decodifica entidades e remove mensagens promocionais do G1."""
    if not texto:
        return ""

    try:
        texto_desformatado = unescape(str(texto))
        soup = BeautifulSoup(texto_desformatado, "html.parser")
        texto_limpo = soup.get_text(" ", strip=True)
        return remover_mensagens_promocionais(texto_limpo)
    except Exception as erro:
        logger.warning("Falha ao limpar HTML do texto: %s", erro)
        return remover_mensagens_promocionais(str(texto).strip())



def parsear_hit_api(hit: dict, lote: int = 0) -> dict:
    """Normaliza um item (hit) retornado da API REST da Globo."""
    fonte = hit.get("_source", {}) if isinstance(hit, dict) else {}

    url_bruta = fonte.get("url", "")
    url_final = extrair_url_original(url_bruta)

    titulo = limpar_html(fonte.get("title", ""))
    resumo = limpar_html(fonte.get("caption", ""))
    conteudo_completo = limpar_html(fonte.get("body", ""))
    data_pub = fonte.get("issued", "") or fonte.get("created", "") or ""

    return {
        "titulo": titulo,
        "url": url_final,
        "resumo": resumo,
        "conteudo_completo": conteudo_completo,
        "data_publicacao": str(data_pub),
        "pagina": lote,
        "coletado_em": datetime.now(timezone.utc).isoformat(),
    }


def parsear_html_playwright(html_conteudo: str, lote: int = 0) -> List[Dict[str, str]]:
    """Parseia o HTML renderizado retornado pelo Playwright extraindo os cards de notícias."""
    if not html_conteudo:
        return []

    soup = BeautifulSoup(html_conteudo, "html.parser")
    # Seletores principais e fallbacks do G1
    cards = soup.select("li.widget.widget--card.widget--info")
    if not cards:
        cards = soup.select("div.resultado") or soup.select(".widget--info")

    resultados = []
    for card in cards:
        # Título
        elem_titulo = (
            card.select_one(".widget--info__title")
            or card.select_one("div.titulo")
            or card.select_one("h2")
        )
        titulo = elem_titulo.get_text(" ", strip=True) if elem_titulo else ""

        # Link (URL)
        elem_link = (
            card.select_one("a.widget--info__media")
            or card.select_one("a[href]")
        )
        url_bruta = elem_link.get("href", "") if elem_link else ""
        url = extrair_url_original(url_bruta)

        # Resumo
        elem_resumo = (
            card.select_one(".widget--info__description")
            or card.select_one("p.resumo")
            or card.select_one(".widget--info__text")
        )
        resumo = elem_resumo.get_text(" ", strip=True) if elem_resumo else ""

        # Data
        elem_data = (
            card.select_one(".widget--info__meta span")
            or card.select_one("span.data")
            or card.select_one(".widget--info__meta")
        )
        data_pub = elem_data.get_text(" ", strip=True) if elem_data else ""

        if not titulo and not url:
            continue

        resultados.append(
            {
                "titulo": titulo,
                "url": url,
                "resumo": resumo,
                "conteudo_completo": "",
                "data_publicacao": data_pub,
                "pagina": lote,
                "coletado_em": datetime.now(timezone.utc).isoformat(),
            }
        )

    return resultados
