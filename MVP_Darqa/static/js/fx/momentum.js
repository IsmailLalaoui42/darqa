/* DARQA FX : momentum + disintegrate
   Deux effets liés dans un seul module.

   A) momentum : cartes « messages de fraude » = corps rigides (position, vitesse, angle, vitesse angulaire)
      dans une arène bornée ; glisser-lancer avec ressort au point de saisie, inertie, collisions douces.
   B) DarqaFX.disintegrate(element, { toward, duration, restore }) : l'élément est redessiné sur un canevas
      depuis ses styles calculés, échantillonné en blocs carrés (mosaïque de pixels) puis dissous en particules.

   Sources (principes reconstruits, aucun code copié) :
   - https://gsap.com/docs/v3/Plugins/InertiaPlugin/ : vitesse suivie pendant le glissé, puis décroissance
     par friction après le lâcher (modèle d'inertie).
   - https://github.com/benlenarts/Drag.Flick : option de friction qui règle la décélération après lâcher.
   - https://docs.rs/animato-physics/0.5.0/src/animato_physics/drag.rs.html : estimation de vitesse lissée sur les
     derniers événements du pointeur, seuil minimal avant d'enclencher l'inertie.
   - https://www.github.com/ZachSaucier/Disintegrate : le DOM est rastérisé sur un canevas puis chaque pixel
     échantillonné devient une particule animée avec une durée et un pourcentage de progression ; ici le
     rastériseur est remplacé par un redessin depuis les styles calculés (CSP : pas de html2canvas).
   - https://css-tricks.com/?p=274045 : lecture des couleurs d'un canevas pour fabriquer les particules.

   Intégration : voir le rapport / static/css/fx/momentum.css.
   Événement : 'fx:select' (bubbles) { detail: { msg, card } } sur l'arène.
   Après DarqaFX.disintegrate(card) résolu, une carte d'arène réapparaît seule après 610 ms. */
