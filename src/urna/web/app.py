"""Aplicação web (FastHTML): monta o app e registra as rotas de cada tela.

* Sem CDN: o htmx é servido de ``static/`` (cópia da versão 2.0.7), e o estilo é um CSS local.
* JavaScript só na apresentação (``static/animacoes.js``): movimento contínuo entre um quadro e o
  seguinte, reprodução automática e rolagem até o nó atual. Regras, estruturas e algoritmos ficam
  em Python, e os formulários funcionam também sem JavaScript.
* As regras ficam em ``urna.game`` e ``urna.core``; aqui só há apresentação.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from fasthtml.common import Link, Meta, Script, fast_app

from urna.web.telas import busca, consultas, editor, fase4, fase5, fases_1_a_3, menu

ESTATICOS = Path(__file__).parent / "static"



def versionado(arquivo: str) -> str:
    """Endereço com a versão do arquivo (?v=…): quando ele muda, o navegador baixa o novo em vez de
    usar a cópia antiga do cache (que, combinada com o HTML novo, desmontaria o layout)."""
    return f"/{arquivo}?v={hashlib.sha256((ESTATICOS / arquivo).read_bytes()).hexdigest()[:10]}"


app, rt = fast_app(
    default_hdrs=False,
    pico=False,
    title="Urna Lógica",
    key_fname=".sesskey",
    static_path=str(ESTATICOS),
    hdrs=(
        Meta(charset="utf-8"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Link(rel="stylesheet", href=versionado("estilo.css")),
        Script(src="/htmx.min.js"),
        Script(src=versionado("animacoes.js")),
    ),
    htmlkw={"lang": "pt-BR"},
)

for tela in (menu, fases_1_a_3, fase4, fase5, consultas, busca, editor):
    tela.rotas.to_app(app)
