from unittest.mock import MagicMock, patch
from scraper.browser_collector import coletar_noticias_browser


@patch("scraper.browser_collector.sync_playwright")
def test_coletar_noticias_browser_mock(mock_playwright, sample_html_content):
    mock_context = MagicMock()
    mock_browser = MagicMock()
    mock_page = MagicMock()

    mock_playwright.return_value.__enter__.return_value = mock_context
    mock_context.chromium.launch.return_value = mock_browser
    mock_browser.new_page.return_value = mock_page
    mock_page.content.return_value = sample_html_content

    resultados = coletar_noticias_browser("lgpd", max_scrolls=1, limite=2)
    assert len(resultados) == 2
    assert resultados[0]["titulo"] == "Nova regra da LGPD entra em vigor"
