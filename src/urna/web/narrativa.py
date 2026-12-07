"""Falas da ÍRIS e textos de regras (docs/01-escopo-e-narrativa.md, seção 3).

A narrativa explica as regras: cada abertura de fase diz o que precisa ser feito e o que o jogo
vai verificar, sem entregar a solução.
"""

INTRODUCAO = (
    "Na noite da apuração simulada de Verídia, uma falha de sincronização embaralhou os registros, "
    "derrubou conexões da rede de auditoria e fragmentou a trilha de processamento. Como Analista de "
    "Integridade de Dados, você vai reconstruir essa trilha com estruturas de dados e algoritmos, "
    "recuperar os cinco selos de auditoria e abrir o Cofre de Verificação."
)

ABERTURA_DO_JOGO = [
    "Olá, Analista. Eu sou a ÍRIS, sistema de apoio da Comissão Independente de Verificação.",
    "Esta noite, durante a apuração da eleição municipal de Verídia, uma falha de sincronização "
    "atingiu nosso sistema de auditoria. Não temos indícios de que algum registro tenha sido "
    "alterado — mas os dados chegaram fora de ordem, algumas conexões entre os locais de votação "
    "caíram e parte da trilha de processamento ficou inacessível.",
    "Sua missão é recuperar os cinco selos de auditoria. Cada selo prova que uma etapa da trilha "
    "foi reconstruída seguindo regras claras. Com os cinco selos, o Cofre de Verificação se abre "
    "e poderemos dizer, com segurança, se a apuração simulada é consistente.",
    "Lembre-se: não estamos aqui para favorecer nenhuma opção. Nosso único compromisso é com os dados.",
]

PROXIMO_PASSO_DA_ABERTURA = (
    "Quando estiver pronto, comece a partida: vamos pela Fase 1, O Arquivo Embaralhado. Em cada fase eu "
    "explico o objetivo e o que a auditoria vai verificar."
)

TITULOS_DAS_FASES = {
    1: "O Arquivo Embaralhado",
    2: "A Central de Triagem",
    3: "O Mapa das Seções",
    4: "O Cofre dos Estados",
    5: "A Auditoria Final",
}

INSTRUCOES_DAS_FASES = {
    1: "Monte a chave de ordenação (até 3 campos) e escolha Bubble, Merge ou Quick Sort. A auditoria "
       "verifica se nenhum registro foi perdido e se a ordem é zona → seção → horário.",
    2: "Mova as evidências entre a fila de entrada, a pilha temporária, a custódia e a quarentena. "
       "Só válidas entram na custódia, sempre em ordem de horário. Ações podem ser desfeitas.",
    3: "Clique nos sistemas vizinhos para se mover. Cada canal custa 1 crédito; algumas portas exigem "
       "pistas encontradas pelo caminho. Movimentos podem ser desfeitos.",
    4: "Escolha o que entra na chave de estado (a prévia mostra se situações diferentes ficam com a "
       "mesma chave) e acompanhe a ÍRIS explorando o mapa, com a árvore AVL do cofre crescendo a "
       "cada passo. Depois, consulte o cofre por um estado visitado e outro nunca visitado.",
    5: "Escolha um lote (quanto mais laudos, mais longa a rota) e conduza a auditoria completa: "
       "organização, conferência, triagem e rota. "
       "No fim, o relatório refaz todas as verificações e o solver compara BFS, DFS e A*.",
}


