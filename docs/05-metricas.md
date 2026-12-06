# Métricas de desempenho (seção 15.1)

Gerado por `uv run python scripts/gerar_metricas.py 42` em 06/12/2026.

- **Ambiente**: Python 3.12.16 · Darwin 24.6.0 · x86_64 · i386
- **Seed**: 42. Contagens são determinísticas para a seed; tempos variam entre execuções.
- **Repetições**: 5 por tamanho nas ordenações; 5 por
  cenário nas buscas (tempo = média). Não comparar tempos de máquinas diferentes.

## 1. Ordenação — lote aleatório

Chave composta (zona, seção, horário). Os três algoritmos recebem o mesmo vetor embaralhado.
Previsão: n(n−1)/2 comparações no Bubble (pior caso); n·log₂n nos demais (ordem de grandeza).

| n | algoritmo | média (ms) | mín. | máx. | comparações | previsão | movimentações |
|---|---|---|---|---|---|---|---|
| 100 | bubble | 0.93 | 0.92 | 0.98 | 4884 | 4950 | 4496 |
| 100 | merge | 0.23 | 0.22 | 0.24 | 544 | 664 | 672 |
| 100 | quick | 0.18 | 0.17 | 0.25 | 997 | 664 | 308 |
| 500 | bubble | 25.13 | 24.53 | 26.24 | 124155 | 124750 | 123400 |
| 500 | merge | 1.54 | 1.49 | 1.65 | 3864 | 4483 | 4488 |
| 500 | quick | 1.28 | 1.24 | 1.35 | 7420 | 4483 | 2028 |
| 2000 | bubble | 533.20 | 442.65 | 634.62 | 1998829 | 1999000 | 2049744 |
| 2000 | merge | 7.67 | 7.56 | 7.89 | 19392 | 21932 | 21952 |
| 2000 | quick | 6.23 | 5.99 | 6.58 | 33103 | 21932 | 10152 |

## 2. Ordenação — efeito da entrada (n = 2000)

| entrada | algoritmo | comparações | movimentações | tempo (ms) |
|---|---|---|---|---|
| aleatória | bubble | 1998829 | 2049744 | 490.08 |
| aleatória | merge | 19392 | 21952 | 7.91 |
| aleatória | quick | 33103 | 10152 | 6.14 |
| já ordenada | bubble | 1999 | 0 | 0.31 |
| já ordenada | merge | 10864 | 21952 | 5.94 |
| já ordenada | quick | 23951 | 0 | 3.80 |
| invertida | bubble | 1999000 | 3998000 | 564.65 |
| invertida | merge | 11088 | 21952 | 6.17 |
| invertida | quick | 23952 | 2000 | 4.11 |

## 3. Buscas — BFS × DFS por cenário

Cenário 1: mapa da Fase 3. Cenários 2a/2b/2c: mapa da Fase 5 exigindo 1, 2 e 4 laudos
(créditos = custo mínimo + 2). "Estados alcançáveis" conta todo o espaço de estados com esses
créditos; "expandidos" é quantos a busca examinou até parar; o limite da altura AVL é
1,44·log₂(n + 2).

| cenário | créditos | estados alcançáveis | busca | caminho | custo | expandidos | no cofre | máx. fronteira | tempo médio (ms) | altura AVL (limite) | rotações | repetidos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 6 | 70 | BFS | A → B → H → D → H → F | 5 | 45 | 67 | 23 | 2.02 | 7 (≤ 8.8) | 29 | 55 |
| 1 | 6 | 70 | DFS | A → B → C → H → D → H → F | 6 | 48 | 48 | 6 | 1.33 | 7 (≤ 8.1) | 24 | 32 |
| 2a | 8 | 204 | BFS | A → RO → H → RL → S2 → RL → F | 6 | 80 | 127 | 48 | 3.41 | 8 (≤ 10.1) | 51 | 98 |
| 2a | 8 | 204 | DFS | A → B → A → RO → H → RL → S2 → RL → F | 8 | 62 | 62 | 8 | 1.65 | 7 (≤ 8.6) | 24 | 43 |
| 2b | 10 | 343 | BFS | A → B → S3 → RO → S1 → RN → H → RL → F | 8 | 174 | 254 | 81 | 7.85 | 9 (≤ 11.5) | 106 | 242 |
| 2b | 10 | 343 | DFS | A → B → A → B → S3 → RO → S1 → RN → H → RL → F | 10 | 110 | 110 | 10 | 3.62 | 8 (≤ 9.8) | 43 | 94 |
| 2c | 12 | 482 | BFS | A → B → S3 → RO → S1 → RN → S2 → RL → S4 → RL → F | 10 | 330 | 414 | 92 | 16.02 | 10 (≤ 12.5) | 180 | 527 |
| 2c | 12 | 482 | DFS | A → B → A → B → S3 → RO → S1 → RN → S2 → RL → S4 → RL → F | 12 | 229 | 229 | 12 | 8.99 | 9 (≤ 11.3) | 91 | 255 |

## 4. Fase 4 — efeito da chave de estado (BFS no mapa da Fase 3)

| chave | rota | custo | no cofre | repetidos | colisões | altura | rotações |
|---|---|---|---|---|---|---|---|
| posicao | não | — | 7 | 1 | 10 | 4 | 3 |
| posicao + creditos | não | — | 36 | 29 | 10 | 6 | 17 |
| posicao + pistas | sim | 5 | 20 | 2 | 21 | 5 | 7 |
| posicao + pistas + creditos | sim | 5 | 67 | 55 | 0 | 7 | 29 |
| posicao + pistas + creditos + portas | sim | 5 | 67 | 55 | 0 | 7 | 29 |
