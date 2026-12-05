"""Ponto de entrada do jogo: `uv run urna` e abrir http://127.0.0.1:5001 no navegador."""

import uvicorn

HOST = "127.0.0.1"
PORTA = 5001


def main() -> None:
    print(f"Urna Lógica: abra http://{HOST}:{PORTA} no navegador (Ctrl+C para encerrar).")
    uvicorn.run("urna.web.app:app", host=HOST, port=PORTA)


if __name__ == "__main__":
    main()
