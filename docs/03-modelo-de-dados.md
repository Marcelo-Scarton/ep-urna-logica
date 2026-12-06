# Etapa 3 — Modelo de dados

> Documento de trabalho da Etapa 3 do roteiro (seção 13 do enunciado): estruturas de Registro,
> Evidência, Estado, Vértice, Aresta e Resultado, e como se relacionam.
> Base para a seção 3 do relatório técnico ("Modelagem dos dados, do grafo e dos estados").

## 1. Registro

Representa um registro de votação fictício. Implementado como `@dataclass`: os campos de dados são
fixos após a criação; apenas `status` e `motivo` mudam (na conferência da auditoria).

| Campo | Tipo | Exemplo | Validação na criação |
|---|---|---|---|
| `id_registro` | `str` | `"VR-0042"` | Formato `VR-` + 4 dígitos |
| `zona` | `int` | `2` | Inteiro positivo |
| `secao` | `int` | `3` | Inteiro positivo |
| `opcao` | `int` | `4` | Inteiro (faixa 1–5 **não** é verificada aqui) |
| `timestamp` | `int` (segundos desde 00:00) | `65530` → exibido `18:12:10` | 0 a 86 399 |
| `status` | `Status` (Enum) | `Status.PENDENTE` | `PENDENTE`, `CONFERIDO` ou `DIVERGENTE` |
| `motivo` | `Motivo` (Enum) ou `None` | `Motivo.OPCAO_INEXISTENTE` | Preenchido somente quando `status = DIVERGENTE` |

**Decisões.**

1. **Horário como inteiro em segundos**: mais simples de gerar (sorteio entre 61 200 e 68 400,
   isto é, 17:00:00–19:00:00), de comparar (uma comparação de inteiros) e de contar nas métricas
   de ordenação. A interface sempre exibe `HH:MM:SS`.
2. **Validação em dois níveis**:
   - *Criação*: apenas o **formato** (tipos, padrão do ID, horário possível). Registro malformado
     é rejeitado com erro.
   - *Conferência da auditoria*: as **regras do domínio** (opção fora de 1–5, ID duplicado no
     lote). O registro existe e é marcado `DIVERGENTE`. Necessário para a Fase 5, em que um
     registro com `opcao = 7` precisa existir no lote para ser detectado.
3. **Campo extra `motivo`** (permitido pela seção 5.1, com justificativa): registra por que o
   registro é divergente (`ID_DUPLICADO` ou `OPCAO_INEXISTENTE`). Usado pela triagem da Fase 5
   (define a assinatura da evidência) e pelo relatório (divergências por tipo).
4. **Vetor = `list` do Python**: array dinâmico com acesso indexado O(1), atendendo à exigência
   de "vetor/array ou estrutura equivalente de acesso indexado" (seção 5.2). A proibição de
   bibliotecas prontas (seção 6.2) se refere a fila, pilha e lista ligada, que são
   implementações próprias.

**Identificadores duplicados** (seção 15: "deve rejeitar ou tratar"):
- Fases 1 a 4: o gerador nunca cria duplicados; uma carga com duplicado é **rejeitada** com erro.
- Fase 5: o duplicado é **tratado** — marcado `DIVERGENTE` com motivo `ID_DUPLICADO`.

## 2. Evidência

Usada na Fase 2 (evidências fixas E1–E6 do enunciado) e na Fase 5 (geradas a partir dos registros
divergentes). Implementada como `@dataclass(frozen=True)`.

| Campo | Tipo | Fase 2 (exemplo) | Fase 5 (exemplo) |
|---|---|---|---|
| `id_evidencia` | `str` | `"E1"` | `"E1"`, `"E2"`… numeradas na ordem de criação |
| `horario_lacre` | `int` (segundos) | `62400` → `17:20:00` | `timestamp` do registro de origem |
| `assinatura_valida` | `bool` | `True` | `True` se motivo = opção inexistente; `False` se ID duplicado |
| `id_registro` | `str` ou `None` | `None` | `"VR-0042"` (registro de origem) |
| `secao` | `int` ou `None` | `None` | seção do registro de origem (define os laudos exigidos no mapa) |

**Decisões.**

1. **Uma classe para as duas fases**: as regras R1 e R2 usam apenas `assinatura_valida` e
   `horario_lacre`, de modo que as mesmas funções de validação servem às Fases 2 e 5.
2. **Identificador próprio**: na Fase 5, registros duplicados compartilham o `id_registro`; cada
   evidência tem seu próprio `id_evidencia`. Exibição: "E3 (VR-0042)".
