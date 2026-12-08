/* DARQA · curseur maison et boutons aimantés. Sans dépendance.
   Point exact sous la souris, anneau qui le suit avec un léger retard, étiquette contextuelle
   (« Lancer » sur les bulles, « Tourner » sur le cylindre, « Glisser » sur le curseur de prix).
   Les boutons principaux se laissent attirer de quelques pixels vers le pointeur.
   Principe : leçon de Cuberto (curseur et boutons aimantés), reconstruit sans code copié.
   Actif seulement avec une souris, sans mouvement réduit ni couleurs forcées ; le curseur natif
   revient dans les champs de saisie, hors de la fenêtre et dès qu'un doigt ou un stylet touche l'écran. */
(() => {
  'use strict';
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const forced = matchMedia('(forced-colors: active)');
  const allowed = () => fine.matches && !reduce.matches && !forced.matches;
  const html = document.documentElement;

  const LABELS = [['.fx-momentum__card', 'Lancer'], ['.fx-cylinder', 'Tourner'], ['input[type=range]', 'Glisser']];
  const LINK = 'a[href],button,summary,label,[role="tab"],select,input[type=radio],input[type=checkbox]';
  const TEXT = 'input:not([type=range]):not([type=radio]):not([type=checkbox]),textarea,[contenteditable="true"]';
  const MAGNET = '.btn,.top nav a.cta';

  const box = document.createElement('div'); box.className = 'cursor is-off'; box.setAttribute('aria-hidden', 'true');
  const dot = document.createElement('span'); dot.className = 'c-dot';
  const ring = document.createElement('span'); ring.className = 'c-ring';
  const label = document.createElement('span'); label.className = 'c-label';
  box.append(ring, dot, label);

  let mx = -100, my = -100, rx = -100, ry = -100, raf = 0, last = 0, on = false, magnet = null, ox = 0, oy = 0, sraf = 0;

  function enable() { if (on) return; on = true; document.body.append(box); html.classList.add('has-cursor'); rx = mx; ry = my; }
  function disable() {
    if (!on) return; on = false; html.classList.remove('has-cursor'); box.remove();
    if (raf) cancelAnimationFrame(raf); raf = 0; release();
  }
  const place = (n, x, y) => { n.style.transform = `translate3d(${x}px,${y}px,0)`; };
  function frame(now) {
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60; last = now;
    const k = 1 - Math.exp(-dt * 22);
    rx += (mx - rx) * k; ry += (my - ry) * k;
    place(dot, mx, my); place(ring, rx, ry); place(label, rx, ry);
    if (Math.abs(mx - rx) + Math.abs(my - ry) > 0.2) raf = requestAnimationFrame(frame); else { raf = 0; last = 0; }
  }

  function context(t) {
    if (!(t instanceof Element)) return;
    const text = t.closest(TEXT);
    box.classList.toggle('is-text', !!text);
    const hit = LABELS.find(([sel]) => t.closest(sel));
    box.classList.toggle('is-label', !!hit && !text);
    if (hit) label.textContent = hit[1];
    box.classList.toggle('is-link', !hit && !text && !!t.closest(LINK));
  }

  /* aimant : le bouton glisse d'au plus 6 px vers le pointeur, son contenu un peu plus */
  function release() { if (magnet) { magnet.style.translate = ''; magnet = null; ox = oy = 0; } }
  function attract(t, x, y) {
    const m = t instanceof Element ? t.closest(MAGNET) : null;
    if (m !== magnet) release();
    if (!m || m.closest('[inert]')) return;
    magnet = m;
    /* centre au repos : on retire le décalage déjà appliqué, sinon le bouton se poursuit lui-même */
    const r = m.getBoundingClientRect();
    const cx = r.left - ox + r.width / 2, cy = r.top - oy + r.height / 2;
    const dx = Math.max(-1, Math.min(1, (x - cx) / (r.width / 2))), dy = Math.max(-1, Math.min(1, (y - cy) / (r.height / 2)));
    ox = dx * 6; oy = dy * 4;
    m.style.translate = `${ox.toFixed(2)}px ${oy.toFixed(2)}px`;
  }

  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') { disable(); return; }
    if (!allowed()) { disable(); return; }
    mx = e.clientX; my = e.clientY;
    enable();
    box.classList.remove('is-off');
    context(e.target);
    attract(e.target, mx, my);
    if (!raf) { last = 0; raf = requestAnimationFrame(frame); }
  }, {passive: true});
  addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') disable(); else box.classList.add('is-down'); }, {passive: true});
  ['pointerup', 'pointercancel', 'blur'].forEach(t => addEventListener(t, () => box.classList.remove('is-down'), {passive: true}));
  /* la molette déplace la page sous un pointeur immobile : on relit ce qu'il survole, une fois par image */
  addEventListener('scroll', () => {
    if (!on || sraf) return;
    sraf = requestAnimationFrame(() => { sraf = 0; const t = document.elementFromPoint(mx, my); context(t); attract(t, mx, my); });
  }, {passive: true});
  document.addEventListener('mouseleave', () => { box.classList.add('is-off'); release(); });
  addEventListener('blur', () => box.classList.add('is-off'));
  [fine, reduce, forced].forEach(mq => mq.addEventListener('change', () => { if (!allowed()) disable(); }));
})();
