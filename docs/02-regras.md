# Etapa 2 — Especificação das regras

> Documento de trabalho da Etapa 2 do roteiro (seção 13 do enunciado): regras escritas como
> condições verificáveis. Base para a seção 2 do relatório técnico.

## Fase 1 — O Arquivo Embaralhado

### 1.1. Lote de registros

**Geração.** Os registros são **gerados** por uma rotina com seed (não carregados de arquivo), o que
atende ao RF03 e ao entregável "rotina reproduzível de geração dos dados". Uma segunda rotina
embaralha o vetor usando a mesma seed.

**Tamanhos.**

| Uso | Tamanho | Motivo |
|---|---|---|
| Jogo (o que o jogador vê) | 15 registros | Cabe na tela; o jogador consegue conferir a ordem visualmente. |
| Medição de desempenho | 100, 1.000 e 5.000 | Torna visível a diferença entre O(n²) e O(n log n). Com 15 registros todos os algoritmos levam < 1 ms. |
| Testes | 0, 1 e casos específicos | Exigidos pela seção 15 (vetor vazio, um registro etc.). |

**Valores dos campos.**

| Campo | Valores |
|---|---|
| `id_registro` | `VR-0001`, `VR-0002`… sequencial e único |
| `zona` | 1 a 3 |
| `secao` | 1 a 4 (em cada zona) |
| `opcao` | 1 a 5 |
| `timestamp` | entre 17:00:00 e 19:00:00 (janela da apuração no cenário) |
| `status` | todos começam `PENDENTE` |

**Casos do enigma (seção 5.3 do enunciado).**

- *Mesma zona e seção* (empate que exige o horário como desempate): garantido pelo princípio da casa
  dos pombos — 3 zonas × 4 seções = 12 combinações para 15 registros.
- *Mesmo horário em zonas diferentes*: improvável ao acaso (7.200 segundos possíveis), por isso o
  gerador **força** ao menos um par de registros nessa situação.

### 1.2. Medição de desempenho

- Fica disponível na tela **Resultados** do menu principal, por um botão "Executar medição"; o mesmo
  código pode ser chamado por script para gerar as tabelas do relatório.
- Para cada tamanho (100, 1.000, 5.000), os três algoritmos recebem **cópias do mesmo vetor
  embaralhado** (mesma seed), para a comparação ser justa.
- **Tempo**: cada combinação tamanho × algoritmo é executada **5 vezes**; informa-se a média
  (seção 15.1: registrar o número de repetições).
- **Comparações e movimentações**: contadas uma única vez, pois são determinísticas para a mesma
  entrada (exige pivô determinístico no Quick Sort — a definir).
- O relatório confronta os valores medidos com a previsão teórica (≈ n²/2 comparações no Bubble;
  ≈ n·log₂n no Merge/Quick).

### 1.3. Critérios de ordenação

**Montagem da chave.** O jogador monta a chave de ordenação escolhendo até 3 campos, em ordem
(1º critério obrigatório; 2º e 3º opcionais), e o algoritmo (Bubble, Merge ou Quick).

- Campos disponíveis: `zona`, `secao`, `timestamp`, `opcao`, `id_registro`.
- Sempre em ordem crescente.

**Ordenações sucessivas.** A lista **não** volta ao estado embaralhado entre uma ordenação e
outra: cada ordenação parte do resultado da anterior. O botão **"Reiniciar fase"** restaura o lote
embaralhado original (mesma seed) — ver 1.4.

**Interpretação do enigma (seção 5.3 do enunciado).** A pergunta "qual algoritmo e qual critério
garantem a ordem solicitada?" tem duas respostas válidas, ambas jogáveis:

| Caminho | Como | Algoritmos que garantem a ordem |
|---|---|---|
| Chave composta | Uma ordenação com zona → seção → horário | Bubble, Merge e Quick |
| Passadas sucessivas | Ordenar por horário, depois por seção, depois por zona (do critério menos para o mais importante) | Somente os **estáveis**: Bubble e Merge |

