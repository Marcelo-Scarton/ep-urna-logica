"""Ponto de entrada do jogo: `uv run urna` e abrir http://127.0.0.1:5001 no navegador.

Na hospedagem (Render), a porta vem da variável de ambiente ``PORT``; nesse caso o jogo
atende conexões externas (``0.0.0.0``). Sem ``PORT``, roda só no próprio computador.
"""

import os

import uvicorn

HOST_LOCAL = "127.0.0.1"
HOST_PUBLICO = "0.0.0.0"
PORTA_LOCAL = 5001


def endereco() -> tuple[str, int]:
    porta = os.environ.get("PORT")
    if porta is None:
        return HOST_LOCAL, PORTA_LOCAL
    return HOST_PUBLICO, int(porta)


def main() -> None:
    host, porta = endereco()
    print(f"Urna Lógica: abra http://{host}:{porta} no navegador (Ctrl+C para encerrar).")
    # Um único processo: as partidas ficam na memória dele (sem banco de dados).
    uvicorn.run("urna.web.app:app", host=host, port=porta)


if __name__ == "__main__":
    main()
