/* DARQA FX · landscape
   Paysage atlasien monochrome, tramé (dithering de Bayer 8x8), avec ciel nuageux et un disque
   solaire en --accent. Tout est procédural : pas d'image, pas de réseau.

   Sources consultées (rebâti à partir de ces idées, aucun code copié) :
   - https://surma.dev/things/ditherpunk/ : construction récursive de la matrice de Bayer,
     comparaison à un seuil, remarque sur la luminosité perçue (gamma) des dégradés tramés.
   - https://spencerszabados.github.io/blog/2022/bayer-dithering : tramage ordonné par seuil,
     vu dans les résultats de recherche (lecture partielle).
   - https://gist.github.com/allenk/454755d75e845fad64772b2f043be7ed : agrandissement d'une matrice
     de Bayer par doublement, vu dans les résultats de recherche (lecture partielle).
   - https://www.wikipedia.org/wiki/Index_matrix : vocabulaire (matrice d'indices, tramage ordonné).
   - https://iquilezles.org/articles/fbm : octaves, lacunarité et gain du bruit fractal (vu en résultat).
   - https://aparis69.github.io/LearnProceduralGeneration/terrain/procedural/noise_for_terrains :
     une ligne de crête est un bruit « ridged » (1 - |2n - 1|), pas un fbm lisse (vu en résultat).

   Principe : rendu à basse résolution (cellule de 3 px CSS), puis tramage ordonné vers une palette
   de trois tons : --bg, un mélange --bg / --fg-faint, et --fg-muted pour les liserés. Le soleil
   seul reçoit --accent. Le bas de la section se dissout en pointillés vers --bg.
   Calcul : une passe de maps statiques au redimensionnement, puis, à 20 images/s seulement quand
   l'élément est visible, un seul balayage de pixels (ridges périodiques pré-calculés, nuages
   périodiques pré-calculés et décalés dans le temps). */