(() => {
  'use strict';
  const FX = window.DarqaFX;
  if (!FX) { console.error('momentum.js : core.js doit être chargé avant.'); return; }

  const TAU = Math.PI * 2;
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  const cardOwner = new WeakMap();           // carte -> instance d'arène

  /* ========================================================================
     A) MOMENTUM
     ======================================================================== */
  const STEP = 1 / 120;                      // pas physique fixe
  const LIN_DAMP = 1.5;                      // frottement linéaire (1/s)
  const ANG_DAMP = 1.9;
  const REST_WALL = 0.6, REST_PAIR = 0.5;
  const SPRING_K = 230, SPRING_C = 26;       // ressort de saisie
  const TAP_PX = 6;
  const SLEEP_V = 5, SLEEP_W = 0.05;

  function mountMomentum(host) {
    const cards = [...host.querySelectorAll('.fx-momentum__card')];
    const bodies = cards.map((el, i) => ({
      el, i, x: 0, y: 0, vx: 0, vy: 0, a: 0, om: 0, w: 200, h: 100,
      im: 1, iI: 1 / 6000, rad: 100, off: [0], r: 40, dead: false, held: false,
      z: 0, cx: [], cy: [], moved: false, dx: 0, dy: 0,
    }));
    const byEl = new Map(bodies.map(b => [b.el, b]));
    cards.forEach((c, i) => {
      c.style.setProperty('--fx-bob-d', (5200 + i * 377) + 'ms');
      c.style.setProperty('--fx-bob-delay', (-i * 610) + 'ms');
    });

    let W = 0, H = 0, live = false, destroyed = false, visible = true, awake = false, acc = 0, zTop = 1;
    let drag = null;
    const stats = { frames: 0, ms: 0, max: 0 };
    const stops = [];

    /* ----- mesure ----- */
    function measure(b) {
      b.w = b.el.offsetWidth || 200; b.h = b.el.offsetHeight || 100;
      b.r = b.h * 0.46;
      const span = Math.max(0, b.w / 2 - b.r);
      const n = Math.max(1, Math.ceil(span * 2 / (b.r * 1.15)) + 1);
      b.off = []; for (let k = 0; k < n; k++) b.off.push(n === 1 ? 0 : -span + (2 * span * k) / (n - 1));
      b.rad = Math.hypot(b.w, b.h) / 2;
      b.iI = 12 / (b.w * b.w + b.h * b.h);       // 1 / I, masse unitaire
    }

    /* ----- collisions ----- */
    function worldCircles(b) {
      const c = Math.cos(b.a), s = Math.sin(b.a);
      for (let k = 0; k < b.off.length; k++) { b.cx[k] = b.x + c * b.off[k]; b.cy[k] = b.y + s * b.off[k]; }
    }
    function contactWall(b, px, py, nx, ny, pen) {
      b.x += nx * pen; b.y += ny * pen;
      const rx = px - b.x, ry = py - b.y;
      const vx = b.vx - b.om * ry, vy = b.vy + b.om * rx;
      const vn = vx * nx + vy * ny;
      if (vn >= 0) return;
      const rn = rx * ny - ry * nx;
      const e = -vn > 60 ? REST_WALL : 0;
      const j = -(1 + e) * vn / (b.im + rn * rn * b.iI);
      b.vx += nx * j * b.im; b.vy += ny * j * b.im; b.om += rn * j * b.iI;
      if (-vn > 180) b.om += (Math.random() - 0.5) * 1.6 * Math.min(1, -vn / 900);   // petit coup de poignet
    }
    function contactPair(A, B, nx, ny, pen, px, py) {
      const tot = A.im + B.im, corr = Math.max(pen - 0.3, 0) * 0.8;
      A.x -= nx * corr * A.im / tot; A.y -= ny * corr * A.im / tot;
      B.x += nx * corr * B.im / tot; B.y += ny * corr * B.im / tot;
      const rAx = px - A.x, rAy = py - A.y, rBx = px - B.x, rBy = py - B.y;
      const vAx = A.vx - A.om * rAy, vAy = A.vy + A.om * rAx;
      const vBx = B.vx - B.om * rBy, vBy = B.vy + B.om * rBx;
      const vn = (vBx - vAx) * nx + (vBy - vAy) * ny;
      if (vn >= 0) return;
      const rnA = rAx * ny - rAy * nx, rnB = rBx * ny - rBy * nx;
      const e = -vn > 60 ? REST_PAIR : 0;
      const j = -(1 + e) * vn / (A.im + B.im + rnA * rnA * A.iI + rnB * rnB * B.iI);
      A.vx -= nx * j * A.im; A.vy -= ny * j * A.im; A.om -= rnA * j * A.iI;
      B.vx += nx * j * B.im; B.vy += ny * j * B.im; B.om += rnB * j * B.iI;
    }
    function collide() {
      for (const b of bodies) {
        if (b.dead) continue;
        worldCircles(b);
        for (let k = 0; k < b.off.length; k++) {
          const x = b.cx[k], y = b.cy[k], r = b.r * 1.12;   // coins arrondis : un peu de marge contre les murs
          if (x - r < 0) contactWall(b, x - r, y, 1, 0, r - x);
          else if (x + r > W) contactWall(b, x + r, y, -1, 0, x + r - W);
          if (y - r < 0) contactWall(b, x, y - r, 0, 1, r - y);
          else if (y + r > H) contactWall(b, x, y + r, 0, -1, y + r - H);
        }
      }
      for (let i = 0; i < bodies.length; i++) {
        const A = bodies[i]; if (A.dead) continue;
        for (let j = i + 1; j < bodies.length; j++) {
          const B = bodies[j]; if (B.dead) continue;
          const dx = B.x - A.x, dy = B.y - A.y, rr = A.rad + B.rad;
          if (dx * dx + dy * dy > rr * rr) continue;
          worldCircles(A); worldCircles(B);
          for (let p = 0; p < A.off.length; p++) {
            for (let q = 0; q < B.off.length; q++) {
              const ex = B.cx[q] - A.cx[p], ey = B.cy[q] - A.cy[p], s = A.r + B.r;
              const d2 = ex * ex + ey * ey;
              if (d2 >= s * s) continue;
              const d = Math.sqrt(d2) || 0.0001;
              const nx = ex / d, ny = ey / d;
              contactPair(A, B, nx, ny, s - d, A.cx[p] + nx * A.r, A.cy[p] + ny * A.r);
              worldCircles(A); worldCircles(B);
            }
          }
        }
      }
    }

    /* ----- pas de simulation ----- */
    function step(dt) {
      const ld = Math.exp(-LIN_DAMP * dt), ad = Math.exp(-ANG_DAMP * dt);
      for (const b of bodies) {
        if (b.dead) continue;
        if (b.held && drag) {
          const c = Math.cos(b.a), s = Math.sin(b.a);
          const gx = b.x + c * b.dx - s * b.dy, gy = b.y + s * b.dx + c * b.dy;      // point saisi, repère monde
          let ex = drag.px - gx, ey = drag.py - gy;
          const el = Math.hypot(ex, ey); if (el > 520) { ex *= 520 / el; ey *= 520 / el; }
          const fx = SPRING_K * ex - SPRING_C * b.vx, fy = SPRING_K * ey - SPRING_C * b.vy;
          b.vx += fx * dt; b.vy += fy * dt;
          const rx = gx - b.x, ry = gy - b.y;
          b.om += ((rx * fy - ry * fx) * b.iI - 36 * b.a - 7 * b.om) * dt;           // couple + rappel de l'angle
          b.om = clamp(b.om, -12, 12);
        } else {
          b.vx *= ld; b.vy *= ld; b.om *= ad;
        }
        b.x += b.vx * dt; b.y += b.vy * dt; b.a += b.om * dt;
        b.a = clamp(b.a, -TAU, TAU);
      }
      collide(); collide();
    }
    function settled() {
      if (drag) return false;
      for (const b of bodies) {
        if (b.dead) continue;
        if (Math.abs(b.vx) > SLEEP_V || Math.abs(b.vy) > SLEEP_V || Math.abs(b.om) > SLEEP_W) return false;
      }
      return true;
    }

    /* ----- rendu ----- */
    function render() {
      for (const b of bodies) {
        if (b.dead) continue;
        b.el.style.transform = `translate3d(${(b.x - b.w / 2).toFixed(2)}px,${(b.y - b.h / 2).toFixed(2)}px,0) rotate(${b.a.toFixed(4)}rad)`;
      }
    }

    const loop = FX.loop(dt => {
      const t0 = performance.now();
      acc += dt;
      let n = 0;
      while (acc >= STEP && n < 6) { step(STEP); acc -= STEP; n++; }
      if (n === 6) acc = 0;
      render();
      if (settled()) {
        for (const b of bodies) { b.vx = b.vy = b.om = 0; }
        awake = false; loop.stop();
      }
      const ms = performance.now() - t0;
      stats.frames++; stats.ms += ms; if (ms > stats.max) stats.max = ms;
    });
    function wake() {
      if (!live || destroyed) return;
      awake = true; acc = 0;
      if (visible) loop.start();
    }

    /* ----- disposition initiale ----- */
    function place() {
      const narrow = W < 520, cols = narrow ? 2 : 3, rows = Math.ceil(bodies.length / cols);
      const cw = W / cols, ch = H / rows;
      bodies.forEach((b, i) => {
        const c = i % cols, r = Math.floor(i / cols);
        b.x = cw * (c + 0.5) + (Math.random() - 0.5) * cw * 0.22;
        b.y = ch * (r + 0.5) + (Math.random() - 0.5) * ch * 0.22;
        b.a = (Math.random() - 0.5) * 0.16; b.vx = b.vy = b.om = 0; b.dead = false;
      });
      for (let k = 0; k < 160; k++) step(1 / 60);          // dégagement des chevauchements
      bodies.forEach(b => { b.vx = b.vy = b.om = 0; });
      render();
    }

    function layout() {
      const w = host.clientWidth, h = host.clientHeight;
      if (!w || !h) return;
      bodies.forEach(measure);
      if (!W) { W = w; H = h; place(); host.classList.add('is-ready'); return; }
      const sx = w / W, sy = h / H;
      W = w; H = h;
      if (sx !== 1 || sy !== 1) bodies.forEach(b => { b.x *= sx; b.y *= sy; });
      for (let k = 0; k < 6; k++) collide();
      render(); wake();
    }

    /* ----- entrées ----- */
    function toArena(e) {
      const r = host.getBoundingClientRect();
      return { x: e.clientX - r.left - host.clientLeft, y: e.clientY - r.top - host.clientTop };
    }
    function impulse(b, from, speed) {
      let dx = b.x - from.x, dy = b.y - from.y, d = Math.hypot(dx, dy);
      if (d < 6) { const t = Math.random() * TAU; dx = Math.cos(t); dy = Math.sin(t) - 0.4; d = Math.hypot(dx, dy); }
      dx /= d; dy /= d;
      b.vx += dx * speed; b.vy += dy * speed;
      b.om += (Math.random() < 0.5 ? -1 : 1) * (1.2 + Math.random() * 1.6) + (from.x - b.x) * dy * 0.006;
      wake();
    }
    function onDown(e) {
      if (!live || drag || (e.pointerType === 'mouse' && e.button !== 0)) return;
      const b = byEl.get(e.currentTarget); if (!b || b.dead) return;
      b.moved = false; b.el._fxDown = null;
      try { b.el.setPointerCapture(e.pointerId); } catch (_) {}
      const p = toArena(e);
      const c = Math.cos(b.a), s = Math.sin(b.a), ox = p.x - b.x, oy = p.y - b.y;
      b.dx = ox * c + oy * s; b.dy = -ox * s + oy * c;           // décalage de saisie dans le repère du corps
      b.held = true; b.im = 0.45; b.z = ++zTop; b.el.style.zIndex = b.z;
      b.el.classList.add('is-grabbing');
      b.el._fxDown = p;
      drag = { b, id: e.pointerId, sx: e.clientX, sy: e.clientY, px: p.x, py: p.y, samples: [{ t: e.timeStamp, x: p.x, y: p.y }] };
      wake();
    }
    function onMove(e) {
      if (!drag || e.pointerId !== drag.id) return;
      const p = toArena(e);
      drag.px = p.x; drag.py = p.y;
      if (!drag.b.moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) >= TAP_PX) drag.b.moved = true;
      const sm = drag.samples; sm.push({ t: e.timeStamp, x: p.x, y: p.y });
      while (sm.length > 2 && e.timeStamp - sm[0].t > 120) sm.shift();
    }
    function release(e, fling) {
      if (!drag || (e && e.pointerId !== drag.id)) return;
      const { b, samples } = drag; drag = null;
      b.held = false; b.im = 1; b.el.classList.remove('is-grabbing');
      try { b.el.releasePointerCapture(e.pointerId); } catch (_) {}
      if (fling && b.moved) {
        const last = samples[samples.length - 1];
        let first = samples[0];
        for (const s of samples) if (last.t - s.t <= 80) { first = s; break; }
        const span = last.t - first.t;
        let vx = 0, vy = 0;
        if (span >= 8 && e.timeStamp - last.t < 90) { vx = (last.x - first.x) / span * 1000; vy = (last.y - first.y) / span * 1000; }
        const sp = Math.hypot(vx, vy), cap = 3000;
        if (sp > cap) { vx *= cap / sp; vy *= cap / sp; }
        const c = Math.cos(b.a), s = Math.sin(b.a);
        const rx = c * b.dx - s * b.dy, ry = s * b.dx + c * b.dy;     // bras de levier monde
        const spin = (rx * vy - ry * vx) / (rx * rx + ry * ry + 2500) * 0.45;
        if (sp > 40) { b.vx = vx; b.vy = vy; b.om = b.om * 0.5 + clamp(spin, -9, 9); }
        else { b.vx *= 0.3; b.vy *= 0.3; }
      } else { b.vx *= 0.2; b.vy *= 0.2; b.om *= 0.3; }
      wake();
    }
    const onUp = e => release(e, true);
    const onCancel = e => release(e, false);

    function onClick(e) {
      const card = e.currentTarget, b = byEl.get(card);
      if (b && b.moved) { b.moved = false; e.preventDefault(); e.stopImmediatePropagation(); return; }   // fin de glissé, pas une sélection
      if (b && live && !b.dead) {
        const from = e.detail > 0 && card._fxDown ? card._fxDown : { x: b.x, y: b.y };
        impulse(b, from, 340);
      }
      host.dispatchEvent(new CustomEvent('fx:select', { bubbles: true, detail: { msg: card.dataset.msg, card } }));
    }

    cards.forEach(c => {
      c.addEventListener('pointerdown', onDown);
      c.addEventListener('pointermove', onMove);
      c.addEventListener('pointerup', onUp);
      c.addEventListener('pointercancel', onCancel);
      c.addEventListener('click', onClick);
    });

    /* ----- API interne (désintégration / réapparition) ----- */
    const inst = {
      kill(el) { const b = byEl.get(el); if (b) { b.dead = true; b.held = false; if (drag && drag.b === b) drag = null; } },
      respawn(el) {
        if (destroyed) return;
        const b = byEl.get(el); if (!b) return;
        b.dead = false;
        if (live && W) {
          measure(b);
          let best = null, bestScore = -1;
          for (let k = 0; k < 48; k++) {
            const x = b.w / 2 + Math.random() * Math.max(1, W - b.w), y = b.h / 2 + Math.random() * Math.max(1, H - b.h);
            let score = Infinity;
            for (const o of bodies) if (o !== b && !o.dead) score = Math.min(score, Math.hypot((x - o.x) / (b.w + o.w), (y - o.y) / (b.h + o.h) * 1.6));
            if (score > bestScore) { bestScore = score; best = { x, y }; }
          }
          b.x = best.x; b.y = best.y; b.a = (Math.random() - 0.5) * 0.4; b.vx = b.vy = b.om = 0;
          el.style.transform = `translate3d(${(b.x - b.w / 2).toFixed(2)}px,${(b.y - b.h / 2).toFixed(2)}px,0) rotate(${b.a.toFixed(4)}rad)`;
        }
        el.style.visibility = '';
        el.classList.remove('fx-momentum__card--spawn');
        void el.offsetWidth;
        el.classList.add('fx-momentum__card--spawn');
        setTimeout(() => el.classList.remove('fx-momentum__card--spawn'), 420);
        if (live) { collide(); render(); wake(); }
      },
    };
    cards.forEach(c => cardOwner.set(c, inst));

    /* ----- mode vivant / statique (mouvement réduit) ----- */
    function goLive() {
      if (live || destroyed) return;
      live = true; W = 0; H = 0;
      host.classList.add('is-live');
      layout();
    }
    function goStatic() {
      live = false; loop.stop(); awake = false; drag = null;
      host.classList.remove('is-live', 'is-ready');
      bodies.forEach(b => { b.held = false; b.el.style.transform = ''; b.el.style.zIndex = ''; b.el.classList.remove('is-grabbing'); });
    }
    function applyMode() { FX.reduced ? goStatic() : goLive(); }
    applyMode();
    FX.onReducedChange(() => { if (!destroyed) applyMode(); });

    stops.push(FX.onResize(host, () => { if (live) layout(); }));
    cards.forEach(c => stops.push(FX.onResize(c, () => { if (live && W) { const b = byEl.get(c); const ow = b.w, oh = b.h; measure(b); if (ow !== b.w || oh !== b.h) { collide(); render(); } } })));
    stops.push(FX.whenVisible(host, () => { visible = true; if (awake) loop.start(); }, () => { visible = false; loop.stop(); }, '80px'));

    const api = {
      stats() { return { frames: stats.frames, avgMs: stats.frames ? stats.ms / stats.frames : 0, maxMs: stats.max, awake, running: loop.running }; },
      resetStats() { stats.frames = 0; stats.ms = 0; stats.max = 0; },
      bodies,
      destroy() {
        destroyed = true; loop.destroy(); stops.forEach(s => s());
        cards.forEach(c => {
          c.removeEventListener('pointerdown', onDown); c.removeEventListener('pointermove', onMove);
          c.removeEventListener('pointerup', onUp); c.removeEventListener('pointercancel', onCancel);
          c.removeEventListener('click', onClick); cardOwner.delete(c);
          c.style.transform = ''; c.style.zIndex = ''; c.style.visibility = '';
        });
        host.classList.remove('is-live', 'is-ready');
      },
    };
    host.fxMomentum = api;
    return api;
  }

  FX.register('momentum', el => mountMomentum(el));

  /* ========================================================================
     B) DISINTEGRATE
     ======================================================================== */
  const activeDis = new WeakMap();

  function roundRectPath(ctx, x, y, w, h, r) {            // r = [tl, tr, br, bl]
    const [tl, tr, br, bl] = r.map(v => clamp(v, 0, Math.min(w, h) / 2));
    ctx.beginPath();
    ctx.moveTo(x + tl, y); ctx.lineTo(x + w - tr, y); ctx.arcTo(x + w, y, x + w, y + tr, tr);
    ctx.lineTo(x + w, y + h - br); ctx.arcTo(x + w, y + h, x + w - br, y + h, br);
    ctx.lineTo(x + bl, y + h); ctx.arcTo(x, y + h, x, y + h - bl, bl);
    ctx.lineTo(x, y + tl); ctx.arcTo(x, y, x + tl, y, tl); ctx.closePath();
  }
  const rgba = (s) => { const [r, g, b, a] = FX.rgb(s); return { r, g, b, a, str: `rgba(${r},${g},${b},${a})` }; };

  /* Redessine l'élément (boîtes + mots) depuis ses styles calculés, dans le repère de L (boîte non transformée). */
  function drawTree(ctx, root, L) {
    const walk = (node) => {
      if (node.nodeType === 1) {
        const cs = getComputedStyle(node);
        if (cs.display === 'none' || cs.visibility === 'hidden') return;
        box(node, cs);
        node.childNodes.forEach(walk);
      } else if (node.nodeType === 3) text(node);
    };
    const box = (node, cs) => {
      const r = node.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) return;
      const x = r.left - L.left, y = r.top - L.top, w = r.width, h = r.height;
      const rad = [cs.borderTopLeftRadius, cs.borderTopRightRadius, cs.borderBottomRightRadius, cs.borderBottomLeftRadius].map(parseFloat);
      const bg = rgba(cs.backgroundColor);
      if (bg.a > 0.01) { roundRectPath(ctx, x, y, w, h, rad); ctx.fillStyle = bg.str; ctx.fill(); }
      const bt = parseFloat(cs.borderTopWidth) || 0, bb = parseFloat(cs.borderBottomWidth) || 0;
      const bl = parseFloat(cs.borderLeftWidth) || 0, brr = parseFloat(cs.borderRightWidth) || 0;
      const side = rgba(cs.borderLeftColor);
      if (Math.max(bl, brr, bb) > 0 && side.a > 0.01) {
        const bw = Math.max(bl, brr, bb);
        roundRectPath(ctx, x + bw / 2, y + bw / 2, w - bw, h - bw, rad.map(v => v - bw / 2));
        ctx.lineWidth = bw; ctx.strokeStyle = side.str; ctx.stroke();
      }
      const top = rgba(cs.borderTopColor);
      if (bt > 0 && top.a > 0.01) {                         // liseré supérieur (rim), plus clair
        ctx.fillStyle = top.str;
        ctx.fillRect(x + rad[0] * 0.6, y, w - rad[0] * 0.6 - rad[1] * 0.6, bt);
      }
    };
    const text = (node) => {
      const src = node.nodeValue; if (!src || !src.trim()) return;
      const pe = node.parentElement; if (!pe) return;
      const cs = getComputedStyle(pe);
      if (cs.visibility === 'hidden') return;
      ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      if ('letterSpacing' in ctx) ctx.letterSpacing = cs.letterSpacing === 'normal' ? '0px' : cs.letterSpacing;
      ctx.fillStyle = rgba(cs.color).str; ctx.textBaseline = 'alphabetic';
      const pr = pe.getBoundingClientRect(), tt = cs.textTransform, range = document.createRange(), re = /\S+/g;
      let m;
      while ((m = re.exec(src))) {
        range.setStart(node, m.index); range.setEnd(node, m.index + m[0].length);
        const rc = range.getClientRects()[0]; if (!rc || rc.top >= pr.bottom - 1) continue;   // lignes coupées par line-clamp
        let word = m[0];
        if (tt === 'uppercase') word = word.toUpperCase(); else if (tt === 'lowercase') word = word.toLowerCase();
        const asc = ctx.measureText(word).fontBoundingBoxAscent;
        ctx.fillText(word, rc.left - L.left, rc.top - L.top + (asc || rc.height * 0.8));
      }
    };
    walk(root);
  }

  /* Rastérise l'élément puis l'échantillonne en blocs B x B. */
  function sampleElement(el, B0) {
    const cs = getComputedStyle(el);
    const rv = el.getBoundingClientRect();
    if (rv.width < 2 || rv.height < 2) return null;
    let ang = 0;
    try { if (cs.transform !== 'none') { const m = new DOMMatrix(cs.transform); ang = Math.atan2(m.b, m.a); } } catch (_) {}
    const st = el.style, saved = [st.transform, st.translate, st.rotate, st.scale, st.animation];
    st.transform = 'none'; st.translate = 'none'; st.rotate = 'none'; st.scale = 'none'; st.animation = 'none';
    const L = el.getBoundingClientRect();
    const cw = Math.ceil(rv.width) + 2, ch = Math.ceil(rv.height) + 2;
    const cv = document.createElement('canvas'); cv.width = cw; cv.height = ch;
    const ctx = cv.getContext('2d', { willReadFrequently: true });
    ctx.translate(cw / 2, ch / 2); ctx.rotate(ang); ctx.translate(-L.width / 2, -L.height / 2);
    drawTree(ctx, el, L);
    [st.transform, st.translate, st.rotate, st.scale, st.animation] = saved;
    const B = Math.max(B0, Math.ceil(Math.sqrt(cw * ch / 6500)));
    const data = ctx.getImageData(0, 0, cw, ch).data;
    const bx = Math.ceil(cw / B), by = Math.ceil(ch / B);
    const out = { B, rv, list: [] };
    for (let j = 0; j < by; j++) for (let i = 0; i < bx; i++) {
      let sa = 0, sr = 0, sg = 0, sb = 0, cnt = 0;
      const x1 = Math.min(cw, (i + 1) * B), y1 = Math.min(ch, (j + 1) * B);
      for (let y = j * B; y < y1; y++) for (let x = i * B; x < x1; x++) {
        const k = (y * cw + x) * 4, a = data[k + 3]; cnt++;
        if (a) { sa += a; sr += data[k] * a; sg += data[k + 1] * a; sb += data[k + 2] * a; }
      }
      const cov = sa / (cnt * 255);
      if (cov < 0.12) continue;
      out.list.push(i * B, j * B, Math.round(sr / sa), Math.round(sg / sa), Math.round(sb / sa), Math.min(255, Math.round(cov * 255 * 1.6)));
    }
    return out;
  }

  function fadeOnly(el) {
    return new Promise(res => {
      const prev = el.style.transition;
      el.style.transition = 'opacity 233ms linear';
      requestAnimationFrame(() => {
        el.style.opacity = '0';
        setTimeout(() => { el.style.visibility = 'hidden'; el.style.opacity = ''; el.style.transition = prev; res(); }, 245);
      });
    });
  }

  function runDisintegrate(el, o) {
    return new Promise(resolve => {
      const duration = o.duration > 0 ? o.duration : 1597;
      const narrow = FX.coarse || innerWidth < 640;
      const s = sampleElement(el, narrow ? 6 : 4);
      if (!s || !s.list.length) { el.style.visibility = 'hidden'; resolve(); return; }
      const { B, rv } = s;
      const n = s.list.length / 6;
      const cx = rv.left + rv.width / 2, cy = rv.top + rv.height / 2;
      const tw = o.toward && isFinite(o.toward.x) && isFinite(o.toward.y) ? o.toward : { x: cx + 320, y: cy - 280 };
      let dirx = tw.x - cx, diry = tw.y - cy; const dist = Math.hypot(dirx, diry) || 1; dirx /= dist; diry /= dist;
      const travel = Math.min(dist, 520) * 0.62 + 36;

      /* boîte du canevas : élément + trajet vers la cible + marge de turbulence */
      const M = 90, sx = dirx * travel * 1.05, sy = diry * travel * 1.05;
      let bl = Math.min(rv.left, rv.left + sx) - M, bt = Math.min(rv.top, rv.top + sy) - M;
      let br = Math.max(rv.right, rv.right + sx) + M, bb = Math.max(rv.bottom, rv.bottom + sy) + M;
      bl = Math.max(bl, 0); bt = Math.max(bt, 0); br = Math.min(br, innerWidth); bb = Math.min(bb, innerHeight);
      if (br - bl < rv.width || bb - bt < rv.height) { bl = rv.left; bt = rv.top; br = rv.right; bb = rv.bottom; }
      const Ow = Math.ceil(br - bl), Oh = Math.ceil(bb - bt);
      const d = FX.dpr(2);
      const cv = document.createElement('canvas');
      cv.className = 'fx-dis'; cv.setAttribute('aria-hidden', 'true');
      cv.width = Math.round(Ow * d); cv.height = Math.round(Oh * d);
      cv.style.left = bl + 'px'; cv.style.top = bt + 'px'; cv.style.width = Ow + 'px'; cv.style.height = Oh + 'px';
      const ctx = cv.getContext('2d');
      ctx.setTransform(d, 0, 0, d, 0, 0);

      /* tableaux typés */
      const X0 = new Float32Array(n), Y0 = new Float32Array(n), ST = new Float32Array(n), LF = new Float32Array(n);
      const P1 = new Float32Array(n), P2 = new Float32Array(n), PW = new Float32Array(n), TA = new Float32Array(n);
      const AL = new Uint8Array(n), EM = new Uint8Array(n), BK = new Uint16Array(n);
      const X = new Float32Array(n), Y = new Float32Array(n), S = new Float32Array(n), A = new Float32Array(n), U = new Float32Array(n);
      const ox = rv.left - bl - 1, oy = rv.top - bt - 1;          // origine de l'image source dans le canevas
      let pmin = Infinity, pmax = -Infinity;
      const proj = new Float32Array(n);
      const buckets = new Map(), bsum = [];
      for (let i = 0; i < n; i++) {
        const k = i * 6, x = s.list[k] + ox, y = s.list[k + 1] + oy;
        X0[i] = x; Y0[i] = y; AL[i] = s.list[k + 5];
        const p = (x + B / 2 - (cx - bl)) * dirx + (y + B / 2 - (cy - bt)) * diry;
        proj[i] = p; if (p < pmin) pmin = p; if (p > pmax) pmax = p;
        const r = s.list[k + 2], g = s.list[k + 3], b = s.list[k + 4], key = (r >> 3) << 10 | (g >> 3) << 5 | (b >> 3);
        let bi = buckets.get(key);
        if (bi === undefined) { bi = bsum.length; buckets.set(key, bi); bsum.push([0, 0, 0, 0]); }
        const q = bsum[bi]; q[0] += r; q[1] += g; q[2] += b; q[3]++; BK[i] = bi;
      }
      const bstyle = bsum.map(q => `rgb(${Math.round(q[0] / q[3])},${Math.round(q[1] / q[3])},${Math.round(q[2] / q[3])})`);
      const span = Math.max(1, pmax - pmin);
      for (let i = 0; i < n; i++) {
        const sweep = 1 - (proj[i] - pmin) / span;                     // 0 = bord tourné vers la cible, part en premier
        const gx = X0[i] / B, gy = Y0[i] / B;
        const noise = 0.5 + 0.5 * Math.sin(gx * 0.93 + gy * 1.31 + Math.sin(gy * 0.71 + gx * 0.37) * 2.1);
        const delay = 0.62 * sweep + 0.38 * (0.55 * noise + 0.45 * Math.random());
        ST[i] = delay * 0.55; LF[i] = 0.36 + Math.random() * 0.09;
        P1[i] = Math.random() * TAU; P2[i] = Math.random() * TAU; PW[i] = 0.6 + Math.random() * 0.8; TA[i] = 0.5 + Math.random();
        const rnd = Math.random(); EM[i] = rnd < 0.2 ? 1 : rnd < 0.27 ? 2 : 0;
      }
      /* tri par seau de couleur (compteur) pour ne changer fillStyle que rarement */
      const nb = bstyle.length, cntB = new Uint32Array(nb + 1);
      for (let i = 0; i < n; i++) cntB[BK[i] + 1]++;
      for (let b = 0; b < nb; b++) cntB[b + 1] += cntB[b];
      const order = new Uint32Array(n); for (let i = 0; i < n; i++) order[cntB[BK[i]]++] = i;
      const embers1 = [], embers2 = [];
      for (let i = 0; i < n; i++) { if (EM[i] === 1) embers1.push(i); else if (EM[i] === 2) embers2.push(i); }
      const cAcc = FX.color('--accent', 1), cCore = FX.color('--accent-core', 1);

      /* bascule : on masque l'élément et on pose le canevas dans la même image */
      el.style.visibility = 'hidden';
      document.body.appendChild(cv);

      const rec = { particles: n, block: B, frames: 0, ms: 0, max: 0 };
      disintegrate.last = rec;
      let t0 = 0, done = false, raf = 0, timer = 0;
      const finish = () => {
        if (done) return; done = true; cancelAnimationFrame(raf); clearTimeout(timer);
        cv.remove(); if (o.restore) el.style.visibility = ''; resolve();
      };
      const frame = (now) => {
        if (done) return;
        if (!t0) t0 = now;
        const T = (now - t0) / duration;
        if (T >= 1) { finish(); return; }
        const c0 = performance.now();
        for (let i = 0; i < n; i++) {
          let u = (T - ST[i]) / LF[i]; u = u < 0 ? 0 : u > 1 ? 1 : u;
          U[i] = u;
          if (u <= 0) { X[i] = X0[i]; Y[i] = Y0[i]; S[i] = B; A[i] = AL[i] / 255; continue; }
          if (u >= 1) { A[i] = 0; continue; }
          const e = Math.pow(u, 1.7);
          const a = X0[i] * 0.017 + P1[i] + u * 2.4, b = Y0[i] * 0.021 + P2[i] - u * 1.9;
          const k = 2600 * Math.pow(u, 1.2) * TA[i] * (B / 4);
          const tx = 0.021 * Math.sin(a) * Math.cos(b) * k, ty = -0.017 * Math.cos(a) * Math.sin(b) * k;
          X[i] = X0[i] + dirx * travel * PW[i] * e + tx;
          Y[i] = Y0[i] + diry * travel * PW[i] * e + ty - 18 * u * u;
          S[i] = B * (1 - 0.8 * Math.pow(u, 1.3));
          A[i] = (1 - Math.pow(u, 1.4)) * AL[i] / 255;
        }
        ctx.clearRect(0, 0, Ow, Oh);
        let cur = -1;
        for (let q = 0; q < n; q++) {
          const i = order[q];
          if (A[i] <= 0.01 || (EM[i] && U[i] > 0.18)) continue;
          const bk = BK[i]; if (bk !== cur) { ctx.fillStyle = bstyle[bk]; cur = bk; }
          ctx.globalAlpha = A[i];
          const sz = S[i];
          ctx.fillRect(Math.round(X[i] * d) / d, Math.round(Y[i] * d) / d, sz, sz);
        }
        for (let pass = 0; pass < 2; pass++) {
          const list = pass ? embers2 : embers1; ctx.fillStyle = pass ? cCore : cAcc;
          for (let q = 0; q < list.length; q++) {
            const i = list[q]; if (U[i] <= 0.18 || A[i] <= 0.01) continue;
            ctx.globalAlpha = Math.min(1, A[i] * 1.5);
            const sz = S[i] * 0.9;
            ctx.fillRect(Math.round(X[i] * d) / d, Math.round(Y[i] * d) / d, sz, sz);
          }
        }
        ctx.globalAlpha = 1;
        const ms = performance.now() - c0;
        rec.frames++; rec.ms += ms; if (ms > rec.max) rec.max = ms; rec.avg = rec.ms / rec.frames;
        raf = requestAnimationFrame(frame);
      };
      frame(performance.now());                                  // première image synchrone : pas de trou visuel
      if (!done) timer = setTimeout(finish, duration + 700);      // filet : onglet masqué
    });
  }

  function disintegrate(el, options) {
    if (!(el instanceof Element)) return Promise.resolve();
    if (activeDis.has(el)) return activeDis.get(el);
    const o = options || {};
    const owner = cardOwner.get(el);
    if (owner) owner.kill(el);
    const p = (FX.reduced ? fadeOnly(el) : runDisintegrate(el, o)).then(() => {
      activeDis.delete(el);
      if (o.restore) el.style.visibility = '';
      if (owner) setTimeout(() => owner.respawn(el), 610);
    });
    activeDis.set(el, p);
    return p;
  }
  FX.disintegrate = disintegrate;
})();
