from unittest.mock import MagicMock, patch
import requests
from scraper.api_collector import buscar_noticias_g1


@patch("scraper.api_collector.requests.post")
def test_buscar_noticias_g1_sucesso(mock_post, sample_api_json):
    mock_resposta = MagicMock()
    mock_resposta.raise_for_status.return_value = None
    mock_resposta.json.return_value = sample_api_json
    mock_post.return_value = mock_resposta

    resultados = buscar_noticias_g1("lgpd", limite=2)

    assert len(resultados) == 2
    assert resultados[0]["titulo"] == "Nova regra da LGPD entra em vigor"
    assert mock_post.called


@patch("scraper.api_collector.requests.post")
def test_buscar_noticias_g1_erro_http(mock_post):
    mock_resposta = MagicMock()
    mock_resposta.raise_for_status.side_effect = requests.HTTPError("500 Server Error")
    mock_post.return_value = mock_resposta

    resultados = buscar_noticias_g1("lgpd", limite=10)
    assert resultados == []
