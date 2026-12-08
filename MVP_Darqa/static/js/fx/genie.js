/* DARQA FX · genie : le rapport papier est aspiré dans le téléphone, au défilement.

   Principe (reconstruit, aucun code copié) :
   - La feuille est découpée en N bandes perpendiculaires au trajet (clones aria-hidden, chacun
     dans une fenêtre overflow:hidden de la taille de la bande, donc une couche composée légère).
   - Chaque bande est envoyée sur un quadrilatère par une homographie (matrix3d) : les bords de
     deux bandes voisines coïncident exactement, la silhouette est une ligne brisée continue de
     N segments, sans marches d'escalier.
   - Silhouette : un entonnoir dont les bords suivent une courbe lissée (smoothstep) entre la
     feuille et la cible ; deux phases qui se chevauchent : rétrécissement du bord proche
     (0 à 0,5) puis translation-compression vers la cible (0,4 à 1).
   - Texture papier : feTurbulence (bruit fractal) éclairé par feDiffuseLighting, dans un <svg>
     en ligne (aucune URL data:/blob:, compatible CSP).

   Sources :
   - https://blog-44o.pages.dev/blog/recreating-the-mac-genie-effect : phases glissement et
     translation qui se chevauchent, bords latéraux interpolés par une courbe ease-in-out.
   - https://blog.persistent.info/2010/11/distortion-grid-using-css-3d-transforms.html : grille de
     distorsion en morceaux de DOM projetés par transformations CSS 3D.
   - https://ciechanow.ski/mesh-transforms/ : maillage dont on déplace les sommets pour déformer
     un contenu.
   - https://tympanus.net/codrops/2019/02/19/svg-filter-effects-creating-texture-with-feturbulence/ :
     papier rugueux par feTurbulence + feDiffuseLighting + feDistantLight.
   - Homographie carré vers quadrilatère : P. Heckbert, « Fundamentals of Texture Mapping », 1989. */
