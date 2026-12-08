/* DARQA FX core : registre des effets et outils partagés.
   Aucune dépendance. Chaque effet s'enregistre avec DarqaFX.register(nom, mount) et se monte
   sur tout élément [data-fx="nom"]. mount(el, options) doit retourner { destroy() }. */
(() => {
  'use strict';
  const mqReduce = matchMedia('(prefers-reduced-motion: reduce)');
  const mqCoarse = matchMedia('(pointer: coarse)');
  const registry = new Map();
  const mounted = new WeakMap();

  /* ---------- couleurs : OKLCH vers sRGB (le canvas ne lit pas toujours oklch) ---------- */
  function oklchToRgb(L, C, H) {
    const h = H * Math.PI / 180, a = C * Math.cos(h), b = C * Math.sin(h);
    const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
    const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
    const s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3;
    const lin = [
      4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    ];
    return lin.map(x => {
      x = Math.min(1, Math.max(0, x));
      return Math.round(255 * (x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055));
    });
  }
  let ctx2d = null;
  function parseColor(str) {
    str = String(str || '').trim();
    const m = str.match(/^oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?\s*(?:\/\s*([\d.]+)(%?))?\s*\)$/i);
    if (m) {
      const L = m[2] ? +m[1] / 100 : +m[1];
      const a = m[5] === undefined ? 1 : (m[6] ? +m[5] / 100 : +m[5]);
      return [...oklchToRgb(L, +m[3], +m[4]), a];
    }
    ctx2d = ctx2d || document.createElement('canvas').getContext('2d');
    ctx2d.fillStyle = '#000'; ctx2d.fillStyle = str;
    const v = ctx2d.fillStyle;
    if (v[0] === '#') return [parseInt(v.slice(1, 3), 16), parseInt(v.slice(3, 5), 16), parseInt(v.slice(5, 7), 16), 1];
    const n = (v.match(/[\d.]+/g) || [0, 0, 0]).map(Number);
    return [n[0], n[1], n[2], n[3] ?? 1];
  }
  /** Couleur d'une variable CSS de :root (ex. '--accent') en [r,g,b,a]. */
  function rgb(name) {
    const raw = name.startsWith('--') ? getComputedStyle(document.documentElement).getPropertyValue(name) : name;
    return parseColor(raw);
  }
  /** Même chose en chaîne 'rgba(r,g,b,a)', alpha remplaçable. */
  function color(name, alpha) {
    const [r, g, b, a] = rgb(name);
    return `rgba(${r},${g},${b},${alpha ?? a})`;
  }

  /* ---------- canvas ---------- */
  const dpr = (max = 2) => Math.min(window.devicePixelRatio || 1, max);
  /** Ajuste le canvas à sa boîte CSS x DPR ; renvoie { ctx, w, h, dpr } en pixels CSS. */
  function fitCanvas(canvas, maxDpr = 2) {
    const r = canvas.getBoundingClientRect();
    const d = dpr(maxDpr);
    const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    if (canvas.width !== Math.round(w * d) || canvas.height !== Math.round(h * d)) {
      canvas.width = Math.round(w * d); canvas.height = Math.round(h * d);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(d, 0, 0, d, 0, 0);
    return { ctx, w, h, dpr: d };
  }
  /** Rappel à chaque redimensionnement de l'élément ; renvoie une fonction d'arrêt. */
  function onResize(el, cb) {
    if (!('ResizeObserver' in window)) { addEventListener('resize', cb); return () => removeEventListener('resize', cb); }
    const ro = new ResizeObserver(() => cb()); ro.observe(el); return () => ro.disconnect();
  }

  /* ---------- visibilité et boucle ---------- */
  /** Appelle onEnter / onLeave quand l'élément entre / sort de l'écran. Renvoie une fonction d'arrêt. */
  function whenVisible(el, onEnter, onLeave, rootMargin = '120px') {
    if (!('IntersectionObserver' in window)) { onEnter && onEnter(); return () => {}; }
    const io = new IntersectionObserver(es => es.forEach(e => (e.isIntersecting ? onEnter && onEnter() : onLeave && onLeave())), { rootMargin });
    io.observe(el); return () => io.disconnect();
  }
  /** Boucle requestAnimationFrame ; fn(dt en secondes, plafonné à 0,05 ; t en secondes). Pause si l'onglet est masqué. */
  function loop(fn) {
    let id = 0, last = 0, running = false, wanted = false;
    /* une seule chaîne rAF à la fois : si fn() appelle stop() puis start(), run() a déjà
       planifié l'image suivante ; tick ne doit pas en planifier une seconde. */
    const tick = now => {
      if (!running) return;
      const dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016; last = now;
      const mine = id;
      fn(dt, now / 1000);
      if (running && id === mine) id = requestAnimationFrame(tick);
    };
    const run = () => { if (running || document.hidden) return; running = true; last = 0; id = requestAnimationFrame(tick); };
    const halt = () => { running = false; cancelAnimationFrame(id); };
    const onVis = () => (document.hidden ? halt() : wanted && run());
    document.addEventListener('visibilitychange', onVis);
    const api = {
      get running() { return running; },
      start() { wanted = true; run(); return api; },
      stop() { wanted = false; halt(); return api; },
      destroy() { api.stop(); document.removeEventListener('visibilitychange', onVis); },
    };
    return api;
  }

  /* ---------- progression au défilement ---------- */
  const clamp01 = x => Math.min(1, Math.max(0, x));
  /** 0 quand le haut de el touche le bas de l'écran, 1 quand le bas de el touche le haut. */
  function progress(el) {
    const r = el.getBoundingClientRect(), vh = innerHeight;
    return clamp01((vh - r.top) / (vh + r.height));
  }
  /** Piste « collante » : 0 quand le haut de el atteint le haut de l'écran, 1 quand son bas atteint le bas. */
  function stickyProgress(el) {
    const r = el.getBoundingClientRect(), vh = innerHeight;
    const run = r.height - vh;
    return run <= 0 ? (r.top <= 0 ? 1 : 0) : clamp01(-r.top / run);
  }

  /* ---------- registre ---------- */
  function register(name, mount) { registry.set(name, mount); if (document.readyState !== 'loading') mountAll(); }
  function mountAll(root = document) {
    root.querySelectorAll('[data-fx]').forEach(el => {
      if (mounted.has(el)) return;
      const mount = registry.get(el.dataset.fx);
      if (!mount) return;
      try { mounted.set(el, mount(el, { ...el.dataset }) || { destroy() {} }); }
      catch (err) { console.error('DarqaFX ' + el.dataset.fx, err); mounted.set(el, { destroy() {} }); }
    });
  }
  function unmount(el) { const m = mounted.get(el); if (m) { m.destroy(); mounted.delete(el); } }

  window.DarqaFX = {
    get reduced() { return mqReduce.matches; },
    get coarse() { return mqCoarse.matches; },
    onReducedChange(cb) { mqReduce.addEventListener('change', () => cb(mqReduce.matches)); },
    rgb, color, dpr, fitCanvas, onResize, whenVisible, loop, progress, stickyProgress, clamp01,
    register, mountAll, unmount,
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => mountAll());
  else mountAll();
})();
