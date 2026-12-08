/* DARQA FX · liquid : révélation liquide sous le pointeur + loupe (« ce qu'un attaquant voit »).
   Une goutte gluante (tête déformable + traîne de gouttelettes) découpe, dans un canvas 2D,
   un calque « plan technique » mis en cache : grille fine + texte mono lu dans <pre class="fx-liquid__src">.
   À l'intérieur de la goutte, le calque est agrandi autour du centre (loupe) et bordé d'un liseré.

   Sources (principes reconstruits, aucun code copié) :
   - https://jamie-wong.com/2014/08/19/metaballs-and-marching-squares
     champ de metaballes sommé, seuil d'iso-contour, marching squares avec interpolation linéaire sur les arêtes.
   - https://theorangeduck.com/page/spring-roll-call
     ressorts amortis en forme fermée (critique et sous-amorti), paramétrés par demi-vie, stables quel que soit dt.
   - https://tympanus.net/codrops/2019/10/23/making-gooey-image-hover-effects-with-three-js/
     principe du calque caché révélé par un masque organique sous un curseur lissé.
   - https://shuntksh.pages.dev/blog/202601/metaball-marching-squares
     échantillonner le champ uniquement dans la boîte englobante des gouttes, tableaux typés réutilisés.

   Options (data-*) : data-radius (px, défaut 120 bureau / 90 mobile), data-lens (grossissement, défaut 1.1),
   data-tail (nombre de gouttelettes de traîne, 0 à 5, défaut 5).
   Événement : 'fx-liquid:active' (bubbles) sur l'élément, detail { active: bool }. */
