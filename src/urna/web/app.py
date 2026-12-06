"""Aplicação web (FastHTML): monta o app e registra as rotas de cada tela.

* Sem CDN: o htmx é servido de ``static/`` (cópia da versão 2.0.7), e o estilo é um CSS local.
* Sem JavaScript próprio: os formulários funcionam também sem htmx.
* As regras ficam em ``urna.game`` e ``urna.core``; aqui só há apresentação.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from fasthtml.common import Link, Meta, Script, fast_app

from urna.web.telas import consultas, fase4, fase5, fases_1_a_3, menu

ESTATICOS = Path(__file__).parent / "static"

# Versão do CSS no endereço (?v=…): quando o estilo muda, o navegador baixa o novo em vez de usar
# a cópia antiga do cache (que, combinada com o HTML novo, desmontaria o layout).
VERSAO_DO_ESTILO = hashlib.sha256((ESTATICOS / "estilo.css").read_bytes()).hexdigest()[:10]

# Chave que assina o cookie da sessão. Na hospedagem vem do ambiente (URNA_CHAVE_SESSAO), para
# não mudar a cada reinício; localmente, o FastHTML a gera e guarda em .sesskey (fora do git).
CHAVE_DA_SESSAO = os.environ.get("URNA_CHAVE_SESSAO") or None

app, rt = fast_app(
    default_hdrs=False,
    pico=False,
    title="Urna Lógica",
    secret_key=CHAVE_DA_SESSAO,
    key_fname=".sesskey",
    static_path=str(ESTATICOS),
    hdrs=(
        Meta(charset="utf-8"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Link(rel="stylesheet", href=f"/estilo.css?v={VERSAO_DO_ESTILO}"),
        Script(src="/htmx.min.js"),
    ),
    htmlkw={"lang": "pt-BR"},
)

for tela in (menu, fases_1_a_3, fase4, fase5, consultas):
    tela.rotas.to_app(app)