O Quick Sort não é estável e pode desfazer a ordem deixada pela passada anterior. Mesmo quando
acerta por acaso (depende da seed), ele **não garante** a ordem — a ÍRIS comenta isso no feedback.

**Requisitos de implementação decorrentes.**

- Bubble Sort só troca quando o elemento é estritamente maior (preserva estabilidade).
- Merge Sort, em caso de empate, toma primeiro o elemento da metade esquerda (preserva estabilidade).
- O gerador evita **empate total** (mesma zona, seção e horário), para que exista uma única ordem
  correta.

### 1.4. Validação, sucesso e feedback

A validação roda **automaticamente após cada ordenação** e sempre usa a regra da auditoria,
independentemente do critério escolhido pelo jogador.

**Condições verificáveis.**

| # | Condição | Definição |
|---|---|---|
| V1 | Integridade | `len(lista) == len(lote_original)` e `{id_registro da lista} == {id_registro do lote}`, sem repetições. |
| V2 | Ordem da auditoria | Para todo `i` em `0..n-2`: `chave(r[i]) < chave(r[i+1])`, com `chave(r) = (zona, secao, timestamp)`. |

**Sucesso** = V1 e V2 verdadeiras →
- mensagem: "Lote aceito pela auditoria. 15 registros preservados. Selo da Ordem conquistado!";
- todos os registros passam de `PENDENTE` para `CONFERIDO`;
- **Selo da Ordem** concedido (não é perdido se o jogador continuar ordenando depois).

**Falha em V2** → mensagem com o **primeiro** par fora de ordem e o campo responsável.
Ex.: "Lote recusado. Posições 4 e 5: ambos na zona 2, mas a seção 3 aparece antes da seção 1."

**Dica de estabilidade** → quando a última ordenação usou Quick Sort e o par fora de ordem
empatou no campo daquela ordenação: "Esses registros empataram na última ordenação, e o Quick
Sort desfez a ordem anterior. Ele não é estável."

**Sempre exibido** após uma ordenação: lista resultante, algoritmo, número de comparações,
número de movimentações e tempo.

**Regras complementares.**
- Tentativas ilimitadas, sem penalidade.
- Um único botão, **"Reiniciar fase"**: restaura o lote embaralhado original, volta os registros
  para `PENDENTE` e **remove o Selo da Ordem**, se já conquistado (regra geral de reinício —
  ver `01-escopo-e-narrativa.md`, seção 5).

## Fase 2 — A Central de Triagem

### 2.1. Evidências e regras de custódia

A sequência de custódia **não é fixa no código**: ela decorre de regras aplicadas aos atributos
das evidências (seção 6.3 do enunciado). Na leitura digital do jogo, as evidências são **pacotes
de log** da rede de auditoria.

| Evidência | Horário do lacre | Assinatura |
|---|---|---|
| E1 | 17:20 | válida |
| E2 | 17:05 | válida |
| E3 | 17:09 | inválida |
| E4 | 17:12 | válida |
| E5 | 17:26 | inválida |
| E6 | 17:31 | válida |

As evidências chegam na fila de entrada na ordem E1, E2, E3, E4, E5, E6.

**Regras de custódia.**
- **R1** — Só entram na custódia evidências com assinatura válida; as inválidas vão para a
  quarentena.
- **R2** — A custódia segue a ordem crescente do horário do lacre.

Aplicando R1 e R2: válidas = {E1, E2, E4, E6}; em ordem de horário → **E2 → E4 → E1 → E6**,
a sequência pedida pelo enunciado. As mesmas regras serão reaproveitadas na Fase 5, com
evidências derivadas dos registros divergentes.

### 2.2. Estruturas e seu papel

