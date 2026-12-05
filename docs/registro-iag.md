# Registro de uso de IAG

> Exigido pela seção 14.4 do enunciado (mínimo de 5 interações relevantes) e pelo RF12.
> Cada linha registra o que foi pedido, o que foi aproveitado, o que foi alterado por mim e como validei.

| # | Ferramenta e data | Objetivo do prompt | Trecho/ideia aproveitada | Alterações feitas por mim | Como foi validado |
|---|---|---|---|---|---|
| 1 | Claude Code (Opus 5.5), 05/12/2026 | Ler o enunciado e resumir requisitos e fases | Resumo das 5 fases, requisitos gerais e pontos de atenção (ex.: "Arquivo Oeste" × "Unidade Oeste") | — | Conferência com o PDF original |
| 2 | Claude Code (Opus 5.5), 05/12/2026 | Avaliar stack web (FastAPI + FastHTML) e hospedagem | Usar apenas FastHTML; separar `core/`/`game/` de `web/`; GitHub Pages não executa Python | Provedor de hospedagem adiado | Documentação dos frameworks; requisito da seção 12 |
| 3 | Claude Code (Opus 5.5), 05/12/2026 | Definir narrativa, guia e representação das opções | Guia ÍRIS, antagonista técnico, tom didático | Opções como inteiros 1–5 (em vez de códigos/nomes), sem zeros à esquerda, sem voto em branco; IA alertou que números de 3 dígitos coincidem com números reais de senadores | Conferência com o enunciado (seção 5.1 não fixa a quantidade de opções) |
| 4 | Claude Code (Opus 5.5), 05/12/2026 | Definir regras gerais do jogo (progressão, desfazer, energia, seed) e recorte de escopo | Solver como opção do menu (RF01); pilha de histórico guardando estados para desfazer; leitura digital do mapa (rede de auditoria); energia como "créditos de acesso"; aresta com atributo de custo | Desfazer restrito às Fases 2 e 3 (IA sugeria herdar na Fase 5); custo fixo 1 (IA recomendava variável); sem bônus | Conferência com as seções 3, 7.2–7.5, 9.1 e 15 do enunciado (custo unitário permitido; teste de "energia insuficiente" continua possível) |
