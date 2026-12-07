# Métricas de desempenho (seção 15.1)

Gerado por `uv run python scripts/gerar_metricas.py 42` em 07/12/2026.

- **Ambiente**: Python 3.12.16 · Darwin 24.6.0 · x86_64 · i386
- **Seed**: 42. Contagens são determinísticas para a seed; tempos variam entre execuções.
- **Repetições**: 5 por tamanho nas ordenações; 5 por
  cenário nas buscas (tempo = média). Não comparar tempos de máquinas diferentes.

## 1. Ordenação — lote aleatório

Chave composta (zona, seção, horário). Os três algoritmos recebem o mesmo vetor embaralhado.
Previsão: n(n−1)/2 comparações no Bubble (pior caso); n·log₂n nos demais (ordem de grandeza).

| n | algoritmo | média (ms) | mín. | máx. | comparações | previsão | movimentações |
|---|---|---|---|---|---|---|---|
| 100 | bubble | 1.14 | 1.11 | 1.23 | 4884 | 4950 | 4496 |
| 100 | merge | 0.27 | 0.27 | 0.29 | 544 | 664 | 672 |
| 100 | quick | 0.20 | 0.20 | 0.22 | 997 | 664 | 308 |
| 500 | bubble | 26.25 | 25.56 | 26.83 | 124155 | 124750 | 123400 |
| 500 | merge | 1.59 | 1.52 | 1.78 | 3864 | 4483 | 4488 |
| 500 | quick | 1.31 | 1.27 | 1.39 | 7420 | 4483 | 2028 |
| 2000 | bubble | 473.80 | 455.46 | 498.17 | 1998829 | 1999000 | 2049744 |
| 2000 | merge | 7.99 | 7.76 | 8.26 | 19392 | 21932 | 21952 |
| 2000 | quick | 5.98 | 5.85 | 6.10 | 33103 | 21932 | 10152 |

## 2. Ordenação — efeito da entrada (n = 2000)

| entrada | algoritmo | comparações | movimentações | tempo (ms) |
|---|---|---|---|---|
| aleatória | bubble | 1998829 | 2049744 | 537.06 |
| aleatória | merge | 19392 | 21952 | 8.07 |
| aleatória | quick | 33103 | 10152 | 6.20 |
| já ordenada | bubble | 1999 | 0 | 0.31 |
| já ordenada | merge | 10864 | 21952 | 5.83 |
| já ordenada | quick | 23951 | 0 | 3.89 |
| invertida | bubble | 1999000 | 3998000 | 569.89 |
| invertida | merge | 11088 | 21952 | 6.14 |
| invertida | quick | 23952 | 2000 | 4.95 |

## 3. Buscas — BFS × DFS × A* por cenário

Cenário 1: mapa da Fase 3. Cenários 2a/2b/2c: mapa da Fase 5 exigindo 1, 2 e 4 laudos
(créditos = custo mínimo + 2). "Estados alcançáveis" conta todo o espaço de estados com esses
créditos; "expandidos" é quantos a busca examinou até parar; o limite da altura AVL é
1,44·log₂(n + 2). O A* (bônus) usa a estimativa de canais até o destino passando pelos laudos
pendentes; a máx. fronteira dele é o tamanho da fila de prioridade.

| cenário | créditos | estados alcançáveis | busca | caminho | custo | expandidos | no cofre | máx. fronteira | tempo médio (ms) | altura AVL (limite) | rotações | repetidos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 6 | 70 | BFS | A → B → H → D → H → F | 5 | 45 | 67 | 23 | 2.01 | 7 (≤ 8.8) | 29 | 55 |
| 1 | 6 | 70 | DFS | A → B → C → H → D → H → F | 6 | 48 | 48 | 6 | 1.46 | 7 (≤ 8.1) | 24 | 32 |
| 1 | 6 | 70 | A* | A → B → H → D → H → F | 5 | 7 | 16 | 10 | 1.14 | 5 (≤ 6.0) | 4 | 2 |
| 2a | 8 | 204 | BFS | A → RO → H → RL → S2 → RL → F | 6 | 80 | 127 | 48 | 3.42 | 8 (≤ 10.1) | 51 | 98 |
| 2a | 8 | 204 | DFS | A → B → A → RO → H → RL → S2 → RL → F | 8 | 62 | 62 | 8 | 1.70 | 7 (≤ 8.6) | 24 | 43 |
| 2a | 8 | 204 | A* | A → RO → H → RL → S2 → RL → F | 6 | 12 | 31 | 20 | 2.47 | 6 (≤ 7.3) | 13 | 3 |
| 2b | 10 | 343 | BFS | A → B → S3 → RO → S1 → RN → H → RL → F | 8 | 174 | 254 | 81 | 8.04 | 9 (≤ 11.5) | 106 | 242 |
| 2b | 10 | 343 | DFS | A → B → A → B → S3 → RO → S1 → RN → H → RL → F | 10 | 110 | 110 | 10 | 3.37 | 8 (≤ 9.8) | 43 | 94 |
| 2b | 10 | 343 | A* | A → RO → S1 → RO → S3 → RO → H → RL → F | 8 | 22 | 55 | 34 | 3.12 | 7 (≤ 8.4) | 23 | 12 |
| 2c | 12 | 482 | BFS | A → B → S3 → RO → S1 → RN → S2 → RL → S4 → RL → F | 10 | 330 | 414 | 92 | 16.05 | 10 (≤ 12.5) | 180 | 527 |
| 2c | 12 | 482 | DFS | A → B → A → B → S3 → RO → S1 → RN → S2 → RL → S4 → RL → F | 12 | 229 | 229 | 12 | 7.92 | 9 (≤ 11.3) | 91 | 255 |
| 2c | 12 | 482 | A* | A → RO → S1 → RO → S3 → RS → S4 → RL → S2 → RL → F | 10 | 45 | 88 | 44 | 5.02 | 8 (≤ 9.3) | 42 | 44 |

## 4. Fase 4 — efeito da chave de estado (BFS no mapa da Fase 3)

| chave | rota | custo | no cofre | repetidos | colisões | altura | rotações |
|---|---|---|---|---|---|---|---|
| posicao | não | — | 7 | 1 | 10 | 4 | 3 |
| posicao + creditos | não | — | 36 | 29 | 10 | 6 | 17 |
| posicao + pistas | sim | 5 | 20 | 2 | 21 | 5 | 7 |
| posicao + pistas + creditos | sim | 5 | 67 | 55 | 0 | 7 | 29 |
| posicao + pistas + creditos + portas | sim | 5 | 67 | 55 | 0 | 7 | 29 |