3. **Imutável**: a evidência não muda; o que muda é a estrutura que a contém (fila, pilha,
   custódia, quarentena).
4. **Ligação ao registro pelo ID**, não por referência ao objeto, mantendo as estruturas
   independentes e fáceis de testar.

## 3. Vértice, Aresta e Grafo

### 3.1. Vértice

| Campo | Tipo | Exemplo | Uso |
|---|---|---|---|
| `id` | `str` | `"D"`, `"S3"` | Identificador curto (chaves, caminhos) |
| `nome` | `str` | `"Unidade Leste"` | Exibição |
| `pista` | `str` ou `None` | `"autenticacao"`, `"laudo_3"` | Pista coletada ao entrar no vértice |
| `exige` | `frozenset[str]` | `{"autenticacao"}` | Pistas necessárias para entrar (a "porta"); vazio se não há porta |

Na Fase 5, o `exige` do Centro de Validação é definido ao montar o cenário, conforme as seções
com evidência na custódia (ex.: `{"laudo_1", "laudo_3"}`).

### 3.2. Aresta

| Campo | Tipo | Exemplo |
|---|---|---|
| `origem` | `str` | `"H"` |
| `destino` | `str` | `"D"` |
| `custo` | `int` | `1` (sempre; guardado para permitir custo variável no futuro) |

Grafo **não dirigido**: cada canal é armazenado nos dois sentidos.

### 3.3. Grafo — representação

**Lista de adjacência** (seção 7.2 exige explicar a escolha):

| | Lista de adjacência | Matriz de adjacência |
|---|---|---|
| Memória | O(V + E) | O(V²) |
| Percorrer vizinhos de um vértice | O(grau) | O(V) |
| BFS/DFS completas | O(V + E) | O(V²) |
| Testar existência da aresta u–v | O(grau) | O(1) |

Os grafos do jogo são **esparsos** (cenário 1: 10 de 28 arestas possíveis; cenário 2: 16 de 66),
e a operação mais frequente de BFS/DFS é percorrer vizinhos. O teste de aresta em O(1) da matriz
só seria usado na verificação M1, com grau máximo 4 — diferença desprezível.

**Decisões.**

1. **Vizinhos em ordem alfabética**: torna a ordem de visita de BFS/DFS reproduzível e permite os
   testes com "ordem de visita conhecida" (seção 15).
2. **Validações ao montar o grafo** (também casos de teste da seção 15): aresta para vértice
   inexistente, laço e aresta repetida ("vizinhos repetidos") geram erro. Vértice isolado e
   destino inalcançável são permitidos; os testes verificam que a busca responde "sem rota".
3. **Dois níveis de grafo** (seção 7.2):
   - **Mapa**: grafo **explícito**, armazenado na lista de adjacência.
   - **Espaço de estados**: grafo **implícito** — os estados sucessores são gerados sob demanda a
     partir do mapa e das regras. É sobre ele que BFS e DFS buscam.

## 4. Estado e chave de estado

### 4.1. Estado

| Campo | Tipo | Exemplo |
|---|---|---|
| `posicao` | `str` | `"H"` |
| `pistas` | `frozenset[str]` | `{"autenticacao"}` |
| `creditos` | `int` | `2` |
| `portas_liberadas` | calculado (não armazenado) | `{"F"}` — vértices cujo `exige` ⊆ `pistas` |

- **Imutável** (`@dataclass(frozen=True)`): cada movimento cria um novo estado. O Desfazer da
  Fase 3 empilha os estados anteriores; desfazer = voltar ao estado do topo.
- **Estado inicial**: `(A, {}, créditos iniciais)`.
- **Teste de objetivo**: `posicao == destino` (a porta do destino já impede a entrada sem as
  pistas exigidas).

### 4.2. Função de sucessores

```
RegrasDeMovimento(grafo).mover(estado, destino)   → Movimento (aceito/recusado, regra, novo estado)
RegrasDeMovimento(grafo).sucessores(estado)       → lista de (destino, novo_estado)
RegrasDeMovimento(grafo).percorrer(estado, rota)  → estado final e o primeiro movimento recusado
```

Implementado na Etapa 7 como a classe `RegrasDeMovimento` (`src/urna/core/estado.py`):
`sucessores` e `percorrer` chamam `mover`, que é o único lugar onde M1–M3 são verificadas.

Para cada vizinho da posição atual (ordem alfabética), aplica as verificações M1–M3; se o
movimento for válido, gera o novo estado (posição = vizinho, créditos − custo, pistas ∪ pista do
vizinho). É a **única** implementação das regras de movimento, usada pelo modo manual (Fase 3),
pela DFS de impasse, pela exploração da ÍRIS (Fase 4), pelo solver e pela validação da rota
(Fase 5) — atendendo à Etapa 11 do roteiro: o solver usa os mesmos estados e regras do modo
manual.