(() => {
  'use strict';
  const FX = window.DarqaFX;
  if (!FX) return;

  const NS = 'http://www.w3.org/2000/svg';
  const clamp01 = FX.clamp01;
  const smooth = t => t * t * (3 - 2 * t);
  const easeInOut = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const range = (x, a, b) => clamp01((x - a) / (b - a));
  const STACKED = '(max-width: 760px)';
  let uid = 0;

  /* Chronologie, en progression brute de la piste (0 à 1). */
  const G0 = 0.04, G1 = 0.74;          // génie
  const TXT0 = 0.74, TXT1 = 0.86;      // texte de la bulle
  const META0 = 0.84, META1 = 0.92;    // libellé « Exemple »

  /* Homographie : rectangle local (0..w, 0..h) vers le quadrilatère p0 p1 p2 p3
     (coins (0,0) (w,0) (w,h) (0,h)), en chaîne matrix3d. */
  function quad(x0, y0, x1, y1, x2, y2, x3, y3, w, h) {
    const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3;
    const dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3;
    let a, b, d, e, g, k;
    if (Math.abs(dx3) < 1e-9 && Math.abs(dy3) < 1e-9) {
      a = x1 - x0; b = x2 - x1; d = y1 - y0; e = y2 - y1; g = 0; k = 0;
    } else {
      const det = dx1 * dy2 - dx2 * dy1 || 1e-9;
      g = (dx3 * dy2 - dx2 * dy3) / det;
      k = (dx1 * dy3 - dx3 * dy1) / det;
      a = x1 - x0 + g * x1; b = x3 - x0 + k * x3;
      d = y1 - y0 + g * y1; e = y3 - y0 + k * y3;
    }
    return 'matrix3d(' + (a / w) + ',' + (d / w) + ',0,' + (g / w) + ',' +
      (b / h) + ',' + (e / h) + ',0,' + (k / h) + ',0,0,1,0,' + x0 + ',' + y0 + ',0,1)';
  }

  const PHONE = `
<div class="fx-genie__device">
  <div class="fx-genie__screen">
    <span class="fx-genie__notch"></span>
    <div class="fx-genie__bar">
      <svg class="fx-genie__icon" viewBox="0 0 24 24" focusable="false"><path d="M6 4.5h12a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3h-6.5L7 21v-3.5H6a3 3 0 0 1-3-3v-7a3 3 0 0 1 3-3z"/></svg>
      <span class="fx-genie__name">DARQA</span>
      <span class="fx-genie__status">lun. 08:00</span>
    </div>
    <div class="fx-genie__thread">
      <div class="fx-genie__ghost"><span></span><span></span></div>
      <div class="fx-genie__bubble">
        <div class="fx-genie__thumb"></div>
        <p class="fx-genie__line">Rapport DARQA · note C · 5 points à corriger</p>
        <div class="fx-genie__meta"><span>Exemple</span><svg viewBox="0 0 24 24" focusable="false"><path d="M3.5 12.5l4 4 8-9M11 16.5l1 1 8-9.5"/></svg></div>
      </div>
    </div>
  </div>
</div>`;

  FX.register('genie', el => {
    const sheet = el.querySelector('.fx-genie__sheet');
    const phone = el.querySelector('.fx-genie__phone');
    const copy = el.querySelector('.fx-genie__copy');
    if (!sheet || !phone) return { destroy() {} };

    const mqStacked = matchMedia(STACKED);
    const id = 'fx-genie-paper-' + (++uid);
    let dead = false;

    /* ---------- texture papier (filtre partagé) ---------- */
    const defs = document.createElementNS(NS, 'svg');
    defs.setAttribute('class', 'fx-genie__defs');
    defs.setAttribute('aria-hidden', 'true');
    defs.setAttribute('focusable', 'false');
    defs.innerHTML =
      `<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">` +
      '<feTurbulence type="fractalNoise" baseFrequency="0.95 0.5" numOctaves="3" seed="11" result="n"/>' +
      '<feDiffuseLighting in="n" surfaceScale="0.9" diffuseConstant="1" result="lit"><feDistantLight azimuth="225" elevation="58"/></feDiffuseLighting>' +
      '<feComponentTransfer in="lit"><feFuncR type="linear" slope="1.2"/><feFuncG type="linear" slope="1.2"/><feFuncB type="linear" slope="1.2"/></feComponentTransfer>' +
      '</filter>';
    el.appendChild(defs);

    const grain = document.createElementNS(NS, 'svg');
    grain.setAttribute('class', 'fx-genie__grain');
    grain.setAttribute('aria-hidden', 'true');
    grain.setAttribute('focusable', 'false');
    grain.innerHTML = `<rect width="100%" height="100%" filter="url(#${id})"/>`;
    sheet.insertBefore(grain, sheet.firstChild);

    /* ---------- téléphone ---------- */
    const phoneBefore = phone.innerHTML;
    phone.innerHTML = PHONE;
    const device = phone.querySelector('.fx-genie__device');
    const screen = phone.querySelector('.fx-genie__screen');
    const bubble = phone.querySelector('.fx-genie__bubble');
    const thumb = phone.querySelector('.fx-genie__thumb');
    const line = phone.querySelector('.fx-genie__line');
    const meta = phone.querySelector('.fx-genie__meta');

    function cloneSheet(w, h) {
      const c = sheet.cloneNode(true);
      c.classList.remove('is-warping');
      c.classList.add('fx-genie__clone');
      c.removeAttribute('style');
      c.setAttribute('aria-hidden', 'true');
      c.querySelectorAll('[id]').forEach(n => n.removeAttribute('id'));
      c.style.width = w + 'px';
      c.style.height = h + 'px';
      return c;
    }

    let thumbClone = null;
    function fitThumb(W, H) {
      if (!thumbClone || thumbClone._w !== W || thumbClone._h !== H) {
        if (thumbClone) thumbClone.remove();
        thumbClone = cloneSheet(W, H);
        thumbClone._w = W; thumbClone._h = H;
        thumb.appendChild(thumbClone);
      }
      thumb.style.aspectRatio = W + ' / ' + H;
      const tw = thumb.getBoundingClientRect().width || 1;
      thumbClone.style.transform = 'scale(' + tw / W + ')';
    }

    /* ---------- mode statique (mouvement réduit) ou vivant ---------- */
    let live = null;

    function staticFit() {
      const r = sheet.getBoundingClientRect();
      fitThumb(r.width, r.height);
    }

    function setupLive() {
      el.classList.add('fx-genie--live');
      const stage = document.createElement('div');
      stage.className = 'fx-genie__stage';
      el.insertBefore(stage, sheet);
      stage.append(sheet, phone);
      const strips = document.createElement('div');
      strips.className = 'fx-genie__strips';
      strips.setAttribute('aria-hidden', 'true');
      strips.inert = true;
      stage.appendChild(strips);

      const S = {}, T = {};
      let axis = 'x', N = 0, W = 0, H = 0, L = 0, start = 0, list = [];
      let cur = -1, target = 0, rendered = -2, idle = 0, visible = false, warping = false;

      function build() {
        strips.textContent = '';
        list = [];
        for (let i = 0; i < N; i++) {
          const s0 = Math.round((i / N) * L);
          const s1 = i === N - 1 ? L : Math.min(L, Math.round(((i + 1) / N) * L) + 1); // 1 px de recouvrement
          const wrap = document.createElement('div');
          wrap.className = 'fx-genie__strip';
          const c = cloneSheet(W, H);
          if (axis === 'x') {
            wrap.style.width = (s1 - s0) + 'px'; wrap.style.height = H + 'px';
            c.style.left = -s0 + 'px'; c.style.top = '0px';
          } else {
            wrap.style.width = W + 'px'; wrap.style.height = (s1 - s0) + 'px';
            c.style.left = '0px'; c.style.top = -s0 + 'px';
          }
          wrap.appendChild(c);
          strips.appendChild(wrap);
          list.push({ el: wrap, q0: s0 / L, q1: s1 / L, len: s1 - s0 });
        }
        strips._key = N + axis + W + 'x' + H;
      }

      function measure() {
        const stacked = mqStacked.matches;
        axis = stacked ? 'y' : 'x';
        const st = stage.getBoundingClientRect();
        const sr = sheet.getBoundingClientRect();
        W = sr.width; H = sr.height;
        fitThumb(W, H);
        const tr = thumb.getBoundingClientRect();
        const dr = device.getBoundingClientRect();
        const sc = screen.getBoundingClientRect();
        S.x = sr.left - st.left; S.y = sr.top - st.top;
        T.x = tr.left - st.left; T.y = tr.top - st.top; T.w = tr.width; T.h = tr.height;
        L = axis === 'x' ? W : H;
        N = Math.max(12, Math.round(L / (FX.coarse || stacked ? 7 : 8)));
        N = Math.min(N, stacked ? 36 : 56);
        if (strips._key !== N + axis + W + 'x' + H) build();

        /* découpe : tout ce qui est avant le téléphone + l'écran ; la feuille passe sous le cadre */
        const x = v => (v - st.left).toFixed(1) + 'px', y = v => (v - st.top).toFixed(1) + 'px';
        const SL = x(sc.left + 1), SR = x(sc.right - 1), ST = y(sc.top + 1), SB = y(sc.bottom - 1);
        if (axis === 'x') {
          const DL = x(dr.left), MY = y((sc.top + sc.bottom) / 2);
          strips.style.clipPath = `polygon(0 0,${DL} 0,${DL} ${MY},${SL} ${MY},${SL} ${ST},${SR} ${ST},${SR} ${SB},${SL} ${SB},${SL} ${MY},${DL} ${MY},${DL} 100%,0 100%)`;
        } else {
          const DT = y(dr.top), MX = x((sc.left + sc.right) / 2);
          strips.style.clipPath = `polygon(0 0,100% 0,100% ${DT},${MX} ${DT},${MX} ${ST},${SR} ${ST},${SR} ${SB},${SL} ${SB},${SL} ${ST},${MX} ${ST},${MX} ${DT},0 ${DT})`;
        }

        if (stacked && copy) {
          const gap = parseFloat(getComputedStyle(el).rowGap) || 0;
          start = copy.offsetTop + copy.offsetHeight + gap;
        } else start = 0;
        rendered = -2;
      }

      function readP() {
        const r = el.getBoundingClientRect();
        const run = r.height - start - stage.offsetHeight;
        return run > 0 ? clamp01((-r.top - start) / run) : (r.top <= 0 ? 1 : 0);
      }

      function render(P) {
        rendered = P;
        const g = range(P, G0, G1);
        const s = easeInOut(clamp01(g / 0.5));
        const m = easeInOut(range(g, 0.4, 1));

        const wantWarp = g > 0;
        if (wantWarp !== warping) { warping = wantWarp; sheet.classList.toggle('is-warping', warping); }
        sheet.style.setProperty('--fx-genie-lift', (1 - range(g, 0, 0.1)).toFixed(3));
        strips.style.opacity = g > 0 ? (1 - smooth(range(g, 0.955, 1))).toFixed(3) : '0.01';

        if (g > 0 && g < 1) {
          let a, c0, c1, ta, tb, d0, d1;
          if (axis === 'x') { a = S.x; c0 = S.y; c1 = S.y + H; ta = T.x; tb = T.x + T.w; d0 = T.y; d1 = T.y + T.h; }
          else { a = S.y; c0 = S.x; c1 = S.x + W; ta = T.y; tb = T.y + T.h; d0 = T.x; d1 = T.x + T.w; }
          const D = ta - a;
          const far = a + m * D;
          const near = Math.min(a + L + m * D, tb);
          const span = near - far;
          const cs = a, inv = 1 / Math.max(1, ta - cs);
          const k0 = (d0 - c0) * s, k1 = (d1 - c1) * s;
          for (let i = 0; i < list.length; i++) {
            const it = list[i];
            const u0 = far + span * it.q0, u1 = far + span * it.q1;
            const e0 = u0 > cs ? smooth(Math.min(1, (u0 - cs) * inv)) : 0;
            const e1 = u1 > cs ? smooth(Math.min(1, (u1 - cs) * inv)) : 0;
            const lo0 = c0 + k0 * e0, hi0 = c1 + k1 * e0, lo1 = c0 + k0 * e1, hi1 = c1 + k1 * e1;
            it.el.style.transform = axis === 'x'
              ? quad(u0, lo0, u1, lo1, u1, hi1, u0, hi0, it.len, H)
              : quad(lo0, u0, hi0, u0, hi1, u1, lo1, u1, W, it.len);
          }
        } else if (g <= 0) {
          /* repos : bandes à plat, prêtes (pré-rastérisées) sous opacité nulle */
          for (let i = 0; i < list.length; i++) {
            const it = list[i];
            const u = (axis === 'x' ? S.x : S.y) + it.q0 * L;
            it.el.style.transform = axis === 'x'
              ? 'translate3d(' + u + 'px,' + S.y + 'px,0)'
              : 'translate3d(' + S.x + 'px,' + u + 'px,0)';
          }
        }

        thumb.style.opacity = smooth(range(g, 0.93, 0.99)).toFixed(3);
        const b = smooth(range(g, 0.72, 0.94));
        bubble.style.setProperty('--fx-genie-frame', b.toFixed(3));
        const t = smooth(range(P, TXT0, TXT1));
        line.style.opacity = t > 0 ? '1' : '0';
        line.style.clipPath = 'inset(-2px ' + ((1 - t) * 100).toFixed(2) + '% -2px 0)';
        meta.style.opacity = smooth(range(P, META0, META1)).toFixed(3);
      }

      const loop = FX.loop(dt => {
        target = readP();
        if (cur < 0) cur = target;
        cur += (target - cur) * (1 - Math.exp(-dt * 14));
        if (Math.abs(target - cur) < 1e-4) cur = target;
        if (cur !== rendered) render(cur);
        if (cur === target) { if (++idle > 8) loop.stop(); } else idle = 0;
      });
      const wake = () => { if (visible && !loop.running) { idle = 0; loop.start(); } };
      const relayout = () => { measure(); render(cur < 0 ? (cur = readP()) : cur); wake(); };

      addEventListener('scroll', wake, { passive: true });
      mqStacked.addEventListener('change', relayout);
      const offEl = FX.onResize(el, relayout);
      const offSheet = FX.onResize(sheet, relayout);
      const offVis = FX.whenVisible(el, () => { visible = true; wake(); }, () => { visible = false; loop.stop(); });
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (live) relayout(); });
      relayout();

      return {
        destroy() {
          loop.destroy(); offEl(); offSheet(); offVis();
          removeEventListener('scroll', wake);
          mqStacked.removeEventListener('change', relayout);
          sheet.classList.remove('is-warping');
          sheet.style.removeProperty('--fx-genie-lift');
          [thumb, line, meta].forEach(n => n.removeAttribute('style'));
          bubble.style.removeProperty('--fx-genie-frame');
          el.insertBefore(sheet, stage);
          el.insertBefore(phone, stage);
          stage.remove();
          el.classList.remove('fx-genie--live');
        },
      };
    }

    function setup() {
      if (dead) return;
      if (FX.reduced) {
        staticFit();
        const off = FX.onResize(sheet, staticFit);
        live = null;
        return { destroy: off };
      }
      live = setupLive();
      return live;
    }

    let mode = setup();
    FX.onReducedChange(() => {
      if (dead) return;
      mode.destroy(); live = null;
      mode = setup();
    });

    return {
      destroy() {
        dead = true;
        mode.destroy(); live = null;
        if (thumbClone) thumbClone.remove();
        phone.innerHTML = phoneBefore;
        grain.remove();
        defs.remove();
      },
    };
  });
})();
