/* DARQA · logique de la page : outils (audit, coach, formation), tarifs, liaisons avec les effets.
   Les effets visuels vivent dans /static/js/fx/ ; ce fichier ne fait que les relier aux parcours. */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
    const behavior = () => (reduce.matches ? 'auto' : 'smooth');
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const fmt = n => n.toLocaleString('fr-FR').replace(/ | /g, ' ');

  /* sur téléphone, le résultat apparaît sous le pli : on l'amène à l'écran */
  const toResult = out => {
    if (out.getBoundingClientRect().top > innerHeight * 0.62) out.scrollIntoView({behavior: behavior(), block: 'start'});
  };

  /* ---------- révélation : repli si animation-timeline n'est pas pris en charge ---------- */
  if (!(window.CSS && CSS.supports('animation-timeline: view()')) && 'IntersectionObserver' in window && !reduce.matches) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }),
      {rootMargin: '0px 0px -10% 0px', threshold: 0.12});
    $$('.reveal').forEach(n => { n.classList.add('io'); io.observe(n); });
  }

  /* ---------- barre de progression de lecture dans l'en-tête ---------- */
  const bar = $('.top .bar');
  let ticking = false;
  const onScroll = () => {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => {
      const max = document.documentElement.scrollHeight - innerHeight;
      bar.style.setProperty('--sp', max > 0 ? (scrollY / max).toFixed(4) : 0);
      ticking = false;
    });
  };
  addEventListener('scroll', onScroll, {passive: true}); onScroll();

  /* ---------- navigation : la section à l'écran est signalée (aria-current) ---------- */
  const navLinks = $$('.top nav a:not(.cta)');
  if ('IntersectionObserver' in window && navLinks.length) {
    const byId = new Map(navLinks.map(a => [a.getAttribute('href').slice(1), a]));
    const seen = new Map();
    const nio = new IntersectionObserver(es => {
      es.forEach(e => seen.set(e.target.id, e.isIntersecting));
      let cur = null;
      for (const id of byId.keys()) if (seen.get(id)) cur = id;
      navLinks.forEach(a => (a === byId.get(cur) ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
    }, {rootMargin: '-45% 0px -50% 0px'});
    byId.forEach((a, id) => { const t = document.getElementById(id); if (t) nio.observe(t); });
  }

  /* ---------- onglets accessibles (flèches, Début, Fin) ---------- */
  const tabs = $$('[role="tab"]');
  function select(tab, focus) {
    if (tab.getAttribute('aria-selected') === 'true') { if (focus) tab.focus(); return; }
    const go = () => tabs.forEach(t => {
      const on = t === tab;
      t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (document.startViewTransition && !reduce.matches) document.startViewTransition(go); else go();
    if (focus) tab.focus();
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => select(t));
    t.addEventListener('keydown', e => {
      const k = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1}[e.key];
      if (k === undefined) return;
      e.preventDefault(); select(tabs[(k + tabs.length) % tabs.length], true);
    });
  });
  $$('[data-open]').forEach(a => a.addEventListener('click', () => select($('#tab-' + a.dataset.open))));

  /* ---------- outils communs ---------- */
  function busy(btn, on, label) { btn.setAttribute('aria-busy', on); btn.querySelector('.lbl').textContent = label; }
  function countTo(node, target) {
    if (reduce.matches) { node.textContent = target; return; }
    const t0 = performance.now(), dur = 987;
    const step = now => {
      const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      node.textContent = Math.round(target * e);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  function gauge(value, colorVar, unit) {
    const g = el('div', 'gauge'); g.style.setProperty('--c', colorVar);
    const v = el('div', 'v'); const n = el('span', 'num', '0'); v.append(n, el('small', '', unit));
    g.append(v);
    requestAnimationFrame(() => requestAnimationFrame(() => { g.style.setProperty('--p', value); countTo(n, value); }));
    return g;
  }
  function failure(out, message) {
    const box = el('div', 'err'); box.setAttribute('role', 'alert');
    box.append(el('strong', '', message), el('p', '', 'Vérifiez votre saisie et réessayez. Si le problème continue, réessayez dans une minute.'));
    out.replaceChildren(box);
  }
  const SEV = {ok: ['s-ok', 'Conforme'], low: ['s-warn', 'À améliorer'], info: ['s-warn', 'À vérifier'], medium: ['s-warn', 'À corriger'], high: ['s-bad', 'Urgent']};

  /* ---------- 01 · audit du domaine, avec journal des contrôles ----------
     Le journal liste les contrôles réellement effectués par le serveur (darqa/scan.py) ;
     chaque ligne reste « en cours » jusqu'à la réponse, puis prend le statut renvoyé. Rien n'est simulé. */
  const CHECKS = [
    ['mx', 'Serveur de messagerie (MX)'], ['spf', 'SPF, expéditeurs autorisés'], ['dmarc', 'DMARC, anti-usurpation'],
    ['dnssec', 'DNSSEC, signature DNS'], ['https', 'HTTPS et certificat'], ['redirect', 'Redirection HTTP vers HTTPS'],
    ['hsts', 'En-tête HSTS'], ['csp', 'Politique CSP'], ['xcto', 'X-Content-Type-Options'],
    ['frame', 'Protection anti-clickjacking'], ['referrer', 'Referrer-Policy'],
  ];
  function scanLog(domain) {
    const log = el('div', 'log'); log.setAttribute('aria-hidden', 'true');
    const head = el('div', 'head'); head.append(el('span', '', '$ darqa scan ' + domain), el('span', '', 'lecture publique'));
    log.append(head);
    const rows = new Map();
    CHECKS.forEach(([key, label], i) => {
      const ln = el('div', 'ln'); ln.style.setProperty('--i', i);
      const st = el('span', 'st wait', 'en cours');
      ln.append(el('span', '', label), st);
      log.append(ln); rows.set(key, st);
    });
    return {log, rows};
  }
  async function resolveLog(rows, findings) {
    const byKey = new Map(findings.map(f => [f.key, f]));
    for (const [key, st] of rows) {
      const f = byKey.get(key);
      st.classList.remove('wait');
      if (!f) { st.className = 'st skip'; st.textContent = 'non vérifié'; }
      else if (f.ok) { st.className = 'st ok'; st.textContent = 'ok'; }
      else { st.className = 'st ' + (f.severity === 'high' ? 'bad' : 'warn'); st.textContent = (SEV[f.severity] || SEV.info)[1].toLowerCase(); }
      if (!reduce.matches) await wait(55);
    }
  }
  async function runScan(domain) {
    const out = $('#scanOut'), btn = $('#scanForm button[type=submit]');
    if (!domain.trim()) { failure(out, 'Saisissez un nom de domaine, par exemple mon-cabinet.ma.'); $('#domain').focus(); return; }
    busy(btn, true, 'Analyse en cours');
    const shown = domain.trim().replace(/^https?:\/\//i, '').split('/')[0].slice(0, 80);
    const {log, rows} = scanLog(shown);
    out.replaceChildren(log);
    const t0 = performance.now();
    try {
      const r = await fetch('/api/scan?domain=' + encodeURIComponent(domain.trim()));
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || "L'analyse n'a pas abouti.");
      const minShow = reduce.matches ? 0 : 900 - (performance.now() - t0);   /* laisser lire le journal */
      if (minShow > 0) await wait(minShow);
      await resolveLog(rows, d.findings);
      if (!reduce.matches) await wait(377);
      const todo = d.findings.filter(f => !f.ok && f.max);
      const head = el('div', 'res-head');
      const verdict = el('div', 'verdict');
      const level = d.score >= 70 ? ['s-ok', 'Bonne protection'] : d.score >= 50 ? ['s-warn', 'Protection partielle'] : ['s-bad', 'Domaine exposé'];
      verdict.append(el('span', 'pill ' + level[0], level[1] + ' · note ' + d.grade),
        el('strong', '', todo.length ? `${todo.length} point${todo.length > 1 ? 's' : ''} à corriger, du plus important au plus simple.` : 'Aucun point à corriger. Refaites le test après chaque changement chez votre hébergeur.'),
        el('span', 'meta', `${d.domain} · ${new Date(d.scanned_at).toLocaleString('fr-MA')}`));
      head.append(gauge(d.score, 'var(--accent)', '/ 100'), verdict);
      const order = {high: 0, medium: 1, low: 2, info: 3, ok: 4};
      const list = el('ul', 'list');
      [...d.findings].sort((a, b) => (order[a.severity] ?? 5) - (order[b.severity] ?? 5)).forEach((f, i) => {
        const li = el('li'); li.style.setProperty('--i', i);
        const [cls, txt] = SEV[f.severity] || ['s-warn', 'À vérifier'];
        const pts = el('span', 'pts'); pts.append(el('span', 'pill ' + cls, txt), el('span', '', f.max ? `${f.points}/${f.max}` : 'info'));
        li.append(el('span', 'lab', f.label), pts, el('span', 'det', f.detail));
        if (f.fix_fr) { const fx = el('div', 'fix'); const dj = el('span', 'dj', f.fix_darija || ''); dj.lang = 'ary'; fx.append(el('span', 'fr', f.fix_fr), dj); li.append(fx); }
        list.append(li);
      });
      out.replaceChildren(head, list, el('p', 'note', d.notice));
      toResult(out);
    } catch (e) { failure(out, e.message === 'Failed to fetch' ? 'Connexion au service impossible.' : e.message); }
    finally { busy(btn, false, "Lancer l'audit"); }
  }
  $('#scanForm').addEventListener('submit', e => { e.preventDefault(); runScan($('#domain').value); });
  $('#heroForm').addEventListener('submit', e => {
    e.preventDefault();
    const v = $('#heroDomain').value;
    $('#domain').value = v; select($('#tab-scan'));
    $('#outils').scrollIntoView({behavior: behavior(), block: 'start'});
    runScan(v);
  });

  /* ---------- 02 · coach ---------- */
  $$('.ex').forEach(b => b.addEventListener('click', () => { const m = $('#msg'); m.value = b.dataset.ex; m.focus(); }));
  const disintegrate = (node, opts) => (window.DarqaFX && typeof DarqaFX.disintegrate === 'function' && !reduce.matches)
    ? Promise.resolve(DarqaFX.disintegrate(node, opts)).catch(() => {}) : Promise.resolve();

  async function runCoach() {
    const out = $('#coachOut'), btn = $('#coachForm button[type=submit]'), text = $('#msg').value;
    if (!text.trim()) { failure(out, 'Collez d\'abord le message reçu, ou choisissez un exemple.'); $('#msg').focus(); return; }
    busy(btn, true, 'Lecture du message'); out.replaceChildren(el('div', 'skel'));
    try {
      const r = await fetch('/api/message', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text})});
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || "L'analyse n'a pas abouti.");
      const lv = {eleve: ['s-bad', 'Risque élevé', 'var(--bad)'], moyen: ['s-warn', 'Prudence', 'var(--warn)'], faible: ['s-ok', 'Risque faible', 'var(--ok)']}[d.level] || ['s-warn', 'Prudence', 'var(--warn)'];
      const bubble = el('div', 'bubble'); bubble.append(el('small', '', 'Message analysé'), document.createTextNode(text.length > 220 ? text.slice(0, 220) + '…' : text));
      const head = el('div', 'res-head'); const verdict = el('div', 'verdict');
      verdict.append(el('span', 'pill ' + lv[0], lv[1]), el('strong', '', d.advice_fr),
        el('span', 'meta', 'Moteur : ' + (d.engine === 'ia' ? 'IA, contrôlée par des règles' : 'règles explicables')));
      head.append(gauge(d.score, lv[2], 'risque'), verdict);
      const list = el('ul', 'list');
      (d.signals || []).forEach((s, i) => {
        const li = el('li'); li.style.setProperty('--i', i);
        li.append(el('span', 'lab', typeof s === 'string' ? s : s.label), el('span', 'pts', typeof s === 'string' ? '' : '+' + s.weight));
        list.append(li);
      });
      const adv = el('div', 'advice'); const dj = el('p', 'dj', d.advice_darija); dj.lang = 'ary';
      adv.append(el('p', '', 'En darija :'), dj);
      out.replaceChildren(bubble, head, ...(list.children.length ? [list] : []), adv);
      toResult(out);
      /* risque élevé : le message se désagrège, il ne reste que l'avertissement */
      if (d.level === 'eleve') {
        await wait(reduce.matches ? 0 : 1597);
        if (!bubble.isConnected) return;
        await disintegrate(bubble, {});
        const stamp = el('p', 'blocked', 'Message mis de côté · ne répondez pas, ne cliquez pas');
        bubble.replaceWith(stamp);
      }
    } catch (err) { failure(out, err.message === 'Failed to fetch' ? 'Connexion au service impossible.' : err.message); }
    finally { busy(btn, false, 'Analyser le message'); }
  }
  $('#coachForm').addEventListener('submit', e => { e.preventDefault(); runCoach(); });

  /* ---------- arène : un message lancé part vers le coach ---------- */
  document.addEventListener('fx:select', async e => {
    const {msg, card} = e.detail || {};
    if (!msg) return;
    select($('#tab-coach'));
    const target = $('#msg');
    const r = target.getBoundingClientRect();
    const toward = {x: r.left + r.width / 2, y: r.top + r.height / 2};
    const flight = card ? disintegrate(card, {toward}) : Promise.resolve();
    target.value = msg;
    $('#outils').scrollIntoView({behavior: behavior(), block: 'start'});
    await flight;
    runCoach();
  });

  /* ---------- 03 · micro-formation ---------- */
  const QUIZ = [
    {q: "Un « conseiller » de votre banque vous appelle et demande le code reçu par SMS pour « annuler une opération ». Que faites-vous ?",
     a: ["Je donne le code, c'est la banque", "Je raccroche et j'appelle le numéro au dos de ma carte", "Je donne seulement la moitié du code"], ok: 1,
     fb: "Aucune banque ne demande un code reçu par SMS.", dj: "7ta bank ma kat tlob lcode li jak f SMS."},
    {q: "Un e-mail du « directeur » demande un virement urgent vers un nouveau RIB, en toute discrétion.",
     a: ["J'exécute, c'est le directeur", "Je vérifie de vive voix par un numéro connu avant tout virement", "Je réponds à l'e-mail pour confirmer"], ok: 1,
     fb: "Changement de RIB, urgence et secret : c'est la fraude au président.", dj: "T2ekked b telephone 9bel ay virement."},
    {q: "Un SMS « Amana : votre colis est bloqué, payez 12 DH de frais » contient un lien raccourci.",
     a: ["Je paie, ce n'est que 12 DH", "J'ouvre le lien pour voir", "Je ne clique pas et je vérifie sur le site officiel"], ok: 2,
     fb: "Le petit montant sert à voler les données de la carte bancaire.", dj: "Ma tclikich 3la liens dyal colis, chouf f site rasmi."},
  ];
  let answered = 0, good = 0;
  const prog = $('#quizProgress'); prog.append(el('span', '', 'Progression'));
  const bars = QUIZ.map(() => { const i = el('i'); prog.append(i); return i; });
  QUIZ.forEach((item, qi) => {
    const fs = el('fieldset', 'q'); const lg = el('legend');
    lg.append(el('span', 'num', String(qi + 1).padStart(2, '0')), document.createTextNode(item.q)); fs.append(lg);
    const fb = el('div', 'fb'); fb.setAttribute('aria-live', 'polite');
    const labels = item.a.map((txt, j) => {
      const lab = el('label', 'opt'); const r = el('input'); r.type = 'radio'; r.name = 'q' + qi; r.value = j;
      r.addEventListener('change', () => {
        fs.querySelectorAll('input').forEach(x => x.disabled = true);
        labels[item.ok].classList.add('right');
        const right = j === item.ok; answered++; if (right) good++;
        bars[qi].classList.add('done');
        fb.className = 'fb ' + (right ? 'good' : 'soft');
        const dj = el('span', '', 'Darija : ' + item.dj); dj.lang = 'ary';
        fb.replaceChildren(el('b', '', right ? 'Bon réflexe.' : 'Pas tout à fait, et c\'est normal.'), document.createTextNode(item.fb + ' '), dj);
        $('#quizScore').textContent = answered === QUIZ.length
          ? `Terminé : ${good} bonne${good > 1 ? 's' : ''} réponse${good > 1 ? 's' : ''} sur ${QUIZ.length}. Demain, une nouvelle question.`
          : `${answered} question${answered > 1 ? 's' : ''} sur ${QUIZ.length}`;
      });
      lab.append(r, el('span', '', txt)); fs.append(lab); return lab;
    });
    fs.append(fb); $('#quizBox').append(fs);
  });

  /* ---------- tarifs : prix catalogue ou devis pour votre équipe ----------
     Grille du dossier (section offres) : Essentiel 199 MAD HT/mois jusqu'à 10 postes ;
     PME 25 MAD HT/utilisateur/mois (11 à 50) ; Pro 35 MAD HT/utilisateur/mois (50 à 250) + 2 500 MAD HT de mise en service. */
  const plans = $('#plans'), seats = $('#seats'), seatsOut = $('#seatsOut'), live = $('#quoteLive');
  const viewBtns = $$('[data-view]');
  function quote(n) {
    const ess = n <= 10 ? 199 : null;
    const pme = 25 * n, pro = 35 * n;
    const best = n <= 10 ? 'essentiel' : n < 50 ? 'pme' : 'pro';
    return {
      essentiel: {fit: n <= 10, fitTxt: n <= 10 ? 'Adapté à votre équipe' : 'Limité à 10 postes', month: ess, year: ess && ess * 12},
      pme: {fit: n >= 11 && n <= 50, fitTxt: n >= 11 && n <= 50 ? 'Adapté à votre équipe' : n < 11 ? 'Prévu à partir de 11 utilisateurs' : 'Limité à 50 utilisateurs', month: pme, year: pme * 12},
      pro: {fit: n >= 50, fitTxt: n >= 50 ? 'Adapté à votre équipe' : 'Prévu à partir de 50 utilisateurs', month: pro, year: pro * 12 + 2500},
      best,
    };
  }
  function renderQuote() {
    const n = +seats.value;
    seatsOut.textContent = n;
    seats.style.setProperty('--fill', ((n - 1) / 249 * 100).toFixed(2) + '%');
    const q = quote(n);
    $$('[data-seats]').forEach(x => x.textContent = n);
    ['essentiel', 'pme', 'pro'].forEach(k => {
      const li = plans.querySelector(`[data-plan="${k}"]`), v = q[k];
      li.classList.toggle('best', q.best === k);
      const fit = li.querySelector('[data-fit]');
      fit.textContent = q.best === k ? 'Recommandé pour ' + n + ' salarié' + (n > 1 ? 's' : '') : v.fitTxt;
      fit.className = 'fit ' + (v.fit ? 'yes' : 'no');
      li.querySelector('[data-total]').textContent = v.month == null ? '—' : fmt(v.month) + ' MAD';
      li.querySelector('[data-month]').textContent = v.month == null ? '—' : fmt(v.month);
      li.querySelector('[data-year]').textContent = v.year == null ? '—' : fmt(v.year);
    });
    const b = q[q.best];
    live.textContent = `${n} salarié${n > 1 ? 's' : ''} : offre ${({essentiel: 'Essentiel', pme: 'PME', pro: 'Pro'})[q.best]}, ${fmt(b.month)} MAD HT par mois.`;
  }
  function setView(team) {
    plans.classList.toggle('team', team);
    viewBtns.forEach(b => b.setAttribute('aria-pressed', String((b.dataset.view === 'team') === team)));
    $$('.plan').forEach(li => {
      const front = li.querySelector('.front'), back = li.querySelector('.back');
      front.inert = team; back.inert = !team;
      front.setAttribute('aria-hidden', String(team)); back.setAttribute('aria-hidden', String(!team));
      back.querySelectorAll('a').forEach(a => a.tabIndex = team ? 0 : -1);
    });
  }
  viewBtns.forEach(b => b.addEventListener('click', () => setView(b.dataset.view === 'team')));
  seats.addEventListener('input', () => { renderQuote(); if (!plans.classList.contains('team')) setView(true); });
  renderQuote(); setView(false);
})();