### 4.3. Chave de estado (AVL)

```
chave = (posicao, tupla das pistas em ordem alfabética, creditos)
ex.:    ("H", ("autenticacao",), 2)
```

- **Comparável**: tuplas são comparadas componente a componente (posição, pistas, créditos).
- **Tupla, não texto**: em texto, a comparação é caractere a caractere (`"10" < "2"`); no
  cenário 2 os créditos podem passar de 9 e a ordem da árvore ficaria errada.
- **Canônica** (Etapa 9 do roteiro): o `frozenset` não tem ordem; ordenar as pistas garante que
  `{"aut", "seq"}` e `{"seq", "aut"}` gerem a mesma chave.
- **Fase 4**: a chave é montada apenas com os componentes escolhidos pelo jogador
  (ex.: `("H",)`), o que permite as colisões aparecerem.

**Cofre de estados** (Etapa 9, `src/urna/core/cofre.py`): a classe `CofreDeEstados` envolve a AVL
e classifica cada registro como **novo**, **repetido** (chave existente, mesmo estado) ou
**colisão** (chave existente, estado diferente). BFS e DFS usam o cofre como controle de
visitados — nenhum `set` do Python —, e o resultado da busca expõe altura da AVL, rotações,
repetidos e colisões. `ProblemaDoMapa` recebe os componentes da chave (padrão: chave completa).

## 5. Resultados

### 5.1. Resultado de ação

| Campo | Tipo | Exemplo |
|---|---|---|
| `ok` | `bool` | `False` |
| `mensagem` | `str` | `"E2 (17:05) não pode entrar: a custódia já termina em E4 (17:12)."` |

