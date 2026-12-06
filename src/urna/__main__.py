"""Ponto de entrada do jogo: `uv run urna` e abrir http://127.0.0.1:5001 no navegador.

Endereço e porta podem vir do ambiente (``HOST`` e ``PORT``): é assim que a hospedagem
(Render) publica o jogo. Sem essas variáveis, o jogo roda só no próprio computador.
"""

import os

import uvicorn

HOST_PADRAO = "127.0.0.1"
PORTA_PADRAO = 5001


def endereco() -> tuple[str, int]:
    return os.environ.get("HOST", HOST_PADRAO), int(os.environ.get("PORT", PORTA_PADRAO))


def main() -> None:
    host, porta = endereco()
    print(f"Urna Lógica: abra http://{host}:{porta} no navegador (Ctrl+C para encerrar).")
    # Um único processo: as partidas ficam na memória dele (sem banco de dados).
    uvicorn.run("urna.web.app:app", host=host, port=porta)


if __name__ == "__main__":
    main()