(() => {
  'use strict';

  /* ---------- constantes ---------- */
  const SEED = 1337;
  const CW = 256, CH = 80;          // grille nuageuse pré-calculée (périodique en x)
  const CLOUD_BAND = 0.62;          // fraction de la hauteur couverte par le ciel nuageux
  const CLOUD_SPEED = 1.6;          // unités de grille par seconde (très lent)
  const CLOUD_GAIN = 0.5;
  const SPAN = 0.5;                // fraction de la période de ridge visible à l'écran
  const RIDGE_N = 1024;             // échantillons par période de crête
  const STIPPLE_FROM = 0.74;        // début de la bande pointillée (fraction de hauteur)
  const SUN = { x: 0.86, y: 0.47, r: 0.02 };  /* à droite du titre, hors du texte */
  // Plans du plus lointain au plus proche.
  const LAYERS = [
    { f: 3, oct: 4, base: 0.60, amp: 0.46, depth: 0.15, fill: 0.85, rim: 1.9 },
    { f: 4, oct: 4, base: 0.69, amp: 0.40, depth: 0.32, fill: 0.45, rim: 1.7 },
    { f: 5, oct: 5, base: 0.78, amp: 0.34, depth: 0.52, fill: 0.24, rim: 1.5 },
    { f: 7, oct: 5, base: 0.87, amp: 0.26, depth: 0.76, fill: 0.09, rim: 1.3 },
    { f: 10, oct: 6, base: 0.97, amp: 0.18, depth: 1.00, fill: 0.0, rim: 1.15 },
  ];
  const NL = LAYERS.length;
  const FILL = LAYERS.map(L => L.fill);
  const RIM = LAYERS.map(L => L.rim);
  const PARALLAX_PX = 0.08;         // décalage max des plans, fraction de la largeur

  /* ---------- utilitaires ---------- */
  const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);
  const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

  function mulberry32(seed) {
    let s = seed >>> 0;
    return () => {
      s = (s + 0x6D2B79F5) >>> 0;
      let t = s;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function lattice(len, rnd) {
    const a = new Float32Array(len);
    for (let i = 0; i < len; i++) a[i] = rnd();
    return a;
  }

  /* Matrice de Bayer 8x8 : 0..63, construite par doublement récursif. */
  const BAYER = (() => {
    let m = [[0]], n = 1;
    const quad = [[0, 2], [3, 1]];
    while (n < 8) {
      const k = n * 2, nm = [];
      for (let i = 0; i < k; i++) {
        nm.push([]);
        for (let j = 0; j < k; j++) nm[i][j] = 4 * m[i % n][j % n] + quad[Math.floor(i / n)][Math.floor(j / n)];
      }
      m = nm; n = k;
    }
    return m;
  })();
  const THRESH = new Float32Array(64);
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) THRESH[y * 8 + x] = (BAYER[y][x] + 0.5) / 64;

  /* Bruit de crête 1D périodique : somme d'octaves « ridged » (1 - |2n - 1|)^2. */
  function buildRidge(layer, rnd) {
    const out = new Float32Array(RIDGE_N);
    const lats = [];
    for (let o = 0; o < layer.oct; o++) lats.push(lattice(layer.f * (1 << o), rnd));
    for (let j = 0; j < RIDGE_N; j++) {
      let total = 0, amp = 1, norm = 0;
      for (let o = 0; o < layer.oct; o++) {
        const lat = lats[o], L = lat.length;
        const u = (j / RIDGE_N) * L;
        const i0 = Math.floor(u) % L, i1 = (i0 + 1) % L, f = u - Math.floor(u);
        const s = f * f * (3 - 2 * f);
        const n = lat[i0] + (lat[i1] - lat[i0]) * s;
        const r = 1 - Math.abs(2 * n - 1);
        total += r * r * amp; norm += amp; amp *= 0.5;
      }
      out[j] = total / norm;
    }
    return out;
  }

  /* Ciel : bruit de valeur 2D fbm, périodique en x pour un défilement sans couture. */
  function buildClouds(rnd) {
    const g = new Float32Array(CW * CH);
    const octs = 4;
    const lats = [];
    for (let o = 0; o < octs; o++) {
      const LX = 8 * (1 << o), LY = 3 * (1 << o);
      lats.push({ LX, LY, a: lattice(LX * (LY + 1), rnd) });
    }
    for (let cy = 0; cy < CH; cy++) {
      for (let cx = 0; cx < CW; cx++) {
        let total = 0, amp = 1, norm = 0;
        for (let o = 0; o < octs; o++) {
          const { LX, LY, a } = lats[o];
          const u = (cx / CW) * LX, v = (cy / CH) * LY;
          const ix = Math.floor(u), iy = Math.floor(v);
          const fu = smooth(0, 1, u - ix), fv = smooth(0, 1, v - iy);
          const x0 = ix % LX, x1 = (ix + 1) % LX;
          const r0 = iy * LX, r1 = (iy + 1) * LX;
          const top = a[r0 + x0] + (a[r0 + x1] - a[r0 + x0]) * fu;
          const bot = a[r1 + x0] + (a[r1 + x1] - a[r1 + x0]) * fu;
          total += (top + (bot - top) * fv) * amp; norm += amp; amp *= 0.5;
        }
        g[cy * CW + cx] = smooth(0.48, 0.78, total / norm);
      }
    }
    return g;
  }

  /* ---------- montage ---------- */
  function mount(el) {
    const canvas = document.createElement('canvas');
    canvas.className = 'fx-landscape__canvas';
    canvas.setAttribute('aria-hidden', 'true');
    el.insertBefore(canvas, el.firstChild);
    const ctx = canvas.getContext('2d', { alpha: false });

    const rnd = mulberry32(SEED);
    const ridges = LAYERS.map(L => buildRidge(L, rnd));
    const clouds = buildClouds(rnd);
    const coarse = DarqaFX.coarse;
    const frameDt = coarse ? 1 / 12 : 1 / 20;

    let alive = true, W = 0, H = 0, cell = 3;
    let img = null, calm, glow, sunCore, hash, cxArr, cyArr, skyRow, rowThr;
    let tops = [], topFlat = null, pal = new Uint8Array(9), accent = [0, 0, 0];
    let lastT = 0, lastP = 0.5, acc = 0, visible = false, bias = 0;
    let raf = 0;
    const pending = { resize: false };

    /* Couleurs issues des jetons (lecture à chaque montage, donc suit le thème). */
    function readPalette() {
      const bg = DarqaFX.rgb('--bg');
      const faint = DarqaFX.rgb('--fg-faint');
      const hi = DarqaFX.rgb('--fg-muted');
      const ac = DarqaFX.rgb('--accent');
      const mid = [0, 1, 2].map(i => Math.round(bg[i] + (faint[i] - bg[i]) * 0.55));
      pal.set([bg[0], bg[1], bg[2], ...mid, hi[0], hi[1], hi[2]]);
      accent = [ac[0], ac[1], ac[2]];
    }

    /* Cartes statiques : recalculées au redimensionnement seulement. */
    function buildMaps() {
      const N = W * H;
      calm = new Float32Array(N); glow = new Float32Array(N);
      sunCore = new Uint8Array(N); hash = new Float32Array(N);
      cxArr = new Int32Array(W); cyArr = new Int32Array(H);
      skyRow = new Float32Array(H); rowThr = new Float32Array(H);
      tops = LAYERS.map(() => new Float32Array(W));
      topFlat = new Float32Array(NL * W);
      img = ctx.createImageData(W, H);

      const sx = SUN.x * W, sy = SUN.y * H, sr = Math.max(3, SUN.r * W);
      for (let y = 0; y < H; y++) {
        const yn = (y + 0.5) / H;
        cyArr[y] = yn < CLOUD_BAND ? Math.min(CH - 1, Math.floor((yn / CLOUD_BAND) * CH)) : -1;
        skyRow[y] = 0.04 + 0.42 * Math.pow(Math.min(1, yn / CLOUD_BAND), 1.5);
        rowThr[y] = yn >= STIPPLE_FROM ? 1 - smooth(STIPPLE_FROM, 1, yn) : 2;
        for (let x = 0; x < W; x++) {
          const i = y * W + x;
          const xn = (x + 0.5) / W;
          // Zone calme derrière le texte (centre-haut) : nuages et ciel atténués.
          const dx = (xn - 0.40) / 0.32, dy = (yn - 0.36) / 0.24;
          calm[i] = 1 - 0.65 * Math.exp(-(dx * dx + dy * dy));
          const d = Math.hypot(x + 0.5 - sx, y + 0.5 - sy);
          if (d < sr) sunCore[i] = 1;
          else glow[i] = 0.9 * Math.exp(-(d - sr) / (sr * 1.2));
          hash[i] = hashXY(x, y);
        }
      }
    }

    /* Hachage statique (x, y) dans [0, 1) : sert au pointillé de la bande basse. */
    function hashXY(x, y) {
      let h = Math.imul(x ^ Math.imul(y, 0x9E3779B9), 0x85EBCA6B);
      h ^= h >>> 13; h = Math.imul(h, 0xC2B2AE35); h ^= h >>> 16;
      return (h >>> 0) / 4294967296;
    }

    /* Rendu d'une image à l'instant t (s) et au défilement p (0 à 1). */
    function render(t, p) {
      if (!img) return;
      lastT = t; lastP = p;

      // Crêtes : décalage parallaxe par plan, échantillonnage périodique.
      for (let k = 0; k < NL; k++) {
        const L = LAYERS[k], R = ridges[k], top = tops[k];
        const shift = (p - 0.5) * L.depth * W * PARALLAX_PX;
        for (let x = 0; x < W; x++) {
          let u = ((x + 0.5 + shift) / W) * SPAN * RIDGE_N;
          u = ((u % RIDGE_N) + RIDGE_N) % RIDGE_N;
          const i0 = Math.floor(u), i1 = (i0 + 1) % RIDGE_N, f = u - i0;
          const r = R[i0] + (R[i1] - R[i0]) * f;
          top[x] = H * (L.base + bias - L.amp * (r - 0.4));
        }
      }

      for (let k = 0; k < NL; k++) topFlat.set(tops[k], k * W);

      // Nuages : décalage horizontal lent, indices de colonne recalculés par image.
      const off = t * CLOUD_SPEED;
      for (let x = 0; x < W; x++) {
        let c = Math.floor((x / W) * CW + off) % CW;
        if (c < 0) c += CW;
        cxArr[x] = c;
      }

      const data = img.data;
      const topF = topFlat;
      const depthK = 1 / (H * 0.3);
      for (let y = 0; y < H; y++) {
        const thr = rowThr[y], sky = skyRow[y], cy = cyArr[y];
        const T0 = (y & 7) * 8;
        for (let x = 0; x < W; x++) {
          const i = y * W + x;
          // Plan le plus proche qui recouvre ce pixel (les plans proches sont testés en premier).
          let v, sunHit = false;
          let k = -1;
          if (y >= topF[4 * W + x]) k = 4;
          else if (y >= topF[3 * W + x]) k = 3;
          else if (y >= topF[2 * W + x]) k = 2;
          else if (y >= topF[W + x]) k = 1;
          else if (y >= topF[x]) k = 0;
          if (k >= 0) {
            const dt = y - topF[k * W + x];
            // Dégradé de profondeur dans chaque crête : la lumière s'éteint sous la ligne de crête.
            v = dt < 1 ? RIM[k] : FILL[k] * (1 - 0.45 * Math.min(1, dt * depthK));
          } else {
            v = sky * calm[i] + glow[i];
            if (cy >= 0) v += clouds[cy * CW + cxArr[x]] * CLOUD_GAIN * calm[i];
            sunHit = sunCore[i] === 1;
          }
          // Pointillé de la bande basse : on retire des points jusqu'au fond --bg.
          if (hash[i] >= thr) { v = 0; sunHit = false; }

          // Tramage ordonné sur trois tons (0 = --bg, 1 = mélange, 2 = --fg-muted).
          let lv;
          if (v <= 0) lv = 0;
          else if (v >= 2) lv = 2;
          else {
            const b = v | 0;
            lv = b + ((v - b) > THRESH[T0 + (x & 7)] ? 1 : 0);
            if (lv > 2) lv = 2;
          }

          const o = i * 4;
          if (sunHit) {
            data[o] = accent[0]; data[o + 1] = accent[1]; data[o + 2] = accent[2];
          } else {
            const q = lv * 3;
            data[o] = pal[q]; data[o + 1] = pal[q + 1]; data[o + 2] = pal[q + 2];
          }
          data[o + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
    }

    /* Taille : cellule de 3 px CSS (4 px sur tactile), largeur interne plafonnée. */
    function resize() {
      const r = el.getBoundingClientRect();
      const cw = Math.max(1, r.width), chh = Math.max(1, r.height);
      cell = coarse ? 4 : Math.max(3, Math.ceil(cw / 560));
      // Format portrait (téléphone) : les crêtes descendent pour laisser le texte lisible.
      bias = cw / chh < 0.9 ? 0.16 : 0.05;
      W = Math.max(24, Math.round(cw / cell));
      H = Math.max(24, Math.round(chh / cell));
      canvas.width = W; canvas.height = H;
      readPalette();
      buildMaps();
    }

    /* Boucle : seulement quand visible, et au plus frameDt par image. */
    const loop = DarqaFX.loop((dt, t) => {
      acc += dt;
      if (acc < frameDt) return;
      acc = 0;
      render(t, DarqaFX.progress(el));
    });

    function paintStatic() { render(0, 0.5); }
    function applyMotion() {
      if (DarqaFX.reduced) { loop.stop(); paintStatic(); return; }
      if (visible) loop.start();
    }

    resize();
    applyMotion();
    if (DarqaFX.reduced || !visible) paintStatic();

    const stopResize = DarqaFX.onResize(el, () => {
      if (pending.resize) return;
      pending.resize = true;
      raf = requestAnimationFrame(() => {
        pending.resize = false;
        if (!alive) return;
        resize();
        if (!loop.running) render(lastT, lastP);
      });
    });
    const stopVisible = DarqaFX.whenVisible(el,
      () => { visible = true; applyMotion(); },
      () => { visible = false; loop.stop(); },
      '160px');
    DarqaFX.onReducedChange(() => { if (alive) applyMotion(); });

    return {
      destroy() {
        alive = false;
        cancelAnimationFrame(raf);
        loop.destroy();
        stopResize();
        stopVisible();
        canvas.remove();
      },
    };
  }

  DarqaFX.register('landscape', mount);
})();
