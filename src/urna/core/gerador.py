"""Geração e embaralhamento reproduzíveis de registros fictícios (Fase 1, seção 1.1 das regras).

Toda aleatoriedade usa ``random.Random(seed)``: a mesma seed produz sempre o mesmo lote e
o mesmo embaralhamento (seção 3 do enunciado).
"""

from __future__ import annotations

import random

from urna.core.registro import Registro, horario_em_segundos


class GeradorDeLotes:
    """Gera lotes de registros fictícios e os embaralha, de forma reproduzível pela seed."""

    ZONAS = 3
    SECOES = 4
    OPCOES = 5
    OPCOES_INEXISTENTES = (0, 6, 7, 8, 9)  # códigos corrompidos (Fase 5)
    INICIO_JANELA = horario_em_segundos(17)  # 17:00:00
    FIM_JANELA = horario_em_segundos(19)  # 19:00:00

    def __init__(self, seed: int) -> None:
        self.seed = seed

    def gerar(self, tamanho: int) -> list[Registro]:
        """Gera ``tamanho`` registros válidos, com identificadores únicos e sequenciais.

        Garantias (casos do enigma da seção 5.3 do enunciado):

        * nenhum empate total: a chave ``(zona, secao, timestamp)`` é única;
        * com 2 ou mais registros, existe um par com o **mesmo horário e zonas diferentes**;
        * com 3 ou mais registros, existe um par com a **mesma zona e seção**.

        Os registros saem na ordem de criação; use :meth:`embaralhar` para tirá-los de ordem.
        """
        if tamanho < 0:
            raise ValueError("tamanho não pode ser negativo.")
        rng = random.Random(self.seed)
        usadas: set[tuple[int, int, int]] = set()
        lote: list[Registro] = []

        for i in range(tamanho):
            zona, secao, timestamp = self._sortear_posicao(rng, lote, i)
            while (zona, secao, timestamp) in usadas:
                timestamp = self._sortear_horario(rng)
            usadas.add((zona, secao, timestamp))
            lote.append(
                Registro(
                    id_registro=f"VR-{i + 1:04d}",
                    zona=zona,
                    secao=secao,
                    opcao=rng.randint(1, self.OPCOES),
                    timestamp=timestamp,
                )
            )
        return lote

    def gerar_lote_de_zona(
        self,
        zona: int,
        tamanho: int = 10,
        opcoes_inexistentes: int = 3,
        duplicados: int = 1,
        tentativa: int = 0,
    ) -> list[Registro]:
        """Lote da Fase 5: registros de uma zona, com divergências controladas, embaralhado.

        * ``opcoes_inexistentes`` registros têm opção fora de 1–5 (código corrompido);
        * ``duplicados`` registros autênticos são reenviados: a cópia tem o mesmo identificador
          e os mesmos dados, com horário alguns segundos depois.

        O total é ``tamanho``, já contando as cópias. ``tentativa`` gera outro lote para a mesma
        seed e zona, de forma reproduzível (usado quando um lote não serve à triagem).
        """
        autenticos = tamanho - duplicados
        if not 1 <= zona <= self.ZONAS:
            raise ValueError(f"Zona deve estar entre 1 e {self.ZONAS}.")
        if duplicados < 0 or opcoes_inexistentes < 0 or opcoes_inexistentes + duplicados > autenticos:
            raise ValueError("Divergências demais para o tamanho do lote.")

        rng = random.Random(f"{self.seed}-{zona}-{tentativa}")
        usadas: set[tuple[int, int]] = set()
        lote: list[Registro] = []
        for i in range(autenticos):
            secao, timestamp = rng.randint(1, self.SECOES), self._sortear_horario(rng)
            while (secao, timestamp) in usadas:
                timestamp = self._sortear_horario(rng)
            usadas.add((secao, timestamp))
            lote.append(Registro(f"VR-{i + 1:04d}", zona, secao, rng.randint(1, self.OPCOES), timestamp))

        indices = rng.sample(range(autenticos), opcoes_inexistentes + duplicados)
        for i in indices[:opcoes_inexistentes]:
            lote[i].opcao = rng.choice(self.OPCOES_INEXISTENTES)
        for i in indices[opcoes_inexistentes:]:
            original = lote[i]
            atraso = rng.randint(1, 120)
            while (original.secao, original.timestamp + atraso) in usadas:
                atraso += 1
            usadas.add((original.secao, original.timestamp + atraso))
            lote.append(
                Registro(original.id_registro, zona, original.secao, original.opcao, original.timestamp + atraso)
            )
        return self.embaralhar(lote)

    def embaralhar(self, itens: list) -> list:
        """Devolve uma cópia embaralhada de ``itens`` (Fisher–Yates), sem alterar a original."""
        rng = random.Random(self.seed)
        copia = list(itens)
        for i in range(len(copia) - 1, 0, -1):
            j = rng.randint(0, i)
            copia[i], copia[j] = copia[j], copia[i]
        return copia

    def _sortear_posicao(
        self, rng: random.Random, lote: list[Registro], indice: int
    ) -> tuple[int, int, int]:
        """Sorteia (zona, seção, horário), forçando os casos do enigma nos registros 2 e 3."""
        zona = rng.randint(1, self.ZONAS)
        secao = rng.randint(1, self.SECOES)
        timestamp = self._sortear_horario(rng)

        if indice == 1:  # mesmo horário do primeiro registro, em outra zona
            primeiro = lote[0]
            timestamp = primeiro.timestamp
            zona = rng.choice([z for z in range(1, self.ZONAS + 1) if z != primeiro.zona])
        elif indice == 2:  # mesma zona e seção do primeiro registro
            zona, secao = lote[0].zona, lote[0].secao
        return zona, secao, timestamp

    def _sortear_horario(self, rng: random.Random) -> int:
        return rng.randint(self.INICIO_JANELA, self.FIM_JANELA)
