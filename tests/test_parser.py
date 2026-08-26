from scraper.parser import (
    extrair_url_original,
    limpar_html,
    parsear_hit_api,
    parsear_html_playwright,
    remover_mensagens_promocionais,
)


def test_extrair_url_original():
    url_globo_tracking = (
        "https://busca.globo.com/link?u=https%3A%2F%2Fg1.globo.com%2Ftecnologia%2Fnoticia.ghtml"
    )
    url_esperada = "https://g1.globo.com/tecnologia/noticia.ghtml"
    assert extrair_url_original(url_globo_tracking) == url_esperada

    url_direta = "https://g1.globo.com/politica/noticia.ghtml"
    assert extrair_url_original(url_direta) == url_direta

    assert extrair_url_original("") == ""


def test_limpar_html():
    html_com_tags = "Nova regra da <em>LGPD</em> &amp; Segurança"
    assert limpar_html(html_com_tags) == "Nova regra da LGPD & Segurança"
    assert limpar_html(None) == ""


def test_remover_mensagens_promocionais():
    texto_com_propaganda = (
        "Notícia sobre LGPD.\n"
        "🗒️Tem alguma sugestão de reportagem? Envie para o g1\n"
        "✅ Clique aqui para seguir o canal do g1 DF no WhatsApp\n"
        "Texto final da notícia."
    )
    resultado = remover_mensagens_promocionais(texto_com_propaganda)
    assert "Notícia sobre LGPD." in resultado
    assert "Texto final da notícia." in resultado
    assert "sugestão de reportagem" not in resultado
    assert "canal do g1" not in resultado



def test_parsear_hit_api(sample_api_json):
    hit = sample_api_json[0]["result"]["hits"]["hits"][0]
    resultado = parsear_hit_api(hit, lote=1)

    assert resultado["titulo"] == "Nova regra da LGPD entra em vigor"
    assert resultado["url"] == "https://g1.globo.com/tecnologia/noticia/2026/01/01/nova-regra-lgpd.ghtml"
    assert resultado["resumo"] == "Resumo sobre as novas diretrizes de proteção de dados."
    assert "conteudo_completo" in resultado
    assert resultado["pagina"] == 1
    assert "coletado_em" in resultado


def test_parsear_html_playwright(sample_html_content):
    resultados = parsear_html_playwright(sample_html_content, lote=0)
    assert len(resultados) == 2

    assert resultados[0]["titulo"] == "Nova regra da LGPD entra em vigor"
    assert resultados[0]["url"] == "https://g1.globo.com/tecnologia/noticia/2026/01/01/nova-regra-lgpd.ghtml"
    assert resultados[0]["resumo"] == "Resumo sobre as novas diretrizes de proteção de dados."
    assert resultados[0]["data_publicacao"] == "há 2 horas"
