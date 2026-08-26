import argparse
import csv
import logging
import re
from datetime import datetime
from pathlib import Path
from textwrap import dedent
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_PADRAO_ISO_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
_PADRAO_DATA_RELATIVA = re.compile(r"^(há\s+\d+|ontem|hoje|agora)", re.IGNORECASE)


class AvaliadorQualidadeDados:
    """Avaliador de qualidade dos dados coletados pelo scraper do G1."""

    CAMPOS_OBRIGATORIOS = ["titulo", "url", "resumo", "data_publicacao", "pagina", "coletado_em"]

    def __init__(self, caminho_coletado: Path, caminho_referencia: Optional[Path] = None):
        self.caminho_coletado = Path(caminho_coletado)
        self.caminho_referencia = Path(caminho_referencia) if caminho_referencia else None

        self.dados_coletados = self._carregar_csv(self.caminho_coletado)
        self.dados_referencia = self._carregar_csv(self.caminho_referencia) if self.caminho_referencia else []

    def _carregar_csv(self, caminho: Path) -> List[Dict[str, str]]:
        if not caminho.exists():
            logger.error("Arquivo nao encontrado: %s", caminho)
            return []
        with caminho.open(newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    def avaliar_completude(self) -> float:
        if not self.dados_coletados:
            return 0.0
        total = len(self.dados_coletados) * len(self.CAMPOS_OBRIGATORIOS)
        preenchidos = sum(
            1 for row in self.dados_coletados for campo in self.CAMPOS_OBRIGATORIOS
            if row.get(campo, "").strip()
        )
        return (preenchidos / total) * 100.0

    def avaliar_unicidade(self) -> float:
        if not self.dados_coletados:
            return 0.0
        urls = [r.get("url", "").strip() for r in self.dados_coletados if r.get("url", "").strip()]
        return (len(set(urls)) / len(urls) * 100.0) if urls else 0.0

    def avaliar_resumos_truncados(self) -> Tuple[float, int]:
        """Detecta resumos com '...' — sinal de extração parcial do motor de busca."""
        if not self.dados_coletados:
            return (0.0, 0)
        total = len(self.dados_coletados)
        truncados = sum(
            1 for r in self.dados_coletados
            if r.get("resumo", "").strip().startswith("...") or r.get("resumo", "").strip().endswith("...")
        )
        return ((truncados / total) * 100.0, truncados)

    def avaliar_datas_relativas(self) -> Tuple[float, int]:
        """Datas como 'há 2 horas' não foram normalizadas para ISO."""
        if not self.dados_coletados:
            return (0.0, 0)
        com_data = [r.get("data_publicacao", "").strip() for r in self.dados_coletados if r.get("data_publicacao", "").strip()]
        relativas = sum(1 for d in com_data if _PADRAO_DATA_RELATIVA.match(d))
        return ((relativas / len(com_data) * 100.0), relativas) if com_data else (0.0, 0)

    def avaliar_timestamps(self) -> float:
        """Verifica se coletado_em está no formato ISO 8601."""
        if not self.dados_coletados:
            return 0.0
        validos = sum(1 for r in self.dados_coletados if _PADRAO_ISO_DATETIME.match(r.get("coletado_em", "").strip()))
        return (validos / len(self.dados_coletados)) * 100.0

    def avaliar_atualidade(self) -> Tuple[float, int]:
        """Média de dias entre publicação e coleta (só datas absolutas)."""
        if not self.dados_coletados:
            return (0.0, 0)

        diferencas = []
        for row in self.dados_coletados:
            pub = row.get("data_publicacao", "").strip()
            col = row.get("coletado_em", "").strip()
            if not pub or not col or _PADRAO_DATA_RELATIVA.match(pub):
                continue
            try:
                dt_pub = self._parse_data(pub)
                dt_col = datetime.fromisoformat(col.replace("Z", "+00:00"))
                if dt_pub.tzinfo is None and dt_col.tzinfo is not None:
                    dt_col = dt_col.replace(tzinfo=None)
                diff = (dt_col - dt_pub).total_seconds() / 86400
                if diff >= 0:
                    diferencas.append(diff)
            except Exception:
                continue

        return (sum(diferencas) / len(diferencas), len(diferencas)) if diferencas else (0.0, 0)

    def avaliar_rastreabilidade(self) -> float:
        if not self.dados_coletados:
            return 0.0
        ok = sum(1 for r in self.dados_coletados if r.get("pagina", "").strip() and r.get("coletado_em", "").strip())
        return (ok / len(self.dados_coletados)) * 100.0

    def avaliar_cobertura(self) -> Optional[Tuple[float, int, int]]:
        if not self.dados_referencia or not self.dados_coletados:
            return None
        ref = {r.get("url", "").strip() for r in self.dados_referencia if r.get("url")}
        col = {r.get("url", "").strip() for r in self.dados_coletados if r.get("url")}
        if not ref:
            return (0.0, 0, 0)
        enc = ref & col
        return ((len(enc) / len(ref)) * 100.0, len(enc), len(ref))

    def avaliar_precisao(self) -> Optional[Tuple[float, int, int]]:
        if not self.dados_referencia or not self.dados_coletados:
            return None
        ref = {r.get("url", "").strip(): r for r in self.dados_referencia if r.get("url")}
        corretos = total = 0
        for row in self.dados_coletados:
            url = row.get("url", "").strip()
            if url in ref:
                total += 1
                if row.get("titulo", "").strip() == ref[url].get("titulo", "").strip():
                    corretos += 1
        return ((corretos / total) * 100.0, corretos, total) if total else (0.0, 0, 0)

    @staticmethod
    def _parse_data(valor: str) -> datetime:
        for fmt in ["%d/%m/%Y", "%d/%m/%Y %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"]:
            try:
                return datetime.strptime(valor.strip(), fmt)
            except ValueError:
                continue
        raise ValueError(f"Formato nao reconhecido: {valor!r}")

    def gerar_relatorio(self) -> str:
        comp = self.avaliar_completude()
        uni = self.avaliar_unicidade()
        pct_trunc, qtd_trunc = self.avaliar_resumos_truncados()
        pct_rel, qtd_rel = self.avaliar_datas_relativas()
        ts = self.avaliar_timestamps()
        dias, qtd_dias = self.avaliar_atualidade()
        rast = self.avaliar_rastreabilidade()

        cob = self.avaliar_cobertura()
        prec = self.avaliar_precisao()

        bloco_ref = ""
        if cob is not None and prec is not None:
            bloco_ref = dedent(f"""\
            ## Validação contra Amostra de Referência

            | Dimensão | Resultado |
            |---|---|
            | Cobertura | {cob[0]:.1f}% ({cob[1]}/{cob[2]} URLs encontradas) |
            | Precisão | {prec[0]:.1f}% ({prec[1]}/{prec[2]} títulos idênticos) |
            """)

        relatorio_base = dedent(f"""\
        # Relatório de Qualidade dos Dados

        **Arquivo**: `{self.caminho_coletado.name}` | **Registros**: {len(self.dados_coletados)}

        ## Métricas Intrínsecas

        | Dimensão | Métrica | Valor |
        |---|---|---|
        | Completude | Campos obrigatórios preenchidos | {comp:.1f}% |
        | Unicidade | URLs únicas (sem duplicatas) | {uni:.1f}% |
        | Consistência | Timestamps no formato ISO 8601 | {ts:.1f}% |
        | Rastreabilidade | Registros com página e timestamp | {rast:.1f}% |
        | Resumos truncados | Com '...' (extração parcial) | {pct_trunc:.1f}% ({qtd_trunc}) |
        | Datas relativas | Não normalizadas (ex: "há 2h") | {pct_rel:.1f}% ({qtd_rel}) |
        | Atualidade | Média de dias pub→coleta | {dias:.1f} dias ({qtd_dias} regs) |
        """)

        if bloco_ref:
            return f"{relatorio_base}\n{bloco_ref}"
        return relatorio_base

    def exibir(self):
        print(self.gerar_relatorio())


def main():
    parser = argparse.ArgumentParser(description="Avaliador de qualidade dos dados do G1")
    parser.add_argument("-c", "--coletado", required=True, help="CSV coletado")
    parser.add_argument("-r", "--referencia", help="CSV de referência (opcional)")
    parser.add_argument("-o", "--output", help="Caminho para salvar o relatório em Markdown (opcional)")
    args = parser.parse_args()

    av = AvaliadorQualidadeDados(Path(args.coletado), Path(args.referencia) if args.referencia else None)
    relatorio = av.gerar_relatorio()
    print(relatorio)

    if args.output:
        caminho_out = Path(args.output)
        caminho_out.parent.mkdir(parents=True, exist_ok=True)
        caminho_out.write_text(relatorio, encoding="utf-8")
        logger.info("Relatório salvo em %s", caminho_out)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    main()