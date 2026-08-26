from pathlib import Path

import pytest

from scraper.quality.evaluator import AvaliadorQualidadeDados


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

HEADER = "titulo,url,resumo,conteudo_completo,data_publicacao,pagina,coletado_em\n"


def _csv(tmp_path: Path, rows: list[str], filename: str = "coletado.csv") -> Path:
    """Cria um CSV temporário com cabeçalho padrão e as linhas fornecidas."""
    p = tmp_path / filename
    p.write_text(HEADER + "\n".join(rows), encoding="utf-8-sig")
    return p


def _ref(tmp_path: Path, rows: list[str]) -> Path:
    """Cria um CSV de referência."""
    p = tmp_path / "referencia.csv"
    p.write_text(
        "titulo,url,resumo,data_publicacao\n" + "\n".join(rows),
        encoding="utf-8-sig",
    )
    return p


# ---------------------------------------------------------------------------
# Completude
# ---------------------------------------------------------------------------


def test_completude_todos_preenchidos(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título suficiente",https://g1.globo.com/1,Resumo,Corpo,2026-08-25T10:00:00Z,0,2026-08-25T12:00:00+00:00'],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_completude() == 100.0


def test_completude_campo_faltando(tmp_path):
    # resumo vazio -> 5/6 campos OK
    csv = _csv(
        tmp_path,
        ['"Título suficiente",https://g1.globo.com/1,,Corpo,2026-08-25T10:00:00Z,0,2026-08-25T12:00:00+00:00'],
    )
    pct = AvaliadorQualidadeDados(csv).avaliar_completude()
    assert pct < 100.0
    assert pct == pytest.approx((5 / 6) * 100, abs=0.1)


# ---------------------------------------------------------------------------
# Unicidade
# ---------------------------------------------------------------------------


def test_unicidade_sem_duplicatas(tmp_path):
    csv = _csv(
        tmp_path,
        [
            '"A",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00',
            '"B",https://g1.globo.com/2,R,,2026-08-25,0,2026-08-25T12:00:00+00:00',
        ],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_unicidade() == 100.0


def test_unicidade_com_duplicata(tmp_path):
    csv = _csv(
        tmp_path,
        [
            '"A",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00',
            '"A",https://g1.globo.com/1,R,,2026-08-25,1,2026-08-25T13:00:00+00:00',
        ],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_unicidade() == 50.0


# ---------------------------------------------------------------------------
# Resumos truncados
# ---------------------------------------------------------------------------


def test_resumo_sem_truncamento(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,"Resumo editorial completo.",,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_resumos_truncados()
    assert qtd == 0
    assert pct == 0.0


def test_resumo_truncado_no_inicio(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,"...trecho parcial",,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_resumos_truncados()
    assert qtd == 1
    assert pct == 100.0


def test_resumo_truncado_no_fim(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,"trecho que termina sem fechar...",,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_resumos_truncados()
    assert qtd == 1
    assert pct == 100.0


def test_resumo_truncado_misto(tmp_path):
    """Um truncado e um normal -> 50%."""
    csv = _csv(
        tmp_path,
        [
            '"Título A",https://g1.globo.com/1,"...parcial",,2026-08-25,0,2026-08-25T12:00:00+00:00',
            '"Título B",https://g1.globo.com/2,"Resumo completo.",,2026-08-25,0,2026-08-25T12:00:00+00:00',
        ],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_resumos_truncados()
    assert qtd == 1
    assert pct == 50.0


# ---------------------------------------------------------------------------
# Datas relativas
# ---------------------------------------------------------------------------


def test_datas_relativas_ha(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,"há 3 horas",0,2026-08-25T12:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_datas_relativas()
    assert qtd == 1
    assert pct == 100.0


def test_datas_relativas_ontem(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,ontem,0,2026-08-25T12:00:00+00:00'],
    )
    _, qtd = AvaliadorQualidadeDados(csv).avaliar_datas_relativas()
    assert qtd == 1


def test_datas_absolutas_nao_sao_relativas(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,25/08/2026 14:00,0,2026-08-25T17:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_datas_relativas()
    assert qtd == 0
    assert pct == 0.0


def test_datas_sem_preenchimento_retorna_zero(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,,0,2026-08-25T12:00:00+00:00'],
    )
    pct, qtd = AvaliadorQualidadeDados(csv).avaliar_datas_relativas()
    assert qtd == 0
    assert pct == 0.0


# ---------------------------------------------------------------------------
# Timestamps ISO 8601
# ---------------------------------------------------------------------------


def test_timestamp_iso_valido(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_timestamps() == 100.0


def test_timestamp_formato_invalido(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,25/08/2026'],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_timestamps() == 0.0


def test_timestamp_misto(tmp_path):
    """Um ISO válido e um inválido -> 50%."""
    csv = _csv(
        tmp_path,
        [
            '"A",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00',
            '"B",https://g1.globo.com/2,R,,2026-08-25,0,25/08/2026',
        ],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_timestamps() == 50.0


# ---------------------------------------------------------------------------
# Atualidade (ignora datas relativas)
# ---------------------------------------------------------------------------


def test_atualidade_data_absoluta(tmp_path):
    # Publicado 5 dias antes da coleta
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,20/08/2026,0,2026-08-25T00:00:00+00:00'],
    )
    media, qtd = AvaliadorQualidadeDados(csv).avaliar_atualidade()
    assert qtd == 1
    assert media == pytest.approx(5.0, abs=0.1)


def test_atualidade_ignora_data_relativa(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,"há 2 horas",0,2026-08-25T12:00:00+00:00'],
    )
    media, qtd = AvaliadorQualidadeDados(csv).avaliar_atualidade()
    assert qtd == 0
    assert media == 0.0


# ---------------------------------------------------------------------------
# Rastreabilidade
# ---------------------------------------------------------------------------


def test_rastreabilidade_completa(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_rastreabilidade() == 100.0


def test_rastreabilidade_sem_pagina(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,,2026-08-25T12:00:00+00:00'],
    )
    assert AvaliadorQualidadeDados(csv).avaliar_rastreabilidade() == 0.0


# ---------------------------------------------------------------------------
# Cobertura e precisão (sem referência -> None)
# ---------------------------------------------------------------------------


def test_sem_referencia_retorna_none(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    av = AvaliadorQualidadeDados(csv)
    assert av.avaliar_cobertura() is None
    assert av.avaliar_precisao() is None


def test_cobertura_com_referencia(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título LGPD",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
        filename="col.csv",
    )
    ref = _ref(tmp_path, ['"Título LGPD",https://g1.globo.com/1,R,2026-08-25'])
    cob = AvaliadorQualidadeDados(csv, ref).avaliar_cobertura()
    assert cob is not None
    assert cob[0] == 100.0
    assert cob[1] == 1
    assert cob[2] == 1


def test_precisao_titulo_identico(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título LGPD",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
        filename="col.csv",
    )
    ref = _ref(tmp_path, ['"Título LGPD",https://g1.globo.com/1,R,2026-08-25'])
    prec = AvaliadorQualidadeDados(csv, ref).avaliar_precisao()
    assert prec is not None
    assert prec[0] == 100.0


def test_precisao_titulo_diferente(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título Coletado",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
        filename="col.csv",
    )
    ref = _ref(tmp_path, ['"Título Referência",https://g1.globo.com/1,R,2026-08-25'])
    prec = AvaliadorQualidadeDados(csv, ref).avaliar_precisao()
    assert prec is not None
    assert prec[0] == 0.0


# ---------------------------------------------------------------------------
# Relatório — estrutura e blocos condicionais
# ---------------------------------------------------------------------------


def test_relatorio_sem_referencia_nao_tem_bloco_ref(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    rel = AvaliadorQualidadeDados(csv).gerar_relatorio()
    assert "Relatório de Qualidade dos Dados" in rel
    assert "Validação contra Amostra de Referência" not in rel


def test_relatorio_com_referencia_tem_bloco_ref(tmp_path):
    csv = _csv(
        tmp_path,
        ['"Título LGPD",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
        filename="col.csv",
    )
    ref = _ref(tmp_path, ['"Título LGPD",https://g1.globo.com/1,R,2026-08-25'])
    rel = AvaliadorQualidadeDados(csv, ref).gerar_relatorio()
    assert "Validação contra Amostra de Referência" in rel
    assert "Cobertura" in rel
    assert "Precisão" in rel


def test_exibir_imprime_relatorio(tmp_path, capsys):
    csv = _csv(
        tmp_path,
        ['"Título",https://g1.globo.com/1,R,,2026-08-25,0,2026-08-25T12:00:00+00:00'],
    )
    AvaliadorQualidadeDados(csv).exibir()
    saida = capsys.readouterr().out
    assert "Relatório de Qualidade dos Dados" in saida
