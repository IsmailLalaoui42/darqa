/* DARQA FX · flythrough : une caméra en perspective traverse un couloir de panneaux de verre,
   un par étape, pilotée par le défilement d'une piste haute (stage collant).

   Principe reconstruit (aucun code copié) à partir de :
   - https://www.freecodecamp.org/news/css-3d-scrolling-on-the-z-axis-92503c3ecf3f/
       perspective + translateZ : avancer sur l'axe Z revient à déplacer les objets, pas la page.
   - https://www.keithclark.co.uk/articles/pure-css-parallax-websites/
       profondeur réelle sous perspective fixe (origine au centre) : l'échelle vient de la perspective, pas de scale().
   - https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/parallax-scroll-effects
       n'animer que transform / opacity / filter ; repli JS quand animation-timeline manque (ici : JS, car ressort).

   Choix propres : la caméra suit la cible de défilement par un ressort amorti (continu au cran de molette,
   interruptible), chaque panneau a un palier de lecture (z = 0, net) puis part par la caméra ;
   le sol quadrillé avance par un translateZ modulo le pas de grille (le plan entier se déplace : texture statique, aucun repaint).

   Options (data-*) : data-hold (palier de lecture, défaut 0.2), data-depth (px entre panneaux, défaut 900).
   Événement : 'fx-flythrough:step' (CustomEvent sur la section, detail.index 0..n-1). */
