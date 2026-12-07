"""Gera docs/relatorio-tecnico.pdf a partir de docs/relatorio-tecnico.md.

Uso: ``uv run python scripts/gerar_relatorio_pdf.py``

1. Substitui cada linha ``<!-- incluir: caminho.md -->`` pelo conteúdo do arquivo (sem o título
   de nível 1, com os títulos rebaixados um nível), para as métricas e o registro de IAG saírem
   sempre dos arquivos atualizados.
2. Converte o Markdown em HTML (pacote ``markdown``) com um estilo de impressão; as imagens são
   lidas de ``docs/`` (figuras da AVL e capturas das telas).
3. Imprime o HTML em PDF com o Google Chrome em modo headless.

Para atualizar as métricas antes, rode ``uv run python scripts/gerar_metricas.py``.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
ORIGEM = RAIZ / "docs" / "relatorio-tecnico.md"
DESTINO = RAIZ / "docs" / "relatorio-tecnico.pdf"
INCLUSAO = re.compile(r"^<!-- incluir: (?P<caminho>\S+) -->$", re.MULTILINE)

CHROME = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
]

ESTILO = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1d232a; }
h1 { font-size: 20pt; margin: 0 0 4pt; color: #0b4f6c; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; color: #0b4f6c; border-bottom: 1px solid #c9d3dc; padding-bottom: 2pt;
     break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; break-after: avoid; }
h4 { font-size: 10.5pt; margin: 10pt 0 4pt; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
blockquote { margin: 6pt 0; padding: 4pt 10pt; border-left: 3px solid #0b4f6c; color: #44505c; background: #f3f6f8; }
code { font-family: Menlo, Consolas, monospace; font-size: 9pt; background: #f1f3f5; padding: 0 2pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 8.5pt; break-inside: auto; }
tr { break-inside: avoid; }
th, td { border: 1px solid #c9d3dc; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #eaf0f4; }
hr { border: none; border-top: 1px solid #c9d3dc; margin: 10pt 0; }
img { display: block; max-width: 100%; height: auto; margin: 6pt auto 2pt; }
p > img[src*="telas/"] { border: 1px solid #c9d3dc; max-height: 115mm; }
p:has(> img) { break-inside: avoid; text-align: center; font-size: 9pt; color: #44505c; }
td img { margin: 0; max-height: 45mm; }
"""


def incluir(texto: str) -> str:
    def substituir(m: re.Match) -> str:
        conteudo = (RAIZ / m["caminho"]).read_text(encoding="utf-8")
        conteudo = re.sub(r"^# .*\n", "", conteudo, count=1, flags=re.MULTILINE)  # título do arquivo
        return re.sub(r"^(#{2,5}) ", r"#\1 ", conteudo, flags=re.MULTILINE)  # rebaixa os títulos

    return INCLUSAO.sub(substituir, texto)


def encontrar_chrome() -> str:
    for candidato in CHROME:
        if Path(candidato).exists() or shutil.which(candidato):
            return candidato
    sys.exit("Google Chrome/Chromium não encontrado: necessário para imprimir o PDF.")


def main() -> None:
    corpo = markdown.markdown(incluir(ORIGEM.read_text(encoding="utf-8")), extensions=["tables", "fenced_code"])
    html = f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><base href="{(RAIZ / 'docs').as_uri()}/"><style>{ESTILO}</style></head><body>{corpo}</body></html>'
    with tempfile.TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / "relatorio.html"
        arquivo.write_text(html, encoding="utf-8")
        subprocess.run(
            [encontrar_chrome(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={DESTINO}", arquivo.as_uri()],
            check=True, capture_output=True,
        )
    print(f"Relatório gravado em {DESTINO}")


if __name__ == "__main__":
    main()
