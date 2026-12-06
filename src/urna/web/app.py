"""Aplicação web (FastHTML): monta o app e registra as rotas de cada tela.

* Sem CDN: o htmx é servido de ``static/`` (cópia da versão 2.0.7), e o estilo é um CSS local.
* Sem JavaScript próprio: os formulários funcionam também sem htmx.
* As regras ficam em ``urna.game`` e ``urna.core``; aqui só há apresentação.
"""

from __future__ import annotations

from pathlib import Path

from fasthtml.common import Link, Meta, Script, fast_app

from urna.web.telas import consultas, fase4, fase5, fases_1_a_3, menu

ESTATICOS = Path(__file__).parent / "static"

app, rt = fast_app(
    default_hdrs=False,
    pico=False,
    title="Urna Lógica",
    key_fname=".sesskey",
    static_path=str(ESTATICOS),
    hdrs=(
        Meta(charset="utf-8"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Link(rel="stylesheet", href="/estilo.css"),
        Script(src="/htmx.min.js"),
    ),
    htmlkw={"lang": "pt-BR"},
)

for tela in (menu, fases_1_a_3, fase4, fase5, consultas):
    tela.rotas.to_app(app)