(() => {
  'use strict';
  const FX = window.DarqaFX;
  if (!FX) return;

  const PERSP = 1100, PITCH = 150, START = -1, END_AT = 0.9, MIN_W = 380;
  const smooth = t => t * t * (3 - 2 * t);
  const clamp01 = FX.clamp01;
  const fmt = n => (Math.abs(n) < 0.005 ? 0 : n.toFixed(2));
  const pad = n => String(n).padStart(2, '0');

  FX.register('flythrough', (el, opts) => {
    const intro = el.querySelector(':scope > .fx-flythrough__intro');
    const ol = el.querySelector(':scope > .fx-flythrough__planes');
    if (!ol) return { destroy() {} };
    const planes = [...ol.querySelectorAll(':scope > .fx-flythrough__plane')];
    const N = planes.length;
    if (!N) return { destroy() {} };

    const HOLD = Math.min(0.4, Math.max(0.05, parseFloat(opts.hold) || 0.2));
    const DEPTH = Math.max(400, parseFloat(opts.depth) || 900);

    let live = false, destroyed = false;
    let stage, floor, plane, hud, ctrCur, bar, rims = [];
    let lp = null, stopVis = null, stopRO = null;
    let cam = START, vel = 0, lastCam = NaN, lastIdx = -1, stageH = 0, xAmp = 120, maxBlur = 7;
    let rafSet = false;

    const target = () => {
      const r = el.getBoundingClientRect();
      const run = Math.max(1, r.height - stageH);
      const p = clamp01(-r.top / run);
      return { p, cam: START + (N - 1 - START) * clamp01(p / END_AT) };
    };

    function measure() {
      stageH = stage.offsetHeight;
      const w = innerWidth;
      xAmp = Math.min(150, Math.max(26, w * 0.11));
      maxBlur = FX.coarse || w < 520 ? 4 : 7;
      /* le sol se place sous les panneaux : centre + moitié de la hauteur d'une carte + marge */
      const ph = planes[0].offsetHeight || 260;
      el.style.setProperty('--fx-ft-floor', Math.round(ph / 2 + 56) + 'px');
    }

    function render(c) {
      for (let i = 0; i < N; i++) {
        const u = i - c, a = Math.abs(u), side = i % 2 ? 1 : -1;
        const e = a <= HOLD ? 0 : a - HOLD;
        let z, op, blur, x;
        if (u >= 0) {                                   /* devant la caméra */
          z = -e * DEPTH;
          op = Math.exp(-e * 2.7);
          blur = Math.min(maxBlur, e * 4.5);
          x = side * xAmp * (1 - Math.exp(-e * 2));
        } else {                                        /* déjà dépassé : passe à côté de la caméra */
          const t = clamp01(e / 0.55);
          z = e * DEPTH * 0.85;
          op = 1 - smooth(t);
          blur = maxBlur * smooth(t);
          x = side * e * xAmp * 2.2;
        }
        blur = Math.round(blur * 4) / 4;
        const s = planes[i].style;
        s.transform = `translate3d(${fmt(x)}px,0,${fmt(z)}px)`;
        s.opacity = op < 0.004 ? 0 : op.toFixed(3);
        s.filter = blur > 0 ? `blur(${blur}px)` : 'none';
        s.zIndex = Math.round(500 - u * 100);
        s.pointerEvents = a < 0.6 ? '' : 'none';
        const rim = clamp01(1 - e / 0.35);
        rims[i].style.opacity = rim < 0.01 ? 0 : rim.toFixed(3);
      }
      /* introduction : se retire quand la caméra s'engage */
      if (intro) {
        const t = clamp01((c - START) / 0.6);
        intro.style.opacity = (1 - smooth(t)).toFixed(3);
        intro.style.transform = `translate3d(0,${fmt(-t * 36)}px,0)`;
        intro.style.filter = t > 0.02 ? `blur(${(t * 6).toFixed(2)}px)` : 'none';
        intro.style.pointerEvents = t > 0.7 ? 'none' : '';
      }
      /* sol : défile à la vitesse des panneaux (modulo le pas de grille) */
      const off = (((c * DEPTH) % PITCH) + PITCH) % PITCH;
      plane.style.transform = `translateZ(${(900 + off).toFixed(2)}px) rotateX(90deg)`;
      /* compteur */
      const hudOp = smooth(clamp01((c - START - 0.25) / 0.5));
      hud.style.opacity = hudOp.toFixed(3);
      bar.style.transform = `scaleX(${clamp01((c + 0.0) / (N - 1)).toFixed(4)})`;
      const idx = Math.max(0, Math.min(N - 1, Math.round(c)));
      if (idx !== lastIdx) {
        lastIdx = idx;
        ctrCur.textContent = pad(idx + 1);
        if (!FX.reduced && ctrCur.animate) {
          ctrCur.animate(
            [{ transform: 'translate3d(0,60%,0)', opacity: 0 }, { transform: 'translate3d(0,0,0)', opacity: 1 }],
            { duration: 233, easing: 'cubic-bezier(0.22,1,0.36,1)' }
          );
        }
        el.dispatchEvent(new CustomEvent('fx-flythrough:step', { detail: { index: idx } }));
      }
    }

    function tick(dt) {
      const tg = target().cam;
      /* ressort amorti (quasi critique) : suit la cible sans à-coup, absorbe les crans de molette */
      const k = 95, c = 2 * Math.sqrt(k) * 0.92;
      const n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n;
      for (let i = 0; i < n; i++) {
        vel += (k * (tg - cam) - c * vel) * h;
        cam += vel * h;
      }
      if (Math.abs(tg - cam) < 5e-4 && Math.abs(vel) < 5e-4) { cam = tg; vel = 0; }
      if (cam !== lastCam) { lastCam = cam; render(cam); }
    }

    function snap() {
      cam = target().cam; vel = 0; lastCam = NaN; render(cam); lastCam = cam;
    }

    function enter() {
      if (live) return;
      live = true;
      el.classList.remove('fx-flythrough--static');
      el.classList.add('fx-flythrough--live');
      el.style.setProperty('--fx-ft-n', N);

      stage = document.createElement('div');
      stage.className = 'fx-flythrough__stage';
      el.insertBefore(stage, el.firstChild);
      if (intro) stage.appendChild(intro);

      floor = document.createElement('div');
      floor.className = 'fx-flythrough__floor';
      floor.setAttribute('aria-hidden', 'true');
      plane = document.createElement('div');
      plane.className = 'fx-flythrough__floor-plane';
      floor.appendChild(plane);
      stage.appendChild(floor);

      stage.appendChild(ol);
      ol.setAttribute('role', 'list');
      rims = planes.map(p => {
        const r = document.createElement('span');
        r.className = 'fx-flythrough__rim';
        r.setAttribute('aria-hidden', 'true');
        p.appendChild(r);
        return r;
      });

      hud = document.createElement('div');
      hud.className = 'fx-flythrough__hud';
      hud.setAttribute('aria-hidden', 'true');
      hud.innerHTML = '<span class="fx-flythrough__ctr"><span class="fx-flythrough__cur">01</span><span>/</span><span>' + pad(N) + '</span></span><span class="fx-flythrough__bar"><i></i></span>';
      ctrCur = hud.querySelector('.fx-flythrough__cur');
      bar = hud.querySelector('.fx-flythrough__bar i');
      stage.appendChild(hud);

      lastIdx = -1;
      measure();
      snap();
      stopRO = FX.onResize(stage, () => { measure(); lastCam = NaN; });
      lp = FX.loop(tick);
      stopVis = FX.whenVisible(el, () => { snap(); lp.start(); }, () => lp.stop(), '0px');
    }

    function leave() {
      if (!live) return;
      live = false;
      if (stopVis) stopVis(); if (stopRO) stopRO();
      if (lp) lp.destroy();
      stopVis = stopRO = lp = null;
      rims.forEach(r => r.remove()); rims = [];
      planes.forEach(p => p.removeAttribute('style'));
      ol.removeAttribute('style'); ol.removeAttribute('role');
      if (intro) { intro.removeAttribute('style'); el.insertBefore(intro, stage); }
      el.insertBefore(ol, stage);
      stage.remove();
      stage = floor = plane = hud = ctrCur = bar = null;
      el.classList.remove('fx-flythrough--live');
      el.classList.add('fx-flythrough--static');
      el.style.removeProperty('--fx-ft-n');
      el.style.removeProperty('--fx-ft-floor');
    }

    const wanted = () => !FX.reduced && innerWidth >= MIN_W;
    const sync = () => { if (destroyed) return; wanted() ? enter() : leave(); };
    const onWinResize = () => {
      if (rafSet) return; rafSet = true;
      requestAnimationFrame(() => { rafSet = false; sync(); });
    };
    addEventListener('resize', onWinResize);
    FX.onReducedChange(sync);
    el.classList.add('fx-flythrough--static');
    sync();

    return {
      destroy() {
        destroyed = true;
        removeEventListener('resize', onWinResize);
        leave();
        el.classList.remove('fx-flythrough--static');
      },
    };
  });
})();
