# Evidência da árvore AVL

> Gerado por `uv run python scripts/gerar_evidencia_avl.py` a partir da AVL do jogo (`core/avl.py`), com o registro de rotações ligado. Atende à seção 8.3 do enunciado: inserções que provocam rotação, árvore antes e depois, busca por chave existente e por chave inexistente.

## Evidência da AVL no cofre da Fase 4

A chave de cada situação é a tupla `(posição, pistas, créditos)`, comparada componente a componente (primeiro a posição, em ordem alfabética). A BFS no mapa da Fase 3 descobre as situações nesta ordem: `(A, {}, 6)`, `(B, {}, 5)`, `(C, {}, 5)`. Elas são crescentes, então a terceira entra à direita da direita: o nó `(A, {}, 6)` fica com fator de balanceamento −2 e o cofre faz uma **rotação simples à esquerda (RR)**.

Cada nó mostra a chave curta (`A∅6` = posição A, sem pistas, 6 créditos), a altura e o fator de balanceamento (FB = altura da esquerda − altura da direita). Em amarelo, o nó desbalanceado.

| Antes da rotação | Depois da rotação |
|---|---|
| ![Cofre antes da rotação](figuras/avl-jogo-antes.svg) | ![Cofre depois da rotação](figuras/avl-jogo-depois.svg) |

Ao fim da exploração o cofre guarda 67 situações, com altura 7 e 29 rotações. As buscas descem da raiz comparando a chave procurada com a de cada nó (menor: esquerda; maior: direita). As figuras mostram só o caminho percorrido, em azul, e em cada nó o outro filho, que a busca descartou sem visitar (com a altura e o FB da subárvore inteira).

**Busca por uma chave existente**, `(C, {autenticação}, 1)` (estar em C com a credencial e 1 crédito): **encontrada** depois de 6 comparações, pelo caminho `(C, {}, 5)` → `(E, {sequência}, 4)` → `(D, {autenticação}, 3)` → `(C, {sequência}, 3)` → `(C, {sequência}, 1)` → `(C, {autenticação}, 1)`.

![Busca por chave existente](figuras/avl-busca-existente.svg)

**Busca por uma chave inexistente**, `(F, {}, 6)` (estar em F sem a credencial e sem gastar créditos, situação impossível): **não encontrada** depois de 7 comparações; a busca para quando o próximo filho não existe. Caminho: `(C, {}, 5)` → `(E, {sequência}, 4)` → `(H, {}, 3)` → `(G, {sequência}, 3)` → `(G, {autenticação, sequência}, 1)` → `(F, {autenticação}, 1)` → `(F, {autenticação}, 0)`.

![Busca por chave inexistente](figuras/avl-busca-inexistente.svg)

## Evidência da AVL: as quatro rotações

Sequências curtas de inserção que provocam cada caso, com a árvore real antes e depois.

| Inserções | Rotação | Antes | Depois |
|---|---|---|---|
| 30, 20, 10 | simples à direita (LL) | ![antes](figuras/avl-ll-antes.svg) | ![depois](figuras/avl-ll-depois.svg) |
| 10, 20, 30 | simples à esquerda (RR) | ![antes](figuras/avl-rr-antes.svg) | ![depois](figuras/avl-rr-depois.svg) |
| 30, 10, 20 | dupla esquerda-direita (LR) | ![antes](figuras/avl-lr-antes.svg) | ![depois](figuras/avl-lr-depois.svg) |
| 10, 30, 20 | dupla direita-esquerda (RL) | ![antes](figuras/avl-rl-antes.svg) | ![depois](figuras/avl-rl-depois.svg) |

- **simples à direita (LL)**: 10 entra à esquerda de 20, que está à esquerda de 30: o 30 fica com FB +2 e o filho, +1 (esquerda-esquerda).
- **simples à esquerda (RR)**: 30 entra à direita de 20, que está à direita de 10: o 10 fica com FB −2 e o filho, −1 (direita-direita).
- **dupla esquerda-direita (LR)**: 20 entra à direita de 10, que está à esquerda de 30: o 30 fica com FB +2 e o filho, −1 (esquerda-direita). Primeiro o 10 gira à esquerda, depois o 30 gira à direita.
- **dupla direita-esquerda (RL)**: 20 entra à esquerda de 30, que está à direita de 10: o 10 fica com FB −2 e o filho, +1 (direita-esquerda). Primeiro o 30 gira à direita, depois o 10 gira à esquerda.