ABERTURAS_DAS_FASES = {
    1: [
        "Alerta: o arquivo de registros chegou fora de ordem. A sequência original foi perdida. "
        "Antes de investigar, precisamos organizar os dados sem perder nenhum registro.",
        "A auditoria só aceita o lote ordenado por zona; dentro da zona, por seção; e, em caso de "
        "empate, por horário. Monte o critério de ordenação e escolha o algoritmo.",
        "Cada ordenação parte da lista como ela está agora — não do arquivo embaralhado.",
    ],
    2: [
        "Os registros foram organizados. Agora precisamos movimentar as evidências sem quebrar a "
        "sequência de processamento. Atenção: algumas ações podem ser desfeitas; outras obedecem "
        "à ordem de chegada.",
        "Regra 1: só entram na custódia evidências com assinatura válida; as inválidas vão para a "
        "quarentena. Regra 2: a custódia segue a ordem crescente do horário do lacre.",
        "Só a evidência da frente da fila pode sair. A pilha temporária guarda evidências que "
        "chegaram antes da vez delas — e só o topo pode sair.",
    ],
    3: [
        "As evidências estão organizadas, mas a trilha entre os locais foi fragmentada. Há caminhos "
        "alternativos, conexões interrompidas e passagens que dependem de pistas já coletadas. "
        "Reconstrua a rota sem se perder no mapa.",
        "Chegue ao Centro de Validação (F). Ele só aceita quem traz a credencial de autenticação; o "
        "Arquivo Oeste (G) só aceita quem traz o registro de sequência. Onde estão as pistas? "
        "Descubra visitando os sistemas.",
        "Cada travessia de canal custa 1 crédito, e você tem 6.",
    ],
    4: [
        "O sistema está explorando caminhos repetidos. Para não investigar a mesma configuração "
        "indefinidamente, precisamos reconhecer estados já visitados. O cofre só abre quando a "
        "memória do sistema estiver organizada.",
        "Agora sou eu quem percorre sozinha o mapa da Fase 3. Para não andar em círculos, anoto cada "
        "situação em que me encontro no cofre, com um rótulo: a chave. Antes de explorar uma "
        "situação, procuro a chave dela no cofre; se já estiver lá, eu a pulo.",
        "Você decide o que entra na chave. Se ela esquecer algo importante, duas situações "
        "diferentes ficam com a mesma chave e eu pulo uma que deveria explorar: uma colisão.",
    ],
    5: [
        "Todos os selos foram recuperados. Agora é preciso reconstruir a trilha completa, conferir "
        "as evidências e demonstrar que o resultado decorre das regras — e não de uma resposta "
        "pré-programada.",
        "Escolha um lote. Organize-o, confira os registros problemáticos, faça a triagem "
        "das evidências e leve os laudos das seções ao Centro de Validação. No fim, eu refaço tudo "
        "do zero e emito o veredito.",
    ],
}

FASE5_ETAPAS = {
    "LOTE": (
        "O registro de alertas da falha apontou um lote por zona. Cada seção com registro "
        "autêntico a documentar exige um laudo, que você buscará no mapa antes do Centro de "
        "Validação: mais laudos, rota mais longa e mais situações para o solver examinar. "
        "Escolha o lote que vai auditar."
    ),
    "ORGANIZACAO": (
        "Organize o lote pela ordem da auditoria. Ao aprovar, eu confiro cada registro: "
        "identificadores repetidos e opções fora de 1 a 5 viram divergências — efeitos da falha "
        "técnica, nunca indício de fraude."
    ),
    "TRIAGEM": (
        "Cada divergência virou uma evidência. Cópias reenviadas têm assinatura inválida "
        "(quarentena); registros com código corrompido são autênticos (custódia, em ordem de "
        "horário). As mesmas regras da Fase 2."
    ),
    "MAPA": (
        "O Centro de Validação exige o laudo de cada seção com evidência na custódia. As unidades "
        "das seções estão no mapa; planeje a rota com os créditos disponíveis."
    ),
}

COFRE_ABERTO = (
    "Os cinco selos estão no lugar. O Cofre de Verificação está aberto: a trilha foi reconstruída "
    "e cada etapa pode ser refeita pelas mesmas regras. Obrigada, Analista."
)

POR_QUE_BFS_E_DFS = [
    "BFS (fila): explora em níveis — todas as situações a 1 travessia, depois a 2… A primeira rota "
    "encontrada tem o menor número de travessias; como todo canal custa 1 crédito, é também a de "
    "menor custo. Em um mapa com custos diferentes isso não valeria.",
    "DFS (recursão): segue um caminho até o fim antes de voltar. Para na primeira rota válida, que "
    "prova que a trilha existe, mas não necessariamente é a mais curta. Guarda só o caminho atual.",
    "A* (fila de prioridade, comparação): expande primeiro a situação de menor nota f = g + h, em que g "
    "é o que já gastou e h estima o mínimo que falta (canais até o destino, passando pelos laudos "
    "pendentes). Como h nunca exagera, acha a mesma rota mínima da BFS explorando bem menos situações.",
    "As três usam o mesmo cofre (AVL) para não expandir situações repetidas e as mesmas regras do "
    "modo manual.",
]
