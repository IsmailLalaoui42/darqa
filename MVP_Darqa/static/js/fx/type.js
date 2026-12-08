/* DARQA · effets typographiques. Sans dépendance.
   1. Titres h1/h2 : chaque mot monte derrière un masque, en cascade (lettres pour la signature du pied de page).
   2. Étiquettes en mono (.kicker, [data-scramble]) : le texte se déchiffre de gauche à droite.
   3. Lecture guidée [data-illume] : les mots s'allument au fil du défilement.
   4. Chiffres : [data-count] compte jusqu'à sa valeur, [data-odo] fait défiler ses chiffres.
   Accessibilité : le texte réel reste dans une copie .sr ; la version animée est aria-hidden.
   Mouvement réduit : rien n'est découpé ni animé, le texte final est affiché tel quel.
   Principes reconstruits, aucun code copié : masque de mot (Exo Ape, Obys), texte déchiffré
   (« agentic build / scramble type », DIA, Studio Dumbar), lecture guidée (pages produit Apple). */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const timelines = !!(window.CSS && CSS.supports('animation-timeline: view()'));
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const span = (cls, text) => { const e = document.createElement('span'); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const clean = t => t.replace(/\s+/g, ' ').trim();
  /** Texte lisible d'un nœud : un <br> compte comme une espace. */
  const readable = node => { const c = node.cloneNode(true); c.querySelectorAll('br').forEach(b => b.replaceWith(' ')); return clean(c.textContent); };

  /** Rappel unique quand l'élément entre à l'écran. */
  function once(nodes, cb, rootMargin = '0px 0px -12% 0px') {
    if (!('IntersectionObserver' in window)) { nodes.forEach(cb); return; }
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); cb(e.target); } }), {rootMargin});
    nodes.forEach(n => io.observe(n));
  }

  /** Recopie src dans dst en enveloppant chaque mot (ou lettre) avec make(texte, index). Les éléments (em, b, small) sont conservés. */
  function wrap(src, dst, make, chars, counter) {
    src.childNodes.forEach(node => {
      if (node.nodeType === 3) {
        node.textContent.split(/(\s+)/).forEach(part => {
          if (!part) return;
          if (/^\s+$/.test(part)) { dst.append(' '); return; }
          if (!chars) { dst.append(make(part, counter.i++)); return; }
          const word = span('sword');
          for (const ch of part) word.append(make(ch, counter.i++));
          dst.append(word);
        });
      } else if (node.nodeType === 1) {
        const clone = node.cloneNode(false); clone.removeAttribute('id');
        /* la copie animée est aria-hidden : aucun élément focalisable ne doit y rester */
        if (clone.matches('a,button,input,select,textarea,[tabindex]')) { clone.removeAttribute('href'); clone.setAttribute('tabindex', '-1'); }
        dst.append(clone); wrap(node, clone, make, chars, counter);
      }
    });
  }
  /** Remplace le contenu par une copie lisible (.sr) et une copie animée (aria-hidden). Renvoie le nombre de morceaux. */
  function rebuild(node, make, chars) {
    const sr = span('sr', readable(node));
    const vis = span('fxt'); vis.setAttribute('aria-hidden', 'true');
    const counter = {i: 0};
    wrap(node, vis, make, chars, counter);
    node.replaceChildren(sr, vis);
    node.style.setProperty('--n', counter.i);
    return counter.i;
  }

  /* ---------- 1. titres : mots qui montent derrière un masque ---------- */
  const heads = $$('h1, h2, [data-split]').filter(n => n.dataset.split !== 'off');
  heads.forEach(n => { if (!n.hasAttribute('data-split')) n.setAttribute('data-split', ''); });
  function split(node) {
    const chars = node.dataset.split === 'chars';
    const count = rebuild(node, (t, i) => { const w = span('sw'); w.style.setProperty('--i', i); w.append(span('si', t)); return w; }, chars);
    node.setAttribute('data-split-done', '');
    return count;
  }
  function play(node, count) {
    node.classList.add('is-in');
    const step = node.dataset.split === 'chars' ? 34 : 55;
    /* masque retiré une fois tout posé : les ombres portées du texte ne sont plus rognées */
    setTimeout(() => node.classList.add('is-done'), count * step + 1100);
  }
  if (reduce) heads.forEach(n => n.setAttribute('data-split-done', ''));
  else {
    const counts = new Map(heads.map(n => [n, split(n)]));
    /* le titre principal part au chargement, après une image pour que l'état initial soit peint */
    const h1 = heads.find(n => n.tagName === 'H1');
    if (h1) requestAnimationFrame(() => requestAnimationFrame(() => play(h1, counts.get(h1))));
    once(heads.filter(n => n !== h1), n => play(n, counts.get(n)), '0px 0px -8% 0px');
  }

  /* ---------- 2. étiquettes déchiffrées (mono + espaces conservés par .fx-scr : largeur constante) ---------- */
  const GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#%&*+=/<>';
  const KEEP = /[\s·,.'’:;()\-–—«»?!]/;
  const scr = $$('.kicker, [data-scramble]').filter(n => n.children.length === 0 && clean(n.textContent));
  function decode(vis, text, dur) {
    const chars = [...text], len = chars.length, t0 = performance.now();
    let frame = 0;
    const step = now => {
      const t = Math.min(1, (now - t0) / dur);
      if (frame++ % 2 === 0 || t === 1) {   /* 30 images/s : un rythme de terminal, lisible */
        let out = '';
        for (let i = 0; i < len; i++) {
          const c = chars[i], start = (i / len) * 0.62, end = start + 0.38;
          out += (KEEP.test(c) || t >= end) ? c : t < start ? ' ' : GLYPHS[(Math.random() * GLYPHS.length) | 0];
        }
        vis.textContent = out;
      }
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  if (!reduce) {
    scr.forEach(n => {
      const text = clean(n.textContent);
      const vis = span('fxt', text.replace(/[^\s]/g, ' ')); vis.setAttribute('aria-hidden', 'true');
      n.replaceChildren(span('sr', text), vis);
      n.classList.add('fx-scr');
      n.dataset.text = text;
    });
    once(scr, n => decode(n.querySelector('.fxt'), n.dataset.text, Math.min(900, 380 + n.dataset.text.length * 18)), '0px 0px -6% 0px');
  }

  /* ---------- 3. lecture guidée : les mots s'allument au défilement ---------- */
  const ill = $$('[data-illume]');
  if (!reduce) {
    ill.forEach(n => rebuild(n, (t, i) => { const w = span('iw', t); w.style.setProperty('--i', i); return w; }, false));
    /* repli sans animation-timeline : allumage en cascade quand le bloc atteint le milieu de l'écran */
    if (!timelines) once(ill, n => n.classList.add('lit'), '0px 0px -40% 0px');
  }

  /* ---------- 4a. compteur : 0 jusqu'à la valeur affichée, largeur figée ---------- */
  $$('[data-count]').forEach(n => {
    const m = n.textContent.match(/^(\D*)(\d+(?:[.,]\d+)?)(.*)$/s);
    if (!m || reduce) return;
    const [, pre, num, post] = m, dec = (num.split(/[.,]/)[1] || '').length, target = parseFloat(num.replace(',', '.'));
    const sep = num.includes(',') ? ',' : '.';
    const fmt = v => pre + v.toFixed(dec).replace('.', sep) + post;
    n.style.display = 'inline-block';
    n.style.minWidth = n.getBoundingClientRect().width + 'px';
    /* lecteurs d'écran : la valeur finale (ou l'aria-label fourni), jamais les étapes du compteur */
    const vis = span('fxt', fmt(0)); vis.setAttribute('aria-hidden', 'true');
    n.replaceChildren(span('sr', n.getAttribute('aria-label') || clean(n.textContent)), vis);
    n.removeAttribute('aria-label');
    once([n], () => {
      const t0 = performance.now(), dur = 1597;
      const step = now => {
        const k = Math.min(1, (now - t0) / dur), e = k === 1 ? 1 : 1 - Math.pow(2, -10 * k);
        vis.textContent = fmt(target * e);
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }, '0px 0px -15% 0px');
  });

  /* ---------- 4b. odomètre : chaque chiffre fait un tour de rouleau puis s'arrête ---------- */
  const odo = $$('[data-odo]');
  if (!reduce) {
    odo.forEach(n => {
      const text = clean(n.textContent);
      const vis = span('odo'); vis.setAttribute('aria-hidden', 'true');
      [...text].forEach((c, i) => {
        if (!/\d/.test(c)) { vis.append(span('odc', /\s/.test(c) ? ' ' : c)); return; }
        const col = span('odc odd'), strip = span('ods');
        for (let k = 0; k < 20; k++) strip.append(span('', String(k % 10)));
        strip.style.setProperty('--d', +c + 10); strip.style.setProperty('--i', i);
        col.append(strip); vis.append(col);
      });
      n.replaceChildren(span('sr', text), vis);
    });
    once(odo, n => n.classList.add('is-in'), '0px 0px -10% 0px');
  }
})();
