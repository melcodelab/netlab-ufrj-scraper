from scraper.storage import (
    carregar_resultados_csv,
    deduplicar_resultados,
    salvar_csv,
    salvar_json,
)


def test_deduplicar_resultados():
    existentes = [{"url": "https://g1.globo.com/1"}, {"url": "https://g1.globo.com/2"}]
    novos = [
        {"url": "https://g1.globo.com/2"},  # Duplicado de existente
        {"url": "https://g1.globo.com/3"},  # Novo
        {"url": "https://g1.globo.com/3"},  # Duplicado no próprio lote
    ]

    filtrados = deduplicar_resultados(novos, existentes)
    assert len(filtrados) == 1
    assert filtrados[0]["url"] == "https://g1.globo.com/3"


def test_salvar_e_carregar_csv(tmp_path):
    caminho_csv = tmp_path / "test_output.csv"
    dados_iniciais = [
        {
            "titulo": "Notícia 1",
            "url": "https://g1.globo.com/1",
            "resumo": "Resumo 1",
            "conteudo_completo": "Corpo da notícia 1",
            "data_publicacao": "2026-01-01",
            "pagina": 0,
            "coletado_em": "2026-08-25T12:00:00Z",
        }
    ]

    salvar_csv(dados_iniciais, caminho_csv)
    assert caminho_csv.exists()

    carregados = carregar_resultados_csv(caminho_csv)
    assert len(carregados) == 1
    assert carregados[0]["titulo"] == "Notícia 1"
    assert carregados[0]["url"] == "https://g1.globo.com/1"

    # Tenta salvar novamente com item repetido + item novo
    dados_segunda_coleta = [
        dados_iniciais[0],
        {
            "titulo": "Notícia 2",
            "url": "https://g1.globo.com/2",
            "resumo": "Resumo 2",
            "conteudo_completo": "Corpo da notícia 2",
            "data_publicacao": "2026-01-02",
            "pagina": 0,
            "coletado_em": "2026-08-25T12:01:00Z",
        },
    ]

    salvar_csv(dados_segunda_coleta, caminho_csv)
    carregados_pos = carregar_resultados_csv(caminho_csv)
    assert len(carregados_pos) == 2
    urls = [r["url"] for r in carregados_pos]
    assert urls == ["https://g1.globo.com/1", "https://g1.globo.com/2"]


def test_salvar_json(tmp_path):
    caminho_json = tmp_path / "test_output.json"
    dados = [{"titulo": "Notícia 1", "url": "https://g1.globo.com/1"}]

    salvar_json(dados, caminho_json)
    assert caminho_json.exists()
