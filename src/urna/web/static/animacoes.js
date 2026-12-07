/* Animações da interface (só apresentação: regras, estruturas e algoritmos ficam em Python).
 *
 * O servidor redesenha as estruturas a cada ação; este arquivo só deixa a troca mais legível:
 * 1. Movimento contínuo: elementos marcados com data-flip="chave" que existiam antes da troca
 *    deslizam da posição antiga até a nova (técnica FLIP). Assim a evidência voa da fila para a
 *    pilha, os nós da AVL se movem nas rotações e a árvore de busca se reorganiza.
 * 2. Reprodução automática: num bloco data-player, o botão data-reproduzir clica sozinho no
 *    elemento data-proximo a cada intervalo escolhido em data-velocidade, até a busca terminar.
 * 3. Rolagem: uma caixa data-rolar-ate="seletor" mantém a posição anterior e depois desliza até
 *    o elemento indicado (o nó que a busca está expandindo).
 * Sem JavaScript, nada disso acontece e o jogo funciona igual.
 */
(() => {
  "use strict";
  document.documentElement.classList.add("js");
  const DURACAO = 600;
  const semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

  // --- 1. Movimento contínuo (FLIP) -------------------------------------------------------------
  let antes = new Map();
  let rolagens = new Map();

  // A chave vale dentro do bloco com id mais próximo (a mesma AVL aparece no cofre e na consulta);
  // chaves repetidas no mesmo bloco são ignoradas.
  function chave(el) {
    return (el.parentElement.closest("[id]")?.id || "") + "|" + el.dataset.flip;
  }

  function elementosUnicos() {
    const mapa = new Map(), repetidas = new Set();
    document.querySelectorAll("[data-flip]").forEach((el) => {
      const k = chave(el);
      if (mapa.has(k)) repetidas.add(k);
      mapa.set(k, el);
    });
    repetidas.forEach((k) => mapa.delete(k));
    return mapa;
  }

  function posicoes() {
    const mapa = new Map();
    elementosUnicos().forEach((el, k) => mapa.set(k, el.getBoundingClientRect()));
    return mapa;
  }

  function deslizar() {
    if (semMovimento() || !antes.size) return;
    const svgsComMovimento = new Set();
    elementosUnicos().forEach((el, k) => {
      const velho = antes.get(k);
      if (!velho) return;
      const novo = el.getBoundingClientRect();
      const dx = velho.left - novo.left, dy = velho.top - novo.top;
      if (Math.abs(dx) < 1 && Math.abs(dy) < 1) return;
      el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "translate(0, 0)" }],
        { duration: DURACAO, easing: "cubic-bezier(.2, .7, .2, 1)" });
      const svg = el.closest("svg");
      if (svg) svgsComMovimento.add(svg);
    });
    // as ligações não acompanham o deslize: aparecem quando os nós chegam
    svgsComMovimento.forEach((svg) => svg.querySelectorAll("line").forEach((linha) =>
      linha.animate([{ opacity: 0 }, { opacity: 0 }, { opacity: 1 }], { duration: DURACAO + 200 })));
  }

  // --- 3. Rolagem da caixa até o nó atual -------------------------------------------------------
  function guardarRolagens() {
    rolagens = new Map();
    document.querySelectorAll("[data-rolar-ate]").forEach((caixa) => {
      const dono = caixa.closest("[id]");
      if (dono) rolagens.set(dono.id, [caixa.scrollLeft, caixa.scrollTop]);
    });
  }

  function rolar() {
    document.querySelectorAll("[data-rolar-ate]").forEach((caixa) => {
      const dono = caixa.closest("[id]");
      const anterior = dono && rolagens.get(dono.id);
      if (anterior) [caixa.scrollLeft, caixa.scrollTop] = anterior;
      const alvo = caixa.querySelector(caixa.dataset.rolarAte);
      if (!alvo) return;
      const a = alvo.getBoundingClientRect(), c = caixa.getBoundingClientRect();
      caixa.scrollTo({
        left: caixa.scrollLeft + a.left - c.left - caixa.clientWidth / 2,
        top: caixa.scrollTop + a.top - c.top - caixa.clientHeight / 2,
        behavior: semMovimento() ? "auto" : "smooth",
      });
    });
  }

  // --- 2. Reprodução automática -----------------------------------------------------------------
  // Guardada na janela (não na página): sobrevive às trocas do htmx e some ao recarregar.
  const tocando = new Map(); // id do bloco → intervalo em ms
  let agendado = null;

  function prepararPlayers() {
    clearTimeout(agendado);
    document.querySelectorAll("[data-player]").forEach((bloco) => {
      const id = bloco.dataset.player;
      const botao = bloco.querySelector("[data-reproduzir]");
      const velocidade = bloco.querySelector("[data-velocidade]");
      const proximo = bloco.querySelector("[data-proximo]");
      if (!botao) return;
      if (!proximo) tocando.delete(id); // a busca terminou
      botao.hidden = !proximo;
      if (velocidade) {
        velocidade.hidden = !proximo;
        if (tocando.has(id)) velocidade.value = String(tocando.get(id));
      }
      const ativo = tocando.has(id);
      botao.textContent = ativo ? "⏸ Pausar" : "▶ Reproduzir";
      botao.setAttribute("aria-pressed", String(ativo));
      if (ativo) agendado = setTimeout(() => avancar(proximo), tocando.get(id));
    });
  }

  function avancar(proximo) {
    const alvo = proximo.matches("a, button") ? proximo : proximo.querySelector("a, button");
    if (alvo) alvo.click();
  }

  document.addEventListener("click", (evento) => {
    const botao = evento.target.closest("[data-reproduzir]");
    if (!botao) return;
    const bloco = botao.closest("[data-player]");
    const id = bloco.dataset.player;
    if (tocando.has(id)) {
      tocando.delete(id);
    } else {
      tocando.set(id, Number(bloco.querySelector("[data-velocidade]")?.value || 1000));
    }
    prepararPlayers();
  });

  document.addEventListener("change", (evento) => {
    const seletor = evento.target.closest("[data-velocidade]");
    const bloco = seletor && seletor.closest("[data-player]");
    if (bloco && tocando.has(bloco.dataset.player)) tocando.set(bloco.dataset.player, Number(seletor.value));
  });

  // --- Ligação com o htmx -----------------------------------------------------------------------
  document.addEventListener("htmx:beforeSwap", () => {
    antes = posicoes();
    guardarRolagens();
  });
  document.addEventListener("htmx:afterSwap", () => {
    rolar();
    deslizar();
    antes = new Map();
  });
  document.addEventListener("htmx:afterSettle", prepararPlayers);
  document.addEventListener("DOMContentLoaded", prepararPlayers);
})();