(() => {
  'use strict';
  const FX = window.DarqaFX;
  if (!FX) return;

  const LN2 = Math.LN2;
  const K = 1.75;                      // rayon d'influence / rayon visible d'une goutte
  const T = (1 - 1 / (K * K)) ** 2;    // seuil : une goutte isolée a son contour à son rayon visible
  const TAIL = [0.74, 0.6, 0.48, 0.38, 0.3];
  const MINOR = 22, MAJOR = 88, LINE_H = 22, FONT_PX = 13;

  /* ---------- ressorts en forme fermée ---------- */
  function crit(o, kx, kv, goal, hl, dt) {
    const y = 2 * LN2 / Math.max(hl, 1e-4), j0 = o[kx] - goal, j1 = o[kv] + j0 * y, e = Math.exp(-y * dt);
    o[kx] = e * (j0 + j1 * dt) + goal;
    o[kv] = e * (o[kv] - j1 * y * dt);
  }
  function under(o, kx, kv, goal, f, z, dt) {
    const w0 = 2 * Math.PI * f, y = z * w0, w = w0 * Math.sqrt(1 - z * z);
    const A = o[kx] - goal, B = (o[kv] + y * A) / w, e = Math.exp(-y * dt), c = Math.cos(w * dt), s = Math.sin(w * dt);
    o[kx] = e * (A * c + B * s) + goal;
    o[kv] = e * ((w * B - y * A) * c - (y * B + w * A) * s);
  }
  /* ---------- courbe cubic-bezier(0.22,1,0.36,1) ---------- */
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const fx = t => ((ax * t + bx) * t + cx) * t, fy = t => ((ay * t + by) * t + cy) * t;
    const dfx = t => (3 * ax * t + 2 * bx) * t + cx;
    return x => {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i++) {
        const err = fx(t) - x, d = dfx(t);
        if (Math.abs(err) < 1e-6) return fy(t);
        if (Math.abs(d) < 1e-6) break;
        t -= err / d;
      }
      let lo = 0, hi = 1; t = x;
      for (let i = 0; i < 24; i++) { if (fx(t) < x) lo = t; else hi = t; t = (lo + hi) / 2; }
      return fy(t);
    };
  }
  const ease = bezier(0.22, 1, 0.36, 1);

  /* Ligne du <pre> : préfixe + mots en capitales finaux (ABSENT, PERMISSIF, POSSIBLE…) */
  function parseLine(l) {
    const m = l.match(/^(.*?\S)?(\s{2,})([A-ZÀ-ÖØ-Þ]{3,}(?: [A-ZÀ-ÖØ-Þ]{3,})*)$/);
    if (!m) return { pre: l, caps: '' };
    return { pre: (m[1] || '') + m[2], caps: m[3] };
  }

  FX.register('liquid', (el, opts) => {
    const host = el.parentElement || el;
    const src = el.querySelector('.fx-liquid__src');
    const raw = (src ? src.textContent : '').replace(/\r/g, '').split('\n').map(l => l.replace(/\s+$/, ''));
    while (raw.length && !raw[0]) raw.shift();
    while (raw.length && !raw[raw.length - 1]) raw.pop();
    const lines = raw.map(parseLine);

    const canvas = document.createElement('canvas');
    canvas.className = 'fx-liquid__canvas';
    canvas.setAttribute('aria-hidden', 'true');
    el.appendChild(canvas);
    const layer = document.createElement('canvas');

    const lensMax = Math.min(1.25, Math.max(1, parseFloat(opts.lens) || 1.1));
    const tailN = Math.max(0, Math.min(TAIL.length, opts.tail !== undefined ? parseInt(opts.tail, 10) || 0 : TAIL.length));

    /* couleurs et police lues une fois (jetons) */
    const C = {};
    let fontMono = 'monospace';
    function readTokens() {
      C.bg2 = FX.color('--bg-2');
      C.minor = FX.color('--line', 0.045);
      C.major = FX.color('--line', 0.09);
      C.cross = FX.color('--line-strong', 0.3);
      C.text = FX.color('--fg-faint');
      C.note = FX.color('--fg-faint', 0.55);
      C.accent = FX.color('--accent');
      C.core = FX.rgb('--accent-core');
      C.bg = FX.rgb('--bg');
      fontMono = getComputedStyle(el).getPropertyValue('--font-mono').trim() || 'monospace';
    }
    const coreA = a => `rgba(${C.core[0]},${C.core[1]},${C.core[2]},${a})`;
    const bgA = a => `rgba(${C.bg[0]},${C.bg[1]},${C.bg[2]},${a})`;

    /* ---------- état ---------- */
    let ctx = null, W = 1, H = 1, ls = 1, R = 120, cs = 5;
    let dead = false, visible = false, hovering = false, touching = false;
    let wanderMode = FX.coarse;
    let clock = 0, wclock = 0, releaseAt = -10, active = false;
    let ptrCX = 0, ptrCY = 0, tgtX = 0, tgtY = 0;
    const head = { x: 0, y: 0, vx: 0, vy: 0 };
    const tail = TAIL.slice(0, tailN).map(f => ({ x: 0, y: 0, vx: 0, vy: 0, f }));
    const shape = { s: 0, sv: 0, c2: 1, s2: 0, a2: 0.012, a3: 0.008 };
    const pres = { v: 0, from: 0, to: 0, t0: 0 };
    let dirty = null;

    function tween(to) {
      if (pres.to === to && clock - pres.t0 < 0.377) return;
      pres.from = pres.v; pres.to = to; pres.t0 = clock;
    }
    function emit(on) {
      if (on === active) return;
      active = on;
      el.dispatchEvent(new CustomEvent('fx-liquid:active', { bubbles: true, detail: { active: on } }));
    }
    function snapTo(x, y) {
      head.x = x; head.y = y; head.vx = head.vy = 0;
      tail.forEach(b => { b.x = x; b.y = y; b.vx = b.vy = 0; });
      shape.s = shape.sv = 0;
    }

    /* ---------- calque « plan technique » (rendu au redimensionnement seulement) ---------- */
    function renderLayer() {
      const area = W * H;
      ls = Math.min(2, FX.dpr(2) * lensMax);
      if (area * ls * ls > 7.5e6) ls = Math.max(1, Math.sqrt(7.5e6 / area));
      layer.width = Math.ceil(W * ls); layer.height = Math.ceil(H * ls);
      const g = layer.getContext('2d');
      g.setTransform(ls, 0, 0, ls, 0, 0);
      g.fillStyle = C.bg2; g.fillRect(0, 0, W, H);
      const hp = 0.5 / ls;
      g.lineWidth = 1 / ls;
      const grid = (step, color, skip) => {
        g.beginPath();
        for (let x = 0; x <= W; x += step) if (!skip || x % skip) { g.moveTo(x + hp, 0); g.lineTo(x + hp, H); }
        for (let y = 0; y <= H; y += step) if (!skip || y % skip) { g.moveTo(0, y + hp); g.lineTo(W, y + hp); }
        g.strokeStyle = color; g.stroke();
      };
      grid(MINOR, C.minor, MAJOR);
      grid(MAJOR, C.major, 0);
      g.beginPath();
      for (let x = 0; x <= W; x += MAJOR) for (let y = 0; y <= H; y += MAJOR) {
        g.moveTo(x - 4, y + hp); g.lineTo(x + 5, y + hp); g.moveTo(x + hp, y - 4); g.lineTo(x + hp, y + 5);
      }
      g.strokeStyle = C.cross; g.stroke();

      if (!lines.length) return;
      g.font = `${FONT_PX}px ${fontMono}`;
      g.textBaseline = 'alphabetic';
      let maxW = 0;
      lines.forEach(l => { maxW = Math.max(maxW, g.measureText(l.pre + l.caps).width); });
      const blockW = Math.ceil((maxW + MINOR * 2) / MAJOR) * MAJOR;
      const blockH = (lines.length + 1) * LINE_H;
      const shift = W < 520 ? 0 : MAJOR * 2;
      for (let r = 0, y0 = MINOR; y0 < H; r++, y0 += blockH) {
        const off = r % 2 ? shift : 0;
        for (let x0 = -off + MINOR; x0 < W; x0 += blockW) {
          if (x0 + blockW < 0) continue;
          lines.forEach((l, i) => {
            const by = y0 + i * LINE_H + 15;
            if (by - LINE_H > H) return;
            g.fillStyle = l.pre.trimStart()[0] === '#' ? C.note : C.text;
            g.fillText(l.pre, x0, by);
            if (l.caps) {
              g.fillStyle = C.accent;
              g.fillText(l.caps, x0 + g.measureText(l.pre).width, by);
            }
          });
        }
      }
    }

    /* ---------- champ + marching squares ---------- */
    let cap = 0, vals = null, cap2 = 0, PX = null, PY = null, N1 = null, N2 = null, ST = null, VS = null;
    let stamp = 0;
    const touched = [], xs = [], ys = [];
    function ensure(nv, ne) {
      if (nv > cap) { cap = nv * 1.5 | 0; vals = new Float32Array(cap); }
      if (ne > cap2) {
        cap2 = ne * 1.5 | 0;
        PX = new Float32Array(cap2); PY = new Float32Array(cap2);
        N1 = new Int32Array(cap2); N2 = new Int32Array(cap2); ST = new Int32Array(cap2); VS = new Int32Array(cap2);
      }
    }
    function link(a, b) {
      if (ST[a] !== stamp) { ST[a] = stamp; N1[a] = b; N2[a] = -1; touched.push(a); } else N2[a] = b;
      if (ST[b] !== stamp) { ST[b] = stamp; N1[b] = a; N2[b] = -1; touched.push(b); } else N2[b] = a;
    }

    /* Construit le contour lissé ; renvoie { path, x0, y0, x1, y1 } ou null. */
    function contour(presV) {
      const Rh = R * 0.9 * presV;
      if (Rh < 0.75) return null;
      const s = Math.max(-0.45, Math.min(0.7, shape.s));
      const sx = 1 + s, sy = 1 / sx;
      const ang = 0.5 * Math.atan2(shape.s2, shape.c2), ca = Math.cos(ang), sa = Math.sin(ang);
      const a2 = shape.a2, a3 = shape.a3;
      const p2 = clock * 0.9, p3 = -clock * 1.3;
      const cp2 = Math.cos(p2), sp2 = Math.sin(p2), cp3 = Math.cos(p3), sp3 = Math.sin(p3);
      const headExt = K * Rh * Math.max(sx, sy) * (1 + a2 + a3);

      let minx = head.x - headExt, maxx = head.x + headExt, miny = head.y - headExt, maxy = head.y + headExt;
      for (const b of tail) {
        const e = K * R * b.f * presV;
        if (b.x - e < minx) minx = b.x - e; if (b.x + e > maxx) maxx = b.x + e;
        if (b.y - e < miny) miny = b.y - e; if (b.y + e > maxy) maxy = b.y + e;
      }
      const x0 = Math.floor(minx / cs) * cs - cs, y0 = Math.floor(miny / cs) * cs - cs;
      const nx = Math.ceil((maxx - x0) / cs) + 1, ny = Math.ceil((maxy - y0) / cs) + 1;
      const VW = nx + 1, nH = nx * (ny + 1);
      ensure(VW * (ny + 1), nH + VW * ny);
      vals.fill(0, 0, VW * (ny + 1));

      /* tête : ellipse orientée selon la vitesse + harmoniques 2 et 3 (surface vivante) */
      {
        const i0 = Math.max(0, Math.floor((head.x - headExt - x0) / cs)), i1 = Math.min(nx, Math.ceil((head.x + headExt - x0) / cs));
        const j0 = Math.max(0, Math.floor((head.y - headExt - y0) / cs)), j1 = Math.min(ny, Math.ceil((head.y + headExt - y0) / cs));
        const KR = K * Rh;
        for (let j = j0; j <= j1; j++) {
          const dy = y0 + j * cs - head.y, row = j * VW;
          for (let i = i0; i <= i1; i++) {
            const dx = x0 + i * cs - head.x;
            const u = (dx * ca + dy * sa) / sx, v = (-dx * sa + dy * ca) / sy;
            const d2 = u * u + v * v;
            let rr = KR;
            if (d2 > 1e-6) {
              const inv = 1 / d2, d = Math.sqrt(d2);
              const c2 = (u * u - v * v) * inv, s2 = 2 * u * v * inv;
              const c3 = u * (u * u - 3 * v * v) * inv / d, s3 = v * (3 * u * u - v * v) * inv / d;
              rr = KR * (1 + a2 * (c2 * cp2 + s2 * sp2) + a3 * (c3 * cp3 + s3 * sp3));
            }
            const q = d2 / (rr * rr);
            if (q < 1) { const t = 1 - q; vals[row + i] += t * t; }
          }
        }
      }
      /* traîne : gouttes isotropes */
      for (const b of tail) {
        const KR = K * R * b.f * presV, inv = 1 / (KR * KR);
        const i0 = Math.max(0, Math.floor((b.x - KR - x0) / cs)), i1 = Math.min(nx, Math.ceil((b.x + KR - x0) / cs));
        const j0 = Math.max(0, Math.floor((b.y - KR - y0) / cs)), j1 = Math.min(ny, Math.ceil((b.y + KR - y0) / cs));
        for (let j = j0; j <= j1; j++) {
          const dy = y0 + j * cs - b.y, row = j * VW, dy2 = dy * dy;
          for (let i = i0; i <= i1; i++) {
            const dx = x0 + i * cs - b.x, q = (dx * dx + dy2) * inv;
            if (q < 1) { const t = 1 - q; vals[row + i] += t * t; }
          }
        }
      }

      /* marching squares : segments non orientés, assemblés par adjacence d'arêtes */
      stamp++; touched.length = 0;
      const hpt = (e, va, vb, i, j) => { PX[e] = x0 + (i + (T - va) / (vb - va)) * cs; PY[e] = y0 + j * cs; };
      const vpt = (e, va, vb, i, j) => { PX[e] = x0 + i * cs; PY[e] = y0 + (j + (T - va) / (vb - va)) * cs; };
      for (let j = 0; j < ny; j++) {
        const r0 = j * VW, r1 = r0 + VW;
        for (let i = 0; i < nx; i++) {
          const a = vals[r0 + i], b = vals[r0 + i + 1], c = vals[r1 + i + 1], d = vals[r1 + i];
          const code = (a >= T ? 8 : 0) | (b >= T ? 4 : 0) | (c >= T ? 2 : 0) | (d >= T ? 1 : 0);
          if (code === 0 || code === 15) continue;
          const eT = j * nx + i, eB = eT + nx, eL = nH + r0 + i, eR = eL + 1;
          const T_ = () => hpt(eT, a, b, i, j), B_ = () => hpt(eB, d, c, i, j + 1);
          const L_ = () => vpt(eL, a, d, i, j), R_ = () => vpt(eR, b, c, i + 1, j);
          switch (code) {
            case 1: case 14: L_(); B_(); link(eL, eB); break;
            case 2: case 13: B_(); R_(); link(eB, eR); break;
            case 3: case 12: L_(); R_(); link(eL, eR); break;
            case 4: case 11: T_(); R_(); link(eT, eR); break;
            case 6: case 9: T_(); B_(); link(eT, eB); break;
            case 7: case 8: T_(); L_(); link(eT, eL); break;
            case 5: case 10: {
              T_(); B_(); L_(); R_();
              const centerIn = (a + b + c + d) * 0.25 >= T;
              if ((code === 5) === centerIn) { link(eT, eL); link(eB, eR); } else { link(eT, eR); link(eL, eB); }
              break;
            }
          }
        }
      }
      if (!touched.length) return null;

      const path = new Path2D();
      let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
      for (const start of touched) {
        if (VS[start] === stamp) continue;
        xs.length = 0; ys.length = 0;
        let prev = -1, cur = start;
        while (cur >= 0 && VS[cur] !== stamp) {
          VS[cur] = stamp; xs.push(PX[cur]); ys.push(PY[cur]);
          const nxt = N1[cur] !== prev ? N1[cur] : N2[cur];
          prev = cur; cur = nxt;
        }
        const n = xs.length;
        if (n < 3) continue;
        path.moveTo((xs[n - 1] + xs[0]) / 2, (ys[n - 1] + ys[0]) / 2);
        for (let k = 0; k < n; k++) {
          const k2 = k + 1 < n ? k + 1 : 0;
          path.quadraticCurveTo(xs[k], ys[k], (xs[k] + xs[k2]) / 2, (ys[k] + ys[k2]) / 2);
          if (xs[k] < bx0) bx0 = xs[k]; if (xs[k] > bx1) bx1 = xs[k];
          if (ys[k] < by0) by0 = ys[k]; if (ys[k] > by1) by1 = ys[k];
        }
        path.closePath();
      }
      if (bx1 < bx0) return null;
      return { path, x0: bx0, y0: by0, x1: bx1, y1: by1, Rh };
    }

    /* ---------- dessin d'une image ---------- */
    function draw() {
      if (!ctx) return;
      if (dirty) ctx.clearRect(dirty[0], dirty[1], dirty[2], dirty[3]);
      dirty = null;
      const pv = pres.v;
      const shp = pv > 0.002 ? contour(pv) : null;
      if (!shp) return;
      const { path, Rh } = shp;
      const pad = 3;
      const bx0 = Math.max(0, Math.floor(shp.x0 - pad)), by0 = Math.max(0, Math.floor(shp.y0 - pad));
      const bx1 = Math.min(W, Math.ceil(shp.x1 + pad)), by1 = Math.min(H, Math.ceil(shp.y1 + pad));
      if (bx1 <= bx0 || by1 <= by0) return;
      dirty = [bx0, by0, bx1 - bx0, by1 - by0];

      ctx.save();
      ctx.clip(path, 'evenodd');
      /* loupe : le calque est agrandi autour du centre de la tête */
      const m = 1 + (lensMax - 1) * pv, cx = head.x, cy = head.y;
      let sx0 = cx + (bx0 - cx) / m, sy0 = cy + (by0 - cy) / m, sx1 = cx + (bx1 - cx) / m, sy1 = cy + (by1 - cy) / m;
      sx0 = Math.max(0, sx0); sy0 = Math.max(0, sy0); sx1 = Math.min(W, sx1); sy1 = Math.min(H, sy1);
      if (sx1 > sx0 && sy1 > sy0) {
        const dx0 = cx + (sx0 - cx) * m, dy0 = cy + (sy0 - cy) * m;
        ctx.drawImage(layer, sx0 * ls, sy0 * ls, (sx1 - sx0) * ls, (sy1 - sy0) * ls, dx0, dy0, (sx1 - sx0) * m, (sy1 - sy0) * m);
      }
      /* profondeur : ombre interne en trois passes le long du contour (seule la moitié intérieure est visible) */
      ctx.lineJoin = 'round';
      ctx.strokeStyle = bgA(0.2 * pv); ctx.lineWidth = 30; ctx.stroke(path);
      ctx.strokeStyle = bgA(0.18 * pv); ctx.lineWidth = 14; ctx.stroke(path);
      ctx.strokeStyle = bgA(0.16 * pv); ctx.lineWidth = 5; ctx.stroke(path);
      /* liseré de réfraction et reflet spéculaire, sans aberration chromatique */
      ctx.strokeStyle = coreA(0.1 * pv); ctx.lineWidth = 3; ctx.stroke(path);
      const lx = cx - Rh * 0.36, ly = cy - Rh * 0.44;
      const gr = ctx.createRadialGradient(lx, ly, 0, lx, ly, Rh * 0.5);
      gr.addColorStop(0, coreA(0.06 * pv)); gr.addColorStop(0.55, coreA(0.02 * pv)); gr.addColorStop(1, coreA(0));
      ctx.fillStyle = gr;
      ctx.fillRect(bx0, by0, bx1 - bx0, by1 - by0);
      ctx.restore();
      ctx.lineWidth = 1; ctx.strokeStyle = coreA(0.3 * pv); ctx.stroke(path);
    }

    /* ---------- simulation ---------- */
    function wanderAt(u) {
      return [
        W * (0.5 + 0.28 * Math.sin(u * 0.53) + 0.07 * Math.sin(u * 1.37 + 1.7)),
        H * (0.42 + 0.2 * Math.sin(u * 0.37 + 0.6) + 0.06 * Math.sin(u * 1.11 + 2.9)),
      ];
    }
    function step(dt) {
      clock += dt;
      const r = el.getBoundingClientRect();
      let hl = 0.05;
      if (hovering || touching) {
        tgtX = ptrCX - r.left; tgtY = ptrCY - r.top;
      } else if (wanderMode && clock - releaseAt > 1.2) {
        wclock += dt;
        [tgtX, tgtY] = wanderAt(wclock);
        hl = 0.32;
      }
      /* présence : interpolation 377 ms, interruptible */
      const k = Math.min(1, (clock - pres.t0) / 0.377);
      pres.v = pres.from + (pres.to - pres.from) * ease(k);

      crit(head, 'x', 'vx', tgtX, hl, dt);
      crit(head, 'y', 'vy', tgtY, hl, dt);
      let px = head.x, py = head.y;
      tail.forEach((b, i) => {
        const h = 0.026 + 0.007 * i;
        crit(b, 'x', 'vx', px, h, dt);
        crit(b, 'y', 'vy', py, h, dt);
        px = b.x; py = b.y;
      });
      /* forme : étirement le long de la vitesse, ressort sous-amorti => gigue à l'arrêt */
      const sp = Math.hypot(head.vx, head.vy);
      under(shape, 's', 'sv', Math.min(0.5, sp / 1900), 3.4, 0.26, dt);
      if (sp > 30) {
        const kk = 1 - Math.exp(-dt * 18), inv = 1 / (sp * sp);
        shape.c2 += ((head.vx * head.vx - head.vy * head.vy) * inv - shape.c2) * kk;
        shape.s2 += (2 * head.vx * head.vy * inv - shape.s2) * kk;
      }
      const jig = Math.min(1, Math.abs(shape.sv) * 0.25);
      shape.a2 = 0.012 + 0.03 * jig;
      shape.a3 = 0.008 + 0.022 * jig;
    }
    function canSleep() {
      return !hovering && !touching && !wanderMode && pres.to === 0 && clock - pres.t0 >= 0.377;
    }

    const lp = FX.loop(dt => {
      step(dt);
      draw();
      if (canSleep()) { lp.stop(); emit(false); }
    });
    function ensureRun() { if (visible && !FX.reduced && !dead) lp.start(); }

    /* ---------- mouvement réduit : goutte fixe à 72 % / 38 % ---------- */
    function drawStatic() {
      lp.stop();
      snapTo(W * 0.72, H * 0.38);
      pres.v = pres.from = pres.to = 1; pres.t0 = -10;
      shape.a2 = 0.018; shape.a3 = 0.012; clock = 1.3;
      dirty = null; if (ctx) ctx.clearRect(0, 0, W, H);
      draw();
    }

    /* ---------- entrées ---------- */
    const isMouse = e => e.pointerType !== 'touch';
    /* cible locale calculée dès l'événement (un tap peut commencer et finir entre deux images) */
    function aim() { const r = el.getBoundingClientRect(); tgtX = ptrCX - r.left; tgtY = ptrCY - r.top; }
    function onEnter(e) {
      if (!isMouse(e) || FX.reduced) return;
      ptrCX = e.clientX; ptrCY = e.clientY;
      aim();
      if (!hovering) {
        hovering = true;
        if (pres.v < 0.05) { const r = el.getBoundingClientRect(); snapTo(ptrCX - r.left, ptrCY - r.top); }
        tween(1); emit(true);
      }
      ensureRun();
    }
    function onMove(e) {
      if (!isMouse(e)) return;
      if (!hovering) return onEnter(e);
      ptrCX = e.clientX; ptrCY = e.clientY;
    }
    function onLeave(e) {
      if (!isMouse(e) || !hovering) return;
      hovering = false;
      if (!wanderMode) tween(0);
      releaseAt = clock;
    }
    function onTouch(e) {
      if (FX.reduced) return;
      const t = e.touches[0];
      if (!t) return;
      ptrCX = t.clientX; ptrCY = t.clientY;
      aim();
      if (!touching) {
        touching = true;
        if (pres.v < 0.05) { const r = el.getBoundingClientRect(); snapTo(ptrCX - r.left, ptrCY - r.top); }
        tween(1); emit(true);
      }
      ensureRun();
    }
    function onTouchEnd(e) {
      if (e.touches.length) return;
      touching = false; releaseAt = clock;
      if (!wanderMode) tween(0);
    }
    const pas = { passive: true };
    host.addEventListener('pointerenter', onEnter, pas);
    host.addEventListener('pointermove', onMove, pas);
    host.addEventListener('pointerleave', onLeave, pas);
    host.addEventListener('touchstart', onTouch, pas);
    host.addEventListener('touchmove', onTouch, pas);
    host.addEventListener('touchend', onTouchEnd, pas);
    host.addEventListener('touchcancel', onTouchEnd, pas);

    /* ---------- taille ---------- */
    function layout() {
      if (dead) return;
      const f = FX.fitCanvas(canvas, 2);
      ctx = f.ctx; W = f.w; H = f.h; dirty = null;
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
      const small = FX.coarse || W < 520;
      R = parseFloat(opts.radius) || (small ? 90 : 120);
      cs = R >= 110 ? 5 : 4;
      wanderMode = FX.coarse;
      renderLayer();
      if (FX.reduced) return drawStatic();
      if (wanderMode && pres.v === 0 && !touching) {
        [tgtX, tgtY] = wanderAt(wclock); snapTo(tgtX, tgtY);
      }
      draw();
    }
    let raf = 0;
    const stopResize = FX.onResize(el, () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(layout); });
    const stopVis = FX.whenVisible(el, () => {
      visible = true;
      if (FX.reduced) return;
      if (wanderMode) { tween(1); emit(true); }
      ensureRun();
    }, () => { visible = false; lp.stop(); }, '80px');
    FX.onReducedChange(red => {
      if (dead) return;
      if (red) { hovering = touching = false; drawStatic(); emit(false); }
      else {
        pres.v = pres.from = 0; pres.to = 0; pres.t0 = clock;
        if (ctx) ctx.clearRect(0, 0, W, H); dirty = null;
        if (wanderMode) { tween(1); emit(true); }
        ensureRun();
      }
    });

    readTokens();
    layout();

    return {
      destroy() {
        dead = true;
        lp.destroy(); stopResize(); stopVis(); cancelAnimationFrame(raf);
        host.removeEventListener('pointerenter', onEnter, pas);
        host.removeEventListener('pointermove', onMove, pas);
        host.removeEventListener('pointerleave', onLeave, pas);
        host.removeEventListener('touchstart', onTouch, pas);
        host.removeEventListener('touchmove', onTouch, pas);
        host.removeEventListener('touchend', onTouchEnd, pas);
        host.removeEventListener('touchcancel', onTouchEnd, pas);
        canvas.remove();
        layer.width = layer.height = 0;
      },
    };
  });
})();
