/* DARQA FX · cylinder : carrousel cylindrique de secteurs.
   Sources (lues ou consultées, code réécrit, rien copié) :
   - https://3dtransforms.desandro.com/carousel : rayon r = (w / 2) / tan(PI / N), chaque face
     en rotateY(i x 360/N) translateZ(r), conteneur recentré par translateZ(-r) puis tourné.
   - https://www.w3schools.com/css/css3_3dtransforms_carousel.asp : même formule, angle 360/N
     par carte (extrait de recherche, non lu en entier).
   - https://www.sitepoint.com/building-3d-rotating-carousel-css-javascript : apothème et origine
     de transformation au centre (extrait de recherche).
   - https://ariya.io/2013/11/javascript-kinetic-scrolling-part-2/ : vitesse de relâchement,
     cible = position + vitesse x constante de temps, puis décélération exponentielle.
   - https://popmotion.io/api/inertia : inertie suivie d'un ressort vers une cible arrondie
     (extrait de recherche).
   Mouvement : ressort du second ordre (pas fixe, sous-pas), calage sur la face la plus proche.
   Aucune dépendance ; utilise DarqaFX (core.js) pour la boucle, la visibilité et le redimensionnement. */
(() => {
  'use strict';
  const DX = window.DarqaFX;
  if (!DX) return;

  const TILT = -6;            // inclinaison de la caméra vers le bas (degrés)
  const OMEGA = 10;           // pulsation du ressort (rad/s)
  const ZETA = 0.9;           // amortissement : quasi critique, rebond imperceptible
  const K = OMEGA * OMEGA;
  const C = 2 * ZETA * OMEGA;
  const TAU = 0.325;          // constante de temps du lancer (s), cf. ariya.io
  const FLICK_MAX = 3;        // un lancer porte au plus 3 faces
  const SCROLL_STEP = 0.2;    // une face par 20 % de progression
  const IDLE = 0.16;          // s sans défilement avant de caler sur la face la plus proche
  const DRAG_PX = 6;          // seuil à partir duquel un appui devient un glissement
  const SUB = 1 / 240;        // pas d'intégration fixe (s)
  const VEL_WINDOW = 0.12;    // fenêtre d'échantillons pour la vitesse de relâchement (s)
  const STALE = 0.08;         // s sans mouvement : vitesse nulle au relâchement
  const V_MAX = 30;           // faces/s

  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const mod = (a, n) => ((a % n) + n) % n;
  const wrapF = (d, n) => { d = mod(d, n); return d >= n / 2 ? d - n : d; };  // [-n/2, n/2)
  const wrapInt = (m, n) => { m = mod(m, n); return m > n / 2 ? m - n : m; }; // (-n/2, n/2]
  const pad = n => String(n).padStart(2, '0');
  const perf = () => performance.now() / 1000;

  function mount(el) {
    const ul = el.querySelector(':scope > .fx-cylinder__faces');
    const faces = ul ? Array.from(ul.children).filter(li => li.classList.contains('fx-cylinder__face')) : [];
    const N = faces.length;
    if (N < 2) return { destroy() {} };

    const stepDeg = 360 / N;
    const names = faces.map(li => { const h = li.querySelector('h3'); return h ? h.textContent.trim() : ''; });

    /* ----- éléments ajoutés (retirés au destroy) ----- */
    const floor = document.createElement('div');
    floor.className = 'fx-cylinder__floor';
    floor.setAttribute('aria-hidden', 'true');
    el.insertBefore(floor, ul);

    const shades = faces.map(li => {
      const s = document.createElement('span');
      s.className = 'fx-cylinder__shade';
      s.setAttribute('aria-hidden', 'true');
      li.appendChild(s);
      return s;
    });
    faces.forEach((li, i) => li.style.setProperty('--a', (i * stepDeg).toFixed(3) + 'deg'));

    const ctrl = document.createElement('div');
    ctrl.className = 'fx-cylinder__ctrl';
    const live = document.createElement('p');
    live.className = 'fx-cylinder__live';
    live.setAttribute('aria-live', 'polite');
    const btnPrev = makeBtn('Secteur précédent', -1);
    const btnNext = makeBtn('Secteur suivant', 1);
    ctrl.append(btnPrev, btnNext);
    el.append(live, ctrl);

    function makeBtn(label, dir) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'fx-cylinder__btn';
      b.textContent = label;
      b.addEventListener('click', () => nudge(dir));
      return b;
    }

    /* ----- état ----- */
    let alive = true, is3D = false, visible = false;
    let r = 0, pxPerFace = 1;
    let x = 0, v = 0;                         // position (en faces) et vitesse (faces/s)
    let anchorT = 0, anchorSp = 0, sp = 0;    // cible entière, progression au calage, progression courante
    let dragging = false, pid = null, startPx = 0, startX = 0, dragX = 0, samples = [], downFace = -1;
    let pendingScroll = false, lastScrollT = 0, atRest = true, restTimer = 0, flatTimer = 0;
    let lastTf = '', lastFront = -1, lastAnnounced = -1;
    let lastOp = new Array(N).fill(-1), lastDim = new Array(N).fill(-1);

    const goal = () => anchorT + (sp - anchorSp);

    /* ----- boucle (ne tourne que pendant le mouvement) ----- */
    const loop = DX.loop(frame);
    function kick() { atRest = false; if (alive && is3D) loop.start(); }
    // Arrêt différé hors du cycle rAF : évite les doubles boucles du registre core.js.
    function markRest() {
      atRest = true;
      clearTimeout(restTimer);
      restTimer = setTimeout(() => { if (atRest && alive) loop.stop(); }, 0);
    }

    function frame(dt, t) {
      if (!alive) return;
      if (pendingScroll && !dragging && t - lastScrollT > IDLE) {
        pendingScroll = false;
        snapTo(Math.round(goal()));   // calage sur la face visée par le défilement, pas sur la position retardée
      }
      if (dragging) {
        x = dragX;
      } else {
        const g = goal();
        const n = Math.max(1, Math.ceil(dt / SUB)), h = dt / n;
        for (let k = 0; k < n; k++) { v += (K * (g - x) - C * v) * h; x += v * h; }
        if (Math.abs(g - x) < 1e-5 && Math.abs(v) < 1e-4) { x = g; v = 0; }
      }
      render();
      if (!dragging && !pendingScroll && v === 0 && x === goal()) markRest();
    }

    /* ----- géométrie (3D) ----- */
    function measure() {
      const W = faces[0].offsetWidth;
      const gap = parseFloat(getComputedStyle(el).getPropertyValue('--fx-gap')) || 24;
      r = (W / 2) / Math.tan(Math.PI / N) + gap;
      pxPerFace = 2 * r * Math.sin(Math.PI / N);   // longueur d'arc d'une face : 1 px de glissement ~ 1 px d'arc
      el.style.setProperty('--fx-r', r.toFixed(2) + 'px');
      el.style.setProperty('--fx-floor-w', Math.round(2 * r) + 'px');
      lastTf = '';
    }

    function render() {
      if (!is3D) return;
      const tf = 'rotateX(' + TILT + 'deg) translateZ(' + (-r).toFixed(2) + 'px) rotateY(' + (-x * stepDeg).toFixed(3) + 'deg)';
      if (tf !== lastTf) { ul.style.transform = tf; lastTf = tf; }
      for (let i = 0; i < N; i++) {
        const a = Math.abs(wrapF(i - x, N)) * stepDeg;
        let op = 0, dim = 1;
        if (a < 90) {
          const k = Math.cos(a * Math.PI / 180);
          op = 0.2 + 0.8 * k * k;      // opacité par cos^2
          dim = (1 - k) * 0.7;         // voile sombre par cos
        }
        if (Math.abs(op - lastOp[i]) > 0.003) { faces[i].style.opacity = op.toFixed(3); lastOp[i] = op; }
        if (Math.abs(dim - lastDim[i]) > 0.003) { shades[i].style.opacity = dim.toFixed(3); lastDim[i] = dim; }
      }
      const front = mod(Math.round(x), N);
      if (front !== lastFront) setTurned(front);
    }

    // Faces tournées à 90 degrés ou plus : masquées aux lecteurs d'écran et inertes.
    function setTurned(front) {
      lastFront = front;
      for (let i = 0; i < N; i++) {
        const turned = Math.abs(wrapInt(i - front, N)) * stepDeg >= 90 - 1e-6;
        if (turned) { faces[i].setAttribute('aria-hidden', 'true'); faces[i].setAttribute('inert', ''); }
        else { faces[i].removeAttribute('aria-hidden'); faces[i].removeAttribute('inert'); }
      }
    }

    /* ----- commandes ----- */
    function announce(T) {
      const idx = mod(T, N);
      if (idx === lastAnnounced) return;
      lastAnnounced = idx;
      live.textContent = 'Secteur ' + pad(idx + 1) + ' sur ' + pad(N) + ' : ' + names[idx];
    }

    function snapTo(T) {
      anchorT = T; anchorSp = sp;
      announce(T);
      if (is3D) kick(); else flatGoTo(mod(T, N));
    }

    function nudge(dir) { snapTo(Math.round(goal()) + dir); }

    function flatGoTo(idx) {
      const li = faces[idx];
      ul.scrollTo({ left: li.offsetLeft - (ul.clientWidth - li.offsetWidth) / 2, behavior: 'auto' });
    }

    /* ----- défilement de page : progression du host -> rotation ----- */
    // Recale la progression et repart le délai d'inactivité (avant calage sur la face la plus proche).
    function syncScroll() {
      sp = DX.progress(el) / SCROLL_STEP;
      lastScrollT = perf();
      pendingScroll = true;
      kick();
    }
    function onScroll() {
      if (!is3D || !visible) return;
      syncScroll();
    }

    /* ----- glisser (souris, tactile, stylet) ----- */
    function releaseVelocity() {
      const now = perf();
      const last = samples[samples.length - 1], first = samples[0];
      if (!last || samples.length < 2 || now - last.t > STALE) return 0;
      const dt = last.t - first.t;
      return dt > 0 ? clamp((last.x - first.x) / dt, -V_MAX, V_MAX) : 0;
    }

    function onDown(e) {
      if (!is3D || e.button !== 0 || e.target.closest('.fx-cylinder__ctrl')) return;
      // On fige le cylindre là où il est : le ressort n'a plus de cible hors de la position courante.
      v = 0;
      anchorT = x; anchorSp = sp;
      pid = e.pointerId;
      startPx = e.clientX; startX = x; dragX = x;
      samples = [{ t: perf(), x }];
      dragging = false;
      downFace = faces.indexOf(e.target.closest('.fx-cylinder__face'));
    }

    function onMove(e) {
      if (e.pointerId !== pid) return;
      const dx = e.clientX - startPx;
      if (!dragging) {
        if (Math.abs(dx) < DRAG_PX) return;
        dragging = true;
        try { el.setPointerCapture(pid); } catch (_) { /* capture facultative */ }
        el.classList.add('is-dragging');
        pendingScroll = false;
      }
      dragX = startX - dx / pxPerFace;   // glisser vers la droite : face précédente
      const now = perf();
      samples.push({ t: now, x: dragX });
      while (samples.length > 2 && now - samples[0].t > VEL_WINDOW) samples.shift();
      kick();
    }

    function onUp(e) {
      if (e.pointerId !== pid) return;
      pid = null;
      if (dragging) {
        dragging = false;
        el.classList.remove('is-dragging');
        v = releaseVelocity();
        const lead = clamp(v * TAU, -FLICK_MAX, FLICK_MAX);
        snapTo(Math.round(x + lead));
      } else if (downFace >= 0) {
        // Simple clic sur une face : elle passe au premier plan par le plus court chemin.
        const m = Math.round(x);
        snapTo(m + wrapInt(downFace - m, N));
      }
    }

    function onKey(e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); nudge(1); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); nudge(-1); }
    }

    /* ----- mode flat (mouvement réduit) : liste horizontale défilable ----- */
    function onFlatScroll() {
      clearTimeout(flatTimer);
      flatTimer = setTimeout(() => {
        if (is3D || !alive) return;
        const c = ul.scrollLeft + ul.clientWidth / 2;
        let best = 0, bd = Infinity;
        faces.forEach((li, i) => {
          const d = Math.abs(li.offsetLeft + li.offsetWidth / 2 - c);
          if (d < bd) { bd = d; best = i; }
        });
        anchorT = best;
        announce(best);
      }, 120);
    }

    function applyMode() {
      const want = !DX.reduced;
      if (want === is3D) return;
      is3D = want;
      el.classList.toggle('is-3d', is3D);
      loop.stop();
      if (is3D) {
        measure();
        lastTf = ''; lastFront = -1;
        lastOp = new Array(N).fill(-1); lastDim = new Array(N).fill(-1);
        // Pas de boucle ici : l'entrée dans le champ (whenVisible) relance le mouvement.
        x = anchorT; v = 0;
        sp = DX.progress(el) / SCROLL_STEP; anchorSp = sp;
        render();
      } else {
        ul.style.transform = '';
        el.style.removeProperty('--fx-r');
        el.style.removeProperty('--fx-floor-w');
        el.classList.remove('is-dragging');
        pid = null; dragging = false; pendingScroll = false;
        faces.forEach(li => { li.removeAttribute('aria-hidden'); li.removeAttribute('inert'); li.style.opacity = ''; });
        shades.forEach(s => { s.style.opacity = ''; });
        sp = 0; anchorSp = 0;
        anchorT = Math.round(x); v = 0;
        flatGoTo(mod(anchorT, N));
      }
    }

    /* ----- montage ----- */
    live.textContent = 'Secteur 01 sur ' + pad(N) + ' : ' + names[0];
    applyMode();

    el.addEventListener('pointerdown', onDown);
    el.addEventListener('pointermove', onMove);
    el.addEventListener('pointerup', onUp);
    el.addEventListener('pointercancel', onUp);
    el.addEventListener('keydown', onKey);
    ul.addEventListener('scroll', onFlatScroll, { passive: true });
    window.addEventListener('scroll', onScroll, { passive: true });
    DX.onReducedChange(() => { if (alive) applyMode(); });

    const stopVisible = DX.whenVisible(el, () => {
      visible = true;
      if (is3D) syncScroll();
    }, () => {
      visible = false;
      loop.stop();
    }, '160px');
    const stopResize = DX.onResize(el, () => { if (is3D) { measure(); render(); } });

    return {
      destroy() {
        alive = false;
        loop.destroy();
        clearTimeout(restTimer);
        clearTimeout(flatTimer);
        stopVisible();
        stopResize();
        el.removeEventListener('pointerdown', onDown);
        el.removeEventListener('pointermove', onMove);
        el.removeEventListener('pointerup', onUp);
        el.removeEventListener('pointercancel', onUp);
        el.removeEventListener('keydown', onKey);
        ul.removeEventListener('scroll', onFlatScroll);
        window.removeEventListener('scroll', onScroll);
        btnPrev.remove();
        btnNext.remove();
        ctrl.remove();
        live.remove();
        floor.remove();
        shades.forEach(s => s.remove());
        faces.forEach(li => {
          li.removeAttribute('aria-hidden');
          li.removeAttribute('inert');
          li.style.removeProperty('--a');
          li.style.opacity = '';
        });
        ul.style.transform = '';
        el.style.removeProperty('--fx-r');
        el.style.removeProperty('--fx-floor-w');
        el.classList.remove('is-3d', 'is-dragging');
      },
    };
  }

  DX.register('cylinder', mount);
})();
