/* DARQA · défilement adouci à la molette. Sans dépendance.
   Principe de Lenis (darkroom.engineering, MIT) reconstruit, aucun code copié : la molette fixe une cible,
   la position réelle de la page la rejoint par interpolation exponentielle à chaque image.
   La barre de défilement, le clavier, le tactile, les ancres et la recherche restent natifs.
   Désactivé : pointeur tactile, mouvement réduit, zoom (Ctrl), défilement horizontal,
   et dans tout bloc qui défile lui-même (zone de texte, listes) ou marqué [data-smooth-prevent]. */
(() => {
  'use strict';
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.scrollingElement || document.documentElement;
  const K = 9;          /* rapidité : 1 - e^(-9/60) ≈ 14 % de l'écart rattrapé par image à 60 i/s */
  let target = 0, current = 0, raf = 0, last = 0, active = false;

  const max = () => root.scrollHeight - root.clientHeight;
  const clamp = y => Math.max(0, Math.min(max(), y));

  /* un élément entre la cible de la molette et la page peut-il encore défiler dans ce sens ? */
  function nested(node, dy) {
    for (let n = node instanceof Element ? node : null; n && n !== document.body && n !== root; n = n.parentElement) {
      if (n.hasAttribute('data-smooth-prevent')) return true;
      if (n.scrollHeight <= n.clientHeight + 1) continue;
      const oy = getComputedStyle(n).overflowY;
      if (oy !== 'auto' && oy !== 'scroll' && oy !== 'overlay') continue;
      if (dy < 0 ? n.scrollTop > 0 : n.scrollTop + n.clientHeight < n.scrollHeight - 1) return true;
    }
    return false;
  }

  function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; last = 0; active = false; }
  function tick(now) {
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60; last = now;
    target = clamp(target);
    current += (target - current) * (1 - Math.exp(-K * dt));
    if (Math.abs(target - current) < 0.4) current = target;
    window.scrollTo({top: current, behavior: 'instant'});
    if (current === target) stop(); else raf = requestAnimationFrame(tick);
  }

  addEventListener('wheel', e => {
    if (!fine.matches || reduce.matches || e.ctrlKey || e.shiftKey || e.defaultPrevented) return;
    /* défilement verrouillé par une modale ou un menu : on ne le contourne pas */
    if (getComputedStyle(root).overflowY === 'hidden' || getComputedStyle(document.body).overflowY === 'hidden') return;
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    const dy = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? innerHeight : 1);
    if (!dy || nested(e.target, dy)) return;
    e.preventDefault();
    if (!active) { target = current = root.scrollTop; active = true; }
    target = clamp(target + dy);
    if (!raf) { last = 0; raf = requestAnimationFrame(tick); }
  }, {passive: false});

  /* un autre défilement (ancre, clavier, barre, scrollIntoView) reprend la main : on s'efface */
  addEventListener('scroll', () => { if (active && Math.abs(root.scrollTop - current) > 3) stop(); }, {passive: true});
  ['keydown', 'pointerdown', 'touchstart'].forEach(t => addEventListener(t, () => active && stop(), {passive: true}));
})();