Formato único para todas as validações do jogo (V1–V2, ações da triagem, M1–M3, calibração e
consulta ao cofre, C1–C6), atendendo à seção 6.3 ("retornando verdadeiro/falso ou uma mensagem
explicativa").

### 5.2. Resultado de ordenação

| Campo | Tipo | Exemplo |
|---|---|---|
| `algoritmo` | `str` | `"merge"` |
| `criterio` | `tuple[str, ...]` | `("zona", "secao", "timestamp")` |
| `lista` | `list` | itens ordenados |
| `comparacoes` | `int` | `42` |
| `movimentacoes` | `int` | `58` |
| `tempo_ms` | `float` | `0.31` |

A medição de desempenho agrega vários resultados: tamanho, algoritmo, tempo médio/mínimo/máximo
das 5 repetições, comparações e movimentações.

### 5.3. Resultado de busca

Implementado na Etapa 8 como `ResultadoExploracao` (`src/urna/core/busca.py`; o nome evita
confusão com o resultado da busca na AVL). Além dos campos abaixo, registra `ordem_visita` (RF07).
`custo`, `estados_explorados` e `acoes` são calculados. Os campos da AVL entram na Etapa 9.

| Campo | Tipo | Exemplo |
|---|---|---|
| `algoritmo` | `str` | `"bfs"` |
| `cenario` | `str` | `"cenario_1"` |
| `encontrou` | `bool` | `True` |
| `caminho` | `list` de (ação, estado) | da partida ao destino |
| `custo` | `int` | `5` |
| `estados_explorados` | `int` | `37` |
| `max_fronteira` | `int` | tamanho máximo da fila (BFS) ou profundidade máxima da recursão (DFS) |
| `tempo_ms` | `float` | `1.8` |
| `altura_avl`, `rotacoes` | `int` | `6`, `29` |
| `arvore` | árvore de busca | (estado, pai, ação) de cada nó explorado |
| `colisoes`, `repetidos` | `int` | usados na Fase 4 |

### 5.4. Ordenações genéricas

As três ordenações recebem a lista e uma **função de chave**, de modo que o mesmo código ordena
registros (Fase 1), evidências e resultados de busca (relatório da Fase 5, seção 9.3):

```
merge_sort(lista, chave=lambda r: (r.zona, r.secao, r.timestamp))
merge_sort(resultados, chave=lambda r: r.estados_explorados)
```

## 6. Estruturas de dados próprias

### 6.1. Fila e pilha

Implementadas com **nós encadeados** próprios (não com `list` do Python por dentro), atendendo à
exigência de implementação própria (seção 6.2). `list.pop(0)` custaria O(n) na fila.

| Estrutura | Organização | Operações (todas O(1)) |
|---|---|---|
| Fila | Ponteiros para início (saída) e fim (entrada) | enqueue, dequeue, peek, is_empty |
| Pilha | Ponteiro para o topo; cada nó aponta para o de baixo | push, pop, peek, is_empty |

Operações (nomes da seção 6.2 do enunciado): `push`/`pop`/`peek`/`is_empty` (pilha) e
`enqueue`/`dequeue`/`peek` (front)/`is_empty` (fila). Ambas registram `tamanho_maximo`
(métrica da seção 15.1: tamanho máximo da fila/pilha durante a busca).

**Estrutura vazia** (seção 6.4): `pop`, `dequeue` e `peek` em estrutura vazia lançam
`EstruturaVaziaError`, uma exceção **prevista e documentada** (não uma falha inesperada). As
estruturas permanecem genéricas — usadas também por BFS/DFS, onde devolver uma mensagem não faria
sentido —, e a camada de jogo verifica `is_empty()` antes de remover, transformando o caso em
resultado de ação com `ok = False` e mensagem ao jogador.

### 6.2. Lista ligada — duplamente ligada

A operação decisiva no jogo é o Desfazer da custódia (remoção do **fim**):

| Operação | Simplesmente ligada (com ponteiro de fim) | Duplamente ligada |
|---|---|---|
| Inserir no início / fim | O(1) / O(1) | O(1) / O(1) |
| Remover do fim | O(n) (precisa achar o penúltimo) | O(1) |
| Remover do meio (dado o nó) | O(n) | O(1) |
| Memória por nó | 1 ponteiro | 2 ponteiros |

Escolha: **duplamente ligada**, com ponteiros de início e fim e contador de tamanho (O(1)). O
ponteiro extra por nó é irrelevante com poucas evidências. Operações implementadas e testadas
(seção 15): inserir no início/meio/fim, remover do início/meio/fim, buscar, percorrer e consultar
início/fim.

### 6.3. Árvore AVL (cofre de estados)

**Nó.**

| Campo | Tipo | Uso |
|---|---|---|
| `chave` | `tuple` | Chave do estado (ordenação da árvore) |
| `valor` | `Estado` | Estado completo — distingue repetido × colisão (Fase 4) |
| `esquerda`, `direita` | nó ou `None` | Filhos |
| `altura` | `int` | Armazenada no nó: fator de balanceamento em O(1) |

Convenções: folha tem altura 1; filho vazio tem altura 0;
`FB = altura(esquerda) − altura(direita)`; balanceada se FB ∈ {−1, 0, +1} em todos os nós.

**Busca** (iterativa): retorna o valor encontrado (ou "não encontrado") e o **caminho percorrido**,
usado na visualização da Fase 4.

**Inserção** (recursiva): inserção de árvore de busca; na volta da recursão, atualiza alturas e
corrige desequilíbrios:

| Caso | Situação | Correção |
|---|---|---|
| LL | FB = +2, desequilíbrio à esquerda do filho esquerdo | Rotação simples à direita |
| RR | FB = −2, desequilíbrio à direita do filho direito | Rotação simples à esquerda |
| LR | FB = +2, desequilíbrio à direita do filho esquerdo | Rotação dupla: esquerda no filho, direita no nó |
| RL | FB = −2, desequilíbrio à esquerda do filho direito | Rotação dupla: direita no filho, esquerda no nó |

**Chave existente**: não insere; retorna o valor já guardado. Quem chamou compara os estados para
classificar *repetido* (iguais) ou *colisão* (diferentes).

**Instrumentação** (seções 8.1, 8.3 e 15.1): contadores de rotações por tipo, altura da árvore e
registro de eventos — cada rotação com tipo, nó envolvido e cópia da árvore antes e depois
(visualização da Fase 4 e desenhos do relatório). O registro de eventos é **opcional**
(desligado por padrão), pois copiar subárvores tem custo e o solver não precisa dele; os
contadores funcionam sempre. A inserção informa se a chave já existia e, nesse caso, devolve o
valor guardado.

**Fora do escopo**: remoção (não exigida; o jogo nunca remove estados do cofre). Registrar como
limitação no relatório.

**Complexidade**: altura máxima ≈ 1,44·log₂(n); busca e inserção percorrem um único caminho
raiz–folha e cada rotação custa O(1) → **O(log n)**.

## 7. Ordenações

1. **Quick Sort**: pivô = **elemento do meio**, partição de **Hoare** e recursão sempre sobre a
   **parte menor** (a maior é tratada em laço).
   - Pivô no primeiro/último elemento degrada para O(n²) com entrada já ordenada ou invertida
     (casos de teste obrigatórios) e leva a recursão de profundidade n — com 2 000 registros
     ultrapassaria o limite de recursão do Python (~1 000).
   - A partição de Lomuto degrada para O(n²) com muitas chaves iguais (ex.: ordenar só por
     `zona`, com 3 valores distintos); a de Hoare distribui bem os iguais.
   - Recursão na parte menor garante profundidade O(log n).
   - Pivô determinístico → comparações e movimentações reproduzíveis para a mesma entrada.
4. **Chave pré-calculada** (Etapa 6): `Ordenador.ordenar` calcula a chave de cada elemento uma
   única vez e os algoritmos ordenam pares `(chave, elemento)`. Comparações e movimentações não
   mudam; o tempo do Bubble com 5 000 registros caiu de ~18 s para ~4 s.
2. **Bubble Sort** com **parada antecipada**: se uma passada não faz trocas, encerra. Entrada já
   ordenada custa O(n). Troca somente quando estritamente maior (estável).
3. **Merge Sort** top-down recursivo; em empate, toma primeiro o elemento da metade esquerda
   (estável).

**Métricas — definição comum aos três algoritmos.**
- **Comparação**: cada comparação entre as chaves de dois elementos.
- **Movimentação**: cada escrita de um elemento em uma posição do vetor ordenado. Uma troca
  (Bubble, Quick) conta 2; cada cópia de volta ao vetor (Merge) conta 1.

## 8. Como os dados se relacionam

```mermaid
flowchart TD
    subgraph F1["Fase 1 — Arquivo Embaralhado"]
        GER["Gerador (seed)"] --> LOTE["Lote: list[Registro]"]
        LOTE -->|"Bubble / Merge / Quick<br/>(função de chave)"| ORD["Lote ordenado"]
        ORD -->|"V1, V2"| CONF["Registros CONFERIDO"]
    end

    subgraph F2["Fase 2 — Central de Triagem"]
        EV["Evidência"] --> FILA["Fila de entrada"]
        FILA --> PT["Pilha temporária"]
        FILA --> CUST["Custódia: lista duplamente ligada"]
        PT --> CUST
        FILA --> QUAR["Quarentena: lista duplamente ligada"]
        PT --> QUAR
        HIST2["Pilha de histórico (ações)"] -.->|Desfazer| CUST
    end

    subgraph F34["Fases 3 e 4 — Mapa e Cofre"]
        GRAFO["Grafo: Vértice + Aresta<br/>(lista de adjacência)"] --> SUC["sucessores(estado, grafo)<br/>regras M1–M3"]
        EST["Estado (posição, pistas, créditos)"] --> SUC
        SUC --> EST
        EST -->|"chave canônica"| AVL["AVL: chave → Estado"]
        HIST3["Pilha de histórico (estados)"] -.->|Desfazer| EST
    end

    subgraph F5["Fase 5 — Auditoria Final"]
        DIV["Registros DIVERGENTE"] --> EV5["Evidências"]
        EV5 -->|"triagem (R1, R2)"| CUST5["Custódia"]
        CUST5 -->|"seções → laudos exigidos"| VF["Vértice F.exige"]
        BFS["BFS (fila própria)"] --> RB["Resultado de busca"]
        DFS["DFS (recursiva)"] --> RB
        RB -->|"Merge Sort"| REL["Relatório C1–C6"]
    end

    ORD -.->|"conferência (Fase 5)"| DIV
    SUC --> BFS
    SUC --> DFS
    AVL --> BFS
    AVL --> DFS
```

**Leitura do diagrama.**
- **Registro → Evidência**: na Fase 5, cada registro divergente gera uma evidência (ligada pelo
  `id_registro`).
- **Evidência → estruturas lineares**: a evidência é imutável; seu "lugar" é a estrutura que a
  contém (fila, pilha temporária, custódia ou quarentena).
- **Custódia → Grafo**: as seções das evidências na custódia definem os laudos exigidos para
  entrar no Centro de Validação (Fase 5).
- **Estado ↔ sucessores**: a função de sucessores é o único ponto onde as regras de movimento
  são aplicadas; manual, ÍRIS e solver passam por ela.
- **Estado → AVL**: o cofre guarda chave canônica → estado completo; BFS e DFS consultam-no para
  não expandir estados repetidos.
- **Pilhas de histórico**: Fase 2 empilha ações (para reverter movimentações); Fase 3 empilha
  estados (desfazer = voltar ao estado anterior).
- **Resultados → Relatório**: resultados de busca são ordenados com o Merge Sort próprio
  (seção 9.3).