| Estrutura | Tipo | Na história | Papel no jogo |
|---|---|---|---|
| Fila de entrada | Fila (FIFO) | Pacotes de log chegando da rede, na ordem em que foram recuperados | Impõe a ordem de chegada: só a frente pode sair; não é possível pular evidências. |
| Lista de custódia | Lista ligada | Trilha oficial de evidências (produto da fase) | Recebe evidências **sempre no fim**, respeitando R1 e R2. |
| Quarentena | Lista ligada | Depósito de pacotes com assinatura inválida | Evidências inválidas não entram na custódia, mas nunca são apagadas (integridade). |
| Pilha temporária | Pilha (LIFO) | Bancada de espera do analista | Guarda evidências válidas que chegaram antes da sua vez. Só o topo pode sair. |
| Histórico | Pilha (LIFO) | Registro interno do sistema | Não é manipulado diretamente; permite o Desfazer. |

O jogador vê cada evidência como um cartão (identificador, horário do lacre, assinatura) e a fila
inteira, podendo planejar. A ÍRIS apresenta R1 e R2 na abertura da fase.

**Raciocínio esperado** para a evidência na frente da fila:
1. Assinatura inválida → quarentena (R1).
2. Válida, mas ainda falta chegar evidência válida com horário anterior → pilha (espera).
3. Caso contrário → custódia.
Após cada aceitação, verificar se chegou a vez do topo da pilha.

### 2.3. Ações e condições

Cada ação é verificada por uma função que recebe a estrutura e o elemento e retorna aceito/recusado
com mensagem explicativa (seção 6.3 do enunciado). Uma ação recusada **não altera nenhuma
estrutura** (seção 6.4).

| Ação | Condições para ser aceita | Exemplo de recusa |
|---|---|---|
| Aceitar da fila (frente da fila → fim da custódia) | fila não vazia; R1; R2 (horário posterior ao da última evidência da custódia) | "E3 tem assinatura inválida e não pode entrar na custódia." |
| Guardar na pilha (frente da fila → topo da pilha) | fila não vazia | "A fila de entrada está vazia." |
| Aceitar da pilha (topo da pilha → fim da custódia) | pilha não vazia; R1; R2 | "E2 (17:05) não pode entrar: a custódia já termina em E4 (17:12)." |
| Quarentena (frente da fila ou topo da pilha → quarentena) | origem não vazia; assinatura inválida | "E1 tem assinatura válida e não pode ir para a quarentena." |
| Desfazer | histórico não vazio | "Nenhuma ação para desfazer." |

Toda ação aceita (exceto o próprio Desfazer) é empilhada no histórico; Desfazer desempilha a ação
mais recente e reverte seu efeito.

### 2.4. Sucesso e impasse

- **Sucesso**: fila e pilha temporária vazias, e custódia contendo todas as evidências válidas
  (a ordem já é garantida por R2) → **Selo da Custódia**.
- **Impasse**: existe evidência válida ainda não processada (na fila ou na pilha) com horário
  anterior ao da última evidência da custódia. O jogo avisa: "Impasse: E2 (17:05) não poderá mais
  entrar na custódia. Use Desfazer ou Reinicie a fase."

**Exemplo de solução** (deduzida pelas regras, não codificada): E1 → pilha; E2 → custódia;
E3 → quarentena; E4 → custódia; E1 (pilha) → custódia; E5 → quarentena; E6 → custódia.

**Limitação conhecida**: com a ordem de chegada e a custódia fixadas pelo enunciado, a solução
ideal usa a pilha temporária para uma única evidência (E1). O comportamento LIFO aparece nos
erros do jogador (impasse) e no Desfazer.

### 2.5. Uso da lista ligada

No jogo: inserção no fim (aceitar), remoção do fim (desfazer uma aceitação), busca (verificar se
a evidência já está na custódia) e percurso (exibição). A implementação terá todas as operações
(início, meio e fim), testadas conforme a seção 15. A escolha entre lista simplesmente ou
duplamente ligada será feita na Etapa 3.
