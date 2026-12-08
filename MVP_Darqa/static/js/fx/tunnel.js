/* DARQA FX : tunnel hyperespace piloté par le défilement.
   Sources (principes reconstruits, aucun code copié) :
   - https://deep110.github.io/posts/blogs/2021-02-06-simulating-warp-speed-html5.html
       étoiles à (x, y) fixes qui avancent en z, projection x/z, traînée = ligne entre la position
       projetée précédente et l'actuelle, recyclage au fond. Ici la traînée est une longueur en z
       pilotée par la vitesse de défilement (et non par la seule position précédente).
   - https://www.kirupa.com/animations/animated_3d_starfield_effect.htm
       projection en perspective et taille/luminosité fonction de la profondeur.
   - https://web.dev/articles/prefers-reduced-motion
       une animation JS doit écouter le changement de préférence et s'arrêter : image statique en mouvement réduit.
   Ajouts propres : ressort sous-amorti sur la vitesse de défilement lissée, anneaux de rayon r0 * phi^u,
   calques CSS (lueur, voile) pour la lueur et le fondu final afin de garder le canvas léger. */
(() => {
  'use strict';
  const FX = window.DarqaFX;
  if (!FX) return;

  const PHI = 1.618;
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  /* smoothstep ; accepte a > b (rampe descendante) */
  const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const easeOut = t => 1 - Math.pow(1 - t, 3);
  function prng(seed) { /* mulberry32 : rendu stable d'une visite à l'autre */
    return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  const ZN = 0.04, ZF = 6;          /* plans proche et lointain (unités de profondeur) */
  const MAX_STARS = 460;
  const RING_COUNT = 7;

  FX.register('tunnel', (el, opts) => {
    const track = el.parentElement;
    const copy = el.querySelector('.fx-tunnel__copy');
    const lineEls = [...el.querySelectorAll('.fx-tunnel__line')];
    const lines = lineEls.map((node, i) => ({
      node, at: parseFloat(node.dataset.at) || (i + 1) / (lineEls.length + 1),
      last: i === lineEls.length - 1, shown: null,
    }));
    const rand = prng(0xDA46A);
    const wantRings = opts.rings !== '0';
    const maxStars = clamp(parseInt(opts.count, 10) || MAX_STARS, 40, 1200);

    /* ---------- calques ---------- */
    const glow = document.createElement('div'); glow.className = 'fx-tunnel__glow';
    const canvas = document.createElement('canvas'); canvas.className = 'fx-tunnel__canvas';
    const veil = document.createElement('div'); veil.className = 'fx-tunnel__veil';
    [glow, canvas, veil].forEach(n => n.setAttribute('aria-hidden', 'true'));
    el.prepend(glow, canvas, veil);

    /* ---------- état ---------- */
    let W = 1, H = 1, cx = 0, cy = 0, F = 1, RMAX = 1, DIAG = 1, ctx = null;
    let active = maxStars;
    let fgCol = '#fff', acCol = '#f60';
    let destroyed = false, reduced = FX.reduced;
    let lastY = 0, vs = 0;              /* vitesse de défilement lissée (px/s) */
    let w = 0, wv = 0;                  /* intensité de warp et sa vitesse (ressort) */
    let travel = 0;                     /* distance parcourue, pilote les anneaux */
    let hiddenDone = false;

    /* étoiles : tableaux typés, aucune allocation par image */
    const cs = new Float32Array(maxStars), sn = new Float32Array(maxStars);
    const rho = new Float32Array(maxStars), zz = new Float32Array(maxStars);
    const bri = new Float32Array(maxStars), tone = new Uint8Array(maxStars);
    function spawn(i, anywhere) {
      const a = rand() * Math.PI * 2;
      cs[i] = Math.cos(a); sn[i] = Math.sin(a);
      rho[i] = 0.06 + 1.5 * Math.pow(rand(), 0.85);
      zz[i] = anywhere ? ZN + (ZF - ZN) * Math.pow(rand(), 0.8) : ZF * (0.62 + 0.38 * rand());
      bri[i] = 0.4 + 0.6 * rand();
      tone[i] = rand() < 0.08 ? 1 : 0;
    }
    for (let i = 0; i < maxStars; i++) spawn(i, true);

    function readColors() { fgCol = FX.color('--fg', 1); acCol = FX.color('--accent', 1); }

    function measure() {
      const f = FX.fitCanvas(canvas, 2);
      ctx = f.ctx; W = f.w; H = f.h; cx = W / 2; cy = H / 2;
      F = Math.min(W, H) * 0.5; DIAG = Math.hypot(W, H); RMAX = DIAG * 0.54;
      const small = FX.coarse || innerWidth < 520;
      active = Math.round(maxStars * (small ? 0.4 : 1));
      ctx.lineCap = 'round';
    }

    /* ---------- dessin ---------- */
    function drawRings(phase, alpha) {
      if (!wantRings || alpha <= 0.001) return;
      const base = DIAG * 0.018;
      ctx.strokeStyle = fgCol; ctx.lineWidth = 1;
      for (let k = 0; k < RING_COUNT; k++) {
        const u = k + phase;
        const a = alpha * ss(0, 1.4, u) * ss(RING_COUNT, RING_COUNT - 1.8, u);
        if (a < 0.003) continue;
        ctx.globalAlpha = a;
        ctx.beginPath(); ctx.arc(cx, cy, base * Math.pow(PHI, u), 0, 6.2832); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }

    function drawStars(dt, v, L, wEff) {
      let curTone = -1;
      for (let i = 0; i < active; i++) {
        let z = zz[i] - v * dt;
        const r = rho[i] * F;
        if (z < ZN || r / z > RMAX) { spawn(i, false); z = zz[i]; } else zz[i] = z;
        const sr = r / z;
        const depth = clamp(1 - z / ZF, 0, 1);
        let a = bri[i] * (0.1 + 0.9 * Math.pow(depth, 1.25)) * ss(ZF, ZF * 0.78, z);
        a = Math.min(1, a * (1 + 0.3 * wEff));
        if (a < 0.02) continue;
        const sr2 = r / (z + L);
        const c = cs[i], s = sn[i];
        const hx = cx + c * sr, hy = cy + s * sr, tx = cx + c * sr2, ty = cy + s * sr2;
        const t = tone[i];
        if (t !== curTone) { ctx.strokeStyle = t ? acCol : fgCol; curTone = t; }
        ctx.lineWidth = 0.6 + 1.9 * Math.pow(depth, 1.4) + (t ? 0.25 : 0);
        if (sr - sr2 > 6) { /* traînée en deux temps : queue estompée, tête franche */
          const mx = tx + (hx - tx) * 0.55, my = ty + (hy - ty) * 0.55;
          ctx.globalAlpha = a * 0.3; ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(mx, my); ctx.stroke();
          ctx.globalAlpha = a; ctx.beginPath(); ctx.moveTo(mx, my); ctx.lineTo(hx, hy); ctx.stroke();
        } else {
          ctx.globalAlpha = a; ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(hx, hy); ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    }

    /* ---------- calques CSS ---------- */
    function setLayers(p, wEff, veilA) {
      const bump = 1 + 0.5 * ss(0.8, 0.92, p);
      const go = clamp((0.2 + 0.8 * ss(0, 0.8, p)) * (1 + 0.35 * wEff) * bump, 0, 1);
      glow.style.opacity = go.toFixed(3);
      glow.style.transform = `scale(${(0.3 + 0.55 * p + 0.2 * wEff).toFixed(3)})`;
      veil.style.opacity = veilA.toFixed(3);
    }

    function setLines(p) {
      let peak = 0;
      for (const ln of lines) {
        const u = p - ln.at;
        const tin = clamp((u + 0.12) / 0.11, 0, 1);
        const outStart = ln.last ? 0.12 : 0.09, outLen = ln.last ? 0.1 : 0.09;
        const tout = clamp((u - outStart) / outLen, 0, 1);
        const op = ss(0, 1, tin) * (1 - Math.pow(tout, 1.4));
        peak = Math.max(peak, op);
        const n = ln.node;
        if (op < 0.004) {
          if (ln.shown !== false) { n.style.opacity = '0'; n.style.visibility = 'hidden'; n.style.filter = 'none'; ln.shown = false; }
          continue;
        }
        const sc = (0.8 + 0.2 * easeOut(tin)) * (1 + 0.28 * tout * tout);
        const blur = 14 * (1 - easeOut(tin)) + 12 * tout * tout;
        if (ln.shown !== true) { n.style.visibility = 'visible'; ln.shown = true; }
        n.style.opacity = op.toFixed(3);
        n.style.transform = `scale(${sc.toFixed(4)})`;
        n.style.filter = blur > 0.3 ? `blur(${blur.toFixed(2)}px)` : 'none';
      }
      if (copy) copy.style.setProperty('--tunnel-copy', peak.toFixed(3));
    }

    /* ---------- image animée ---------- */
    function frame(dt) {
      const y = scrollY;
      const raw = (y - lastY) / Math.max(dt, 0.001); lastY = y;
      vs += (raw - vs) * (1 - Math.exp(-dt * 10));
      const p = FX.stickyProgress(track);
      const calm = ss(0.84, 0.97, p);
      const target = Math.min(1.5, Math.abs(vs) / (innerHeight * 1.6)) * (1 - 0.7 * calm);
      /* ressort sous-amorti (zeta 0,55), deux sous-pas pour la stabilité */
      const k = 110, c = 2 * 0.55 * Math.sqrt(k), h = dt / 2;
      for (let s = 0; s < 2; s++) { wv += ((target - w) * k - wv * c) * h; w += wv * h; }
      if (w < 0) { w = 0; if (wv < 0) wv = 0; }
      w = Math.min(w, 1.8);

      const drift = (0.34 + 0.75 * ss(0, 0.55, p)) * (1 - 0.72 * calm);
      const v = drift * (1 + 13 * w);
      const L = 0.03 + 0.05 * drift + 0.85 * w;
      travel += dt * (0.12 + drift * 0.25 + w * 2.2);
      const veilA = ss(0.88, 0.985, p);

      el.style.setProperty('--tunnel-p', p.toFixed(4));
      el.style.setProperty('--tunnel-warp', Math.min(1, w).toFixed(3));
      setLayers(p, Math.min(1, w), veilA);
      setLines(p);

      if (veilA >= 0.995) { /* entièrement fondu : rien à dessiner */
        if (!hiddenDone) { ctx.clearRect(0, 0, W, H); hiddenDone = true; }
        return;
      }
      hiddenDone = false;
      ctx.clearRect(0, 0, W, H);
      drawRings(travel % 1, 0.1 * (0.5 + 0.5 * Math.min(1, w + 0.3)) * (1 - veilA));
      drawStars(dt, v, L, Math.min(1, w));
    }

    /* ---------- image statique (mouvement réduit) ---------- */
    function renderStatic() {
      measure(); hiddenDone = false;
      ctx.clearRect(0, 0, W, H);
      drawRings(0.4, 0.07);
      drawStars(0, 0, 0.1, 0.1);
      glow.style.opacity = '0.6'; glow.style.transform = 'scale(0.55)'; veil.style.opacity = '0';
    }

    /* ---------- modes ---------- */
    const loop = FX.loop(frame);
    let visible = false;
    function applyMode() {
      if (destroyed) return;
      reduced = FX.reduced;
      track.classList.toggle('fx-tunnel-track--static', reduced);
      if (reduced) {
        loop.stop();
        lines.forEach(ln => { ['opacity', 'visibility', 'transform', 'filter'].forEach(p => ln.node.style.removeProperty(p)); ln.shown = null; });
        if (copy) copy.style.removeProperty('--tunnel-copy');
        el.style.removeProperty('--tunnel-p'); el.style.removeProperty('--tunnel-warp');
        renderStatic();
      } else {
        measure(); lastY = scrollY; vs = 0;
        lines.forEach(ln => { ln.shown = null; });
        if (visible) loop.start(); else { frame(0.016); }
      }
    }
    readColors();
    const stopResize = FX.onResize(el, () => {
      if (destroyed) return;
      if (reduced) renderStatic(); else { measure(); hiddenDone = false; if (!loop.running) frame(0.016); }
    });
    const stopVis = FX.whenVisible(track, () => {
      visible = true; if (!reduced) { lastY = scrollY; vs = 0; loop.start(); }
    }, () => { visible = false; loop.stop(); }, '60px');
    FX.onReducedChange(() => applyMode());
    applyMode();

    return {
      destroy() {
        destroyed = true;
        loop.destroy(); stopVis(); stopResize();
        glow.remove(); canvas.remove(); veil.remove();
        track.classList.remove('fx-tunnel-track--static');
        lines.forEach(ln => { ['opacity', 'visibility', 'transform', 'filter'].forEach(p => ln.node.style.removeProperty(p)); });
        if (copy) copy.style.removeProperty('--tunnel-copy');
        el.style.removeProperty('--tunnel-p'); el.style.removeProperty('--tunnel-warp');
      },
    };
  });
})();
