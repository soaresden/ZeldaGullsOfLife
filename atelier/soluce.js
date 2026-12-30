/* La soluce : une fenêtre qui tient entière dans l'écran, sans défiler (les listes et les textes longs se feuillettent).
   Le parcours : les étapes du jeu dans l'ordre, une case chacune, les indices ouverts un par un. Tout compléter : les
   catégories de l'écran de progression du jeu. Les deux vues cochent les mêmes éléments. Rien n'est nommé avant un clic.
   Le plan : soluce-textes.js ; les phrases : soluce/LANGUE.js, celle de la page seulement. La progression reste dans le
   navigateur, la même dans toutes les langues. */
(() => {
  const D = window.SOLUCE, boite = document.getElementById('soluce'), ICI = document.currentScript.src.replace(/[^/]*$/, '');
  if (!D || !boite || !boite.showModal) return;

  /* La typographie de chaque langue : les guillemets, et ce qui sépare un nombre de son % */
  const FINE = '\u202f', TYPO = {
    en: ['“', '”', ''], fr: ['«' + FINE, FINE + '»', FINE], pt: ['“', '”', ''], de: ['„', '“', FINE], es: ['«', '»', FINE]
  };
  const LANGUE = TYPO[window.SB_LANG] ? window.SB_LANG : 'en', [OUVRANT, FERMANT, CENT] = TYPO[LANGUE];
  function typo(s) {
    s = s.replace(/"([^"]*)"/g, (_, x) => OUVRANT + x + FERMANT).replace(/'/g, '’').replace(/(\d)[ \u00a0]?%/g, '$1' + CENT + '%');
    return LANGUE === 'fr' ? s.replace(/ ([!?;])/g, FINE + '$1').replace(/ :/g, '\u00a0:') : s;
  }

  /* ── Les phrases de la langue, rangées avec le plan ── */
  let X = null;
  const etapes = [], elements = new Map(), listes = [...D.listes, ...D.bonus];
  const pluriel = window.Intl && Intl.PluralRules ? new Intl.PluralRules(LANGUE) : { select: (n) => (n === 1 ? 'one' : 'other') };
  /* une phrase de l'interface ; n : le nombre (il choisit entre le singulier et le pluriel) ou le nom qu'elle contient */
  function T(cle, n) {
    const p = X.ui[cle];
    return typo(Array.isArray(p) ? p[pluriel.select(n) === 'one' ? 0 : 1] : p).replace('{n}', () => n);
  }
  const nomDe = (l) => typo([].concat(X.listes[l.id])[0]), noteDe = (l) => (Array.isArray(X.listes[l.id]) ? typo(X.listes[l.id][1]) : null);
  function ranger() {
    X = window.SOLUCE_TEXTES;
    D.iles.forEach((ile, n) => ile.etapes.forEach((e) => {
      const [titre, probleme, ...indices] = X.etapes[e.id].map(typo);
      etapes.push({ id: e.id, ile: n + 1, plus: !!e.plus, titre, probleme, indices, gain: e.gain ? e.gain.split(' ') : [e.id] });
    }));
    for (const l of listes) {
      let coffre = 0, avant = 0;
      for (const e of l.els) {
        const mots = X.elements[e.id];
        if (typeof mots === 'string') {
          coffre = e.ile === avant ? coffre + 1 : 1;
          avant = e.ile;
          elements.set(e.id, { ...e, nom: T('coffre', coffre), vrai: T('coffre', coffre), ou: typo(mots) });
        } else if (mots) {
          const [nom, vrai, ou] = mots.map(typo);
          elements.set(e.id, { ...e, nom, vrai, ou });
        } else elements.set(e.id, { id: e.id });
      }
    }
  }
  const etape = (id) => etapes.find((e) => e.id === id);
  const de = (ile) => etapes.filter((e) => e.ile === ile);

  /* ── La progression : c les cases cochées, i les îles ouvertes, h les indices ouverts de chaque étape. Les identifiants
     inconnus (une autre version de la page) sont gardés. Sans stockage permis, tout marche, le temps de la visite. ── */
  const CLE = 'gulls.soluce.1', PREFIXE = 'GULLS1:', BON = /^[a-z0-9.-]{1,32}$/;
  let stockage = true, etat = lire();
  function lire() {
    let j = null;
    try { j = JSON.parse(localStorage.getItem(CLE)); } catch (_) { /* rien de gardé, ou illisible */ }
    const ids = (x) => new Set((Array.isArray(x) ? x : []).filter((s) => typeof s === 'string' && BON.test(s)));
    const h = {};
    if (j && j.h && typeof j.h === 'object') for (const k in j.h) if (BON.test(k) && j.h[k] > 0) h[k] = Math.min(3, j.h[k] | 0);
    return { c: ids(j && j.c), i: ids(j && j.i).add('ile.1'), h };
  }
  function garder() {
    try { localStorage.setItem(CLE, JSON.stringify({ v: 1, c: [...etat.c], i: [...etat.i], h: etat.h })); stockage = true; } catch (_) { stockage = false; }
  }
  const ouverte = (ile) => etat.i.has('ile.' + ile);
  const faits = (ids) => ids.filter((id) => etat.c.has(id)).length;
  const finie = (e) => faits(e.gain) === e.gain.length;
  function cocher(ids, oui) {
    const fini = !suivante();
    for (const id of ids) { if (oui) etat.c.add(id); else etat.c.delete(id); }
    garder();
    suivis.forEach((f) => f());
    ajuster();
    if (vue && vue.nom === 'parcours' && fini !== !suivante()) montrer(cleActive());
  }

  /* Les comptes, comme dans le jeu : 3 cœurs au départ, 4 quarts font un cœur ; 20 points par sorte, arrondis en dessous
     (la chanson avec les couplets ; les cœurs, au prorata des 36 quarts à gagner) */
  function compte(l) {
    const n = faits(l.els.map((e) => e.id));
    return l.id === 'coeurs' ? 3 + n + Math.floor(compte(liste('quarts')) / 4) : n;
  }
  const liste = (id) => listes.find((l) => l.id === id);
  const total = (l) => l.max || l.els.length;
  function pourcent() {
    const n = (id) => compte(liste(id)), part = (x, sur) => Math.floor(x * 20 / sur);
    const quarts = 4 * faits(liste('coeurs').els.map((e) => e.id)) + n('quarts');
    return part(n('couplets') + n('chanson'), 9) + part(quarts, 36) + part(n('objets'), 18) + part(n('anneaux'), 5) + part(n('coffres'), 57);
  }

  /* ── De quoi fabriquer la page ── */
  function h(balise, attrs, ...enfants) {
    const e = document.createElement(balise);
    for (const k in attrs) {
      if (k === 'onclick') e.addEventListener('click', attrs[k]);
      else if (attrs[k] === true) e.setAttribute(k, '');
      else if (attrs[k] !== false && attrs[k] != null) e.setAttribute(k, attrs[k]);
    }
    e.append(...enfants.filter((x) => x != null));
    return e;
  }
  const bouton = (texte, cle, onclick, attrs) => h('button', { type: 'button', 'data-k': cle, onclick, ...attrs }, texte);
  let suivis = [];
  const suivre = (f) => { f(); suivis.push(f); };
  let numero = 0;
  /* une vraie case et son nom ; ids : ce qu'elle coche (une partie seulement : la case est à moitié) */
  function caseDe(ids, cle, nom, attrs) {
    const id = 'soluce-case-' + (++numero);
    const c = h('input', { type: 'checkbox', id, 'data-k': cle }), l = h('label', { for: id, ...attrs });
    c.addEventListener('change', () => cocher(ids, c.checked));
    suivre(() => {
      const n = faits(ids);
      c.checked = n === ids.length;
      c.indeterminate = n > 0 && n < ids.length;
      l.replaceChildren(h('span', {}, ...[].concat(nom())));
    });
    return [c, l];
  }

  /* ── Où l'on est ; le chemin du retour ── */
  const corps = boite.querySelector('.corps'), onglets = [...boite.querySelectorAll('[data-vue]')];
  let vue = null, chemin = [];
  const cleActive = () => (document.activeElement && corps.contains(document.activeElement) ? document.activeElement.dataset.k : null);
  function aller(suite) { chemin.push({ vue, cle: cleActive() }); vue = suite; montrer('titre'); }
  function rester(changes, cle) { vue = { ...vue, ...changes }; montrer(cle === undefined ? cleActive() : cle); }
  function retour() { const p = chemin.pop(); if (!p) return; vue = p.vue; montrer(p.cle); }
  function onglet(nom) {
    chemin = [];
    vue = nom === 'parcours' ? ici() : { nom };
    montrer(null);
  }
  /* la première étape pas encore cochée (celles « en plus » n'arrêtent personne) */
  const suivante = () => etapes.find((e) => !e.plus && !finie(e));
  function ici() {
    const e = suivante();
    return { nom: 'parcours', ile: e ? e.ile : D.iles.length, sur: e ? e.id : null };
  }

  function montrer(cle) {
    suivis = [];
    corps.replaceChildren();
    corps.className = 'corps vue-' + vue.nom;
    const tab = { parcours: 'parcours', etape: 'parcours', trucs: 'trucs', truc: 'trucs' }[vue.nom] || 'tout';
    onglets.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.vue === (vue.onglet || tab))));
    vues[vue.nom]();
    ajuster();
    if (cle) {
      const e = [...corps.querySelectorAll('[data-k]')].find((x) => x.dataset.k === cle && !x.disabled) || corps.querySelector('[data-k=titre]');
      if (e) e.focus({ preventScroll: true });
    }
  }

  /* Les langues n'ont pas toutes la même longueur : un nom trop long pour sa place s'écrit un peu plus petit */
  function ajuster() {
    for (const e of boite.querySelectorAll('button, h2, h3, .rang label')) {
      e.style.fontSize = '';
      if (e.scrollWidth <= e.clientWidth + 1 && e.scrollHeight <= e.clientHeight + 1) continue;
      const taille = parseFloat(getComputedStyle(e).fontSize);
      for (let k = .94; k > .6 && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1); k -= .04) e.style.fontSize = taille * k + 'px';
    }
  }

  /* Une liste sur plusieurs pages : autant de rangs que la place en laisse. vue.sur : le rang à montrer. */
  function feuilleter(rangs, sur) {
    const zone = h('div', { class: 'liste', role: 'list' });
    corps.append(zone);
    const style = getComputedStyle(zone), r = parseFloat(style.getPropertyValue('--r')), ecart = parseFloat(style.rowGap) || 0;
    const cols = zone.clientWidth >= 30 * parseFloat(style.fontSize) + 60 ? 2 : 1;
    const place = () => Math.max(1, Math.floor((zone.clientHeight + ecart) / (r + ecart)));
    let lignes = place(), pages = 1, page = 0;
    if (rangs.length <= lignes * cols) lignes = Math.ceil(rangs.length / cols);
    else {
      const bas = h('div', { class: 'pages' });
      corps.append(bas);
      lignes = place();
      pages = Math.ceil(rangs.length / (lignes * cols));
      page = Math.floor(Math.max(0, sur) / (lignes * cols));
      const vers = (p, cle) => () => rester({ rang: p * lignes * cols }, cle);
      bas.append(bouton('◀', 'avant', vers(page - 1, 'avant'), { 'aria-label': T('pageAvant'), disabled: page === 0 }),
        h('span', { role: 'status' }, (page + 1) + ' / ' + pages),
        bouton('▶', 'apres', vers(page + 1, 'apres'), { 'aria-label': T('pageApres'), disabled: page === pages - 1 }));
    }
    const debut = page * lignes * cols, vus = rangs.slice(debut, debut + lignes * cols);
    zone.style.gridTemplateRows = 'repeat(' + lignes + ', ' + r + 'px)';
    zone.style.gridTemplateColumns = 'repeat(' + cols + ', minmax(0, 1fr))';
    zone.append(...vus.map((f) => f()));
  }

  /* La boîte de texte du jeu : écrit aussi gros que la place le permet (la même taille pour tous les textes de la page) ;
     un texte trop long se lit en plusieurs fois, coupé entre deux phrases */
  function dire(zone, texte, tous = [texte]) {
    const p = h('p', {}), suite = bouton('', 'suite', null, { class: 'suite' });
    zone.replaceChildren(p);
    const tient = (s) => { p.textContent = s; return p.scrollHeight <= p.clientHeight + 1; };
    for (const k of [1.5, 1.35, 1.2, 1.05]) { p.style.fontSize = 'calc(' + k + ' * var(--f))'; if (tous.every(tient)) break; }
    if (tient(texte)) return;
    zone.append(suite);
    suite.textContent = '▼ 1 / 1';
    const bouts = [];
    let reste = texte;
    while (reste) {
      if (tient(reste)) { bouts.push(reste); break; }
      const mots = reste.split(' ');
      let n = 1;
      while (n < mots.length && tient(mots.slice(0, n + 1).join(' '))) n++;
      let k = n;
      while (k > 1 && !/[.!?…”“»)]$/.test(mots[k - 1])) k--;
      if (k < n / 3) k = n;
      bouts.push(mots.slice(0, k).join(' '));
      reste = mots.slice(k).join(' ');
    }
    let i = 0;
    const lireBout = () => {
      p.textContent = bouts[i];
      suite.textContent = (i < bouts.length - 1 ? '▼ ' : '▲ ') + (i + 1) + ' / ' + bouts.length;
      suite.setAttribute('aria-label', i < bouts.length - 1 ? T('lireSuite') : T('relire'));
    };
    suite.addEventListener('click', () => { i = (i + 1) % bouts.length; lireBout(); });
    lireBout();
  }

  const titre = (texte, ...plus) => h('div', { class: 'titre' }, h('h3', { tabindex: -1, 'data-k': 'titre' }, texte), ...plus);
  const nomIle = (n) => T('ile', n) + ' · ' + (ouverte(n) ? typo(X.iles[n - 1][0]) : '???');

  /* Avant d'ouvrir une île : un mot, deux boutons */
  function demander(texte, oui, ouiFait, non, nonFait) {
    corps.append(h('div', { class: 'demande' }, h('p', { tabindex: -1, 'data-k': 'titre' }, texte),
      h('div', { class: 'deux' }, bouton(oui, 'oui', ouiFait, { class: 'fort' }), bouton(non, 'non', nonFait))));
  }
  const prevenir = (n, fait, non) => demander(
    T('ouvrir', n), T('ouvrirOui'), () => { etat.i.add('ile.' + n); garder(); fait(); }, T('ouvrirNon'), non);

  /* ── Les vues ── */
  const vues = {
    parcours() {
      const ruban = h('div', { class: 'ruban' });
      D.iles.forEach((_, k) => {
        const n = k + 1, b = bouton('', 'ile' + n, () => rester({ ile: n, sur: null, rang: null }, 'ile' + n), { 'aria-pressed': String(vue.ile === n) });
        suivre(() => {
          const s = de(n), x = s.filter(finie).length, ferme = s.filter((e) => !e.plus).every(finie);
          b.replaceChildren(ouverte(n) ? h('i', { class: 'embleme', style: '--n:' + k }) : '?', ...(ferme ? [h('b', {}, '✓')] : []));
          b.setAttribute('aria-label', nomIle(n) + ', ' + x + ' / ' + s.length);
          b.style.setProperty('--p', x / s.length);
        });
        ruban.append(b);
      });
      corps.append(ruban);
      const n = vue.ile, s = de(n), nombre = h('span', { class: 'nombre' });
      if (!ouverte(n)) {
        corps.append(titre(nomIle(n)));
        prevenir(n, () => rester({ sur: null, rang: null }, 'titre'),
          () => { let k = n - 1; while (k > 1 && !ouverte(k)) k--; rester({ ile: k, sur: null, rang: null }, 'titre'); });
        return;
      }
      suivre(() => { nombre.textContent = s.filter(finie).length + ' / ' + s.length; });
      corps.append(titre(nomIle(n), h('small', {}, typo(X.iles[n - 1][1])), nombre));
      const la = suivante();
      if (!la) corps.append(h('p', { class: 'mot', role: 'status' }, T('bravo')));
      const rang = vue.rang != null ? vue.rang : s.findIndex((e) => e.id === (vue.sur || (la && la.id)));
      const ligne = (e) => () => {
        const [c, l] = caseDe(e.gain, 'c' + e.id, () => [e.titre, e.plus ? h('small', {}, ' · ' + T('enPlus')) : null]);
        const d = h('div', { class: 'rang', role: 'listitem' }, c, l,
          bouton(T('aide'), 'a' + e.id, () => aller({ nom: 'etape', id: e.id }), { 'aria-label': T('aideDe', e.titre) }));
        suivre(() => {
          const x = suivante();
          if (x && x.id === e.id) d.setAttribute('aria-current', 'step'); else d.removeAttribute('aria-current');
          d.classList.toggle('fait', finie(e));
        });
        return d;
      };
      feuilleter(s.map(ligne), rang < 0 ? 0 : rang);
    },

    /* Une étape : le problème, puis les indices, chacun après le précédent */
    etape() {
      const e = etape(vue.id), k = etapes.indexOf(e), apres = etapes[k + 1];
      if (!ouverte(e.ile)) {
        corps.append(titre(nomIle(e.ile)));
        prevenir(e.ile, () => rester({}, 'titre'), retour);
        return;
      }
      const [c, l] = caseDe(e.gain, 'case', () => e.titre);
      const zone = h('div', { class: 'dit', 'aria-live': 'polite' }), choix = h('div', { class: 'indices' });
      const noms = [T('indice1'), T('indice2'), T('solution')];
      const vus = () => etat.h[e.id] || 0;
      const boutons = noms.map((nom, i) => bouton(nom, 'i' + i, () => {
        if (i >= vus()) { etat.h[e.id] = i + 1; garder(); }
        vue.lu = i;
        lireIndice();
      }));
      const lireIndice = () => {
        boutons.forEach((b, i) => {
          b.disabled = i > vus();
          b.classList.toggle('vu', i < vus());
          b.setAttribute('aria-pressed', String(vue.lu === i));
        });
        dire(zone, vue.lu == null ? T('caches') : e.indices[vue.lu], e.indices);
      };
      choix.append(...boutons);
      corps.append(h('div', { class: 'haut' }, bouton(T('retour'), 'retour', retour),
        h('small', {}, T('ile', e.ile) + ' · ' + (de(e.ile).indexOf(e) + 1) + ' / ' + de(e.ile).length),
        apres ? bouton(T('etapeApres'), 'suivante', () => { vue = { ...vue, id: apres.id, lu: null }; parcoursSous(apres); montrer('titre'); }, { 'aria-label': T('etapeSuivante') }) : h('span', {})),
      h('div', { class: 'nom' }, c, l),
      h('p', { class: 'probleme', tabindex: -1, 'data-k': 'titre' }, e.probleme), choix, zone);
      lireIndice();
    },

    tout() {
      const barre = h('div', { class: 'barre', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-label': T('progression') }, h('i', {})), p = h('b', {});
      suivre(() => { const x = pourcent(); barre.style.setProperty('--p', x / 100); barre.setAttribute('aria-valuenow', x); p.textContent = typo(x + '%'); });
      corps.append(h('div', { class: 'total' }, h('h3', { tabindex: -1, 'data-k': 'titre' }, T('total')), barre, p));
      const carte = (l) => {
        const n = h('span', { class: 'nombre' }), b = bouton('', 'l' + l.id, () => aller({ nom: 'categorie', id: l.id }));
        b.append(h('span', {}, nomDe(l)), n);
        suivre(() => { n.textContent = compte(l) + ' / ' + total(l); b.style.setProperty('--p', compte(l) / total(l)); b.classList.toggle('plein', compte(l) === total(l)); });
        return b;
      };
      corps.append(h('div', { class: 'cartes' }, ...D.listes.map(carte)),
        h('p', { class: 'mot' }, T('bonus')),
        h('div', { class: 'cartes extra' }, ...D.bonus.map(carte)),
        h('div', { class: 'deux' }, bouton(T('vider'), 'vider', () => aller({ nom: 'vider' })),
          bouton(T('appareil'), 'code', () => aller({ nom: 'code' }))),
        h('p', { class: 'mot', role: 'status' }, vue.mot || (stockage ? '' : T('refus'))));
    },

    categorie() {
      const l = liste(vue.id), n = h('span', { class: 'nombre' });
      suivre(() => { n.textContent = compte(l) + ' / ' + total(l); });
      corps.append(h('div', { class: 'haut' }, bouton(T('retour'), 'retour', retour), titre(nomDe(l), n)));
      if (noteDe(l)) corps.append(h('p', { class: 'mot' }, noteDe(l)));
      feuilleter(l.els.map((x) => () => {
        const e = elements.get(x.id);
        const nom = () => (!e.ile ? '???' : [h('small', {}, T('ile', e.ile) + ' · '), !ouverte(e.ile) ? '???' : etat.c.has(e.id) ? e.vrai : e.nom]);
        const [c, lab] = caseDe([e.id], 'c' + e.id, nom), d = h('div', { class: 'rang', role: 'listitem' }, c, lab);
        if (e.ile) d.append(bouton(T('ou'), 'o' + e.id, () => aller({ nom: 'ou', id: e.id }), { 'aria-label': T('ouDe', e.ile) + ', ' + (ouverte(e.ile) ? e.nom : '???') }));
        suivre(() => d.classList.toggle('fait', etat.c.has(e.id)));
        return d;
      }), vue.rang || 0);
    },

    /* Où est un élément ; de là, les indices de l'étape qui le donne */
    ou() {
      const e = elements.get(vue.id);
      if (!ouverte(e.ile)) {
        corps.append(titre(nomIle(e.ile)));
        prevenir(e.ile, () => rester({}, 'titre'), retour);
        return;
      }
      const [c, l] = caseDe([e.id], 'case', () => e.vrai), zone = h('div', { class: 'dit' });
      corps.append(h('div', { class: 'haut' }, bouton(T('retour'), 'retour', retour), h('h3', { tabindex: -1, 'data-k': 'titre' }, nomIle(e.ile))),
        h('div', { class: 'nom' }, c, l), zone,
        h('div', { class: 'deux' }, bouton(T('indices'), 'indices', () => aller({ nom: 'etape', id: e.e, onglet: 'tout' }))));
      dire(zone, e.ou);
    },

    vider() {
      const n = etat.c.size;
      corps.append(titre(T('viderTitre')));
      demander(T('viderTexte', n), T('viderOui'), () => { cocher([...etat.c], false); chemin = []; vue = { nom: 'tout', mot: T('viderFait') }; montrer('titre'); }, T('non'), retour);
    },

    /* La progression en un code : les cases et les îles ouvertes. Coller un code ajoute, sans rien enlever. */
    code() {
      const mien = h('input', { type: 'text', readonly: true, id: 'soluce-code', value: PREFIXE + btoa([...etat.c, ...etat.i].join(' ')), 'data-k': 'mien' });
      const autre = h('input', { type: 'text', id: 'soluce-colle', placeholder: PREFIXE + '…', autocomplete: 'off', spellcheck: 'false', 'data-k': 'autre' });
      const mot = h('p', { class: 'mot', role: 'status' });
      const copier = async () => {
        mien.select();
        let ok = false;
        try { await navigator.clipboard.writeText(mien.value); ok = true; } catch (_) { try { ok = document.execCommand('copy'); } catch (_) { /* il reste la sélection */ } }
        mot.textContent = ok ? T('copie') : T('copieMain');
      };
      const ajouter = () => {
        let ids = null;
        try {
          const s = autre.value.replace(/\s+/g, '');
          if (s.startsWith(PREFIXE)) ids = atob(s.slice(PREFIXE.length)).split(' ').filter((x) => BON.test(x));
        } catch (_) { /* pas un code */ }
        if (!ids || !ids.length) { mot.textContent = T('mauvais'); return; }
        const avant = etat.c.size;
        ids.forEach((x) => (x.startsWith('ile.') ? etat.i : etat.c).add(x));
        garder();
        mien.value = PREFIXE + btoa([...etat.c, ...etat.i].join(' '));
        mot.textContent = T('ajoute', etat.c.size - avant);
        autre.value = '';
      };
      corps.append(h('div', { class: 'haut' }, bouton(T('retour'), 'retour', retour), titre(T('appareil'))),
        h('div', { class: 'champ' }, h('label', { for: 'soluce-code' }, T('monCode')), mien, bouton(T('copier'), 'copier', copier, { class: 'fort' })),
        h('div', { class: 'champ' }, h('label', { for: 'soluce-colle' }, T('autreCode')), autre, bouton(T('ajouter'), 'ajouter', ajouter)),
        mot);
    },

    trucs() {
      corps.append(titre(T('trucs')));
      feuilleter(D.trucs.map((x) => () => h('div', { role: 'listitem', class: 'rang' }, bouton(typo(X.trucs[x.id][0]), 't' + x.id, () => aller({ nom: 'truc', id: x.id })))), vue.rang || 0);
    },
    truc() {
      const k = D.trucs.findIndex((x) => x.id === vue.id), [nom, texte] = X.trucs[vue.id].map(typo), zone = h('div', { class: 'dit' }), n = D.trucs.length;
      corps.append(h('div', { class: 'haut' }, bouton(T('retour'), 'retour', retour), h('small', {}, (k + 1) + ' / ' + n),
        bouton(T('trucApres'), 'suivante', () => rester({ id: D.trucs[(k + 1) % n].id }, 'suivante'))),
      titre(nom), zone);
      dire(zone, texte);
    }
  };
  /* après « Suivante », le retour mène à la liste de la bonne île */
  function parcoursSous(e) {
    const p = chemin[chemin.length - 1];
    if (p && p.vue.nom === 'parcours') chemin[chemin.length - 1] = { vue: { nom: 'parcours', ile: e.ile, sur: e.id }, cle: 'a' + e.id };
  }

  /* ── Ouvrir, fermer. Les phrases arrivent en même temps que la page ; à défaut de la langue, l'anglais ── */
  const charger = (langue) => new Promise((ok, non) => {
    const s = document.createElement('script');
    s.src = ICI + 'soluce/' + langue + '.js';
    s.onload = ok;
    s.onerror = non;
    document.head.append(s);
  });
  let phrases = null;
  function preparer() {
    if (!phrases) {
      phrases = charger(LANGUE).catch(() => charger('en')).then(ranger);
      phrases.catch(() => { phrases = null; });
    }
    return phrases;
  }
  const ouvrir = () => preparer().then(montrerBoite, () => {});
  /* Venu par le lien #soluce, on passe l'écran « PRESS START », sans musique */
  function montrerBoite() {
    const silence = document.getElementById('silent');
    if (silence && document.body.classList.contains('gated')) silence.click();
    for (const b of onglets) b.textContent = T(b.dataset.vue);
    boite.querySelector('h2').textContent = T('soluce');
    boite.querySelector('.fermer').setAttribute('aria-label', T('fermer'));
    if (!boite.open) { etat = lire(); boite.showModal(); }
    onglet('parcours');
  }
  onglets.forEach((b) => b.addEventListener('click', () => onglet(b.dataset.vue)));
  boite.querySelector('.fermer').addEventListener('click', () => boite.close());
  boite.addEventListener('click', (e) => { if (e.target === boite) boite.close(); });
  boite.addEventListener('close', () => { if (location.hash === '#soluce') history.replaceState(null, '', location.pathname + location.search); });
  document.querySelectorAll('[data-soluce]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); ouvrir(); }));
  const parLien = () => { if (location.hash === '#soluce' && !boite.open) ouvrir(); };
  addEventListener('hashchange', parLien);

  /* une autre page ouverte a coché quelque chose ; la fenêtre change de taille ; les polices arrivent */
  addEventListener('storage', (e) => { if (e.key !== CLE && e.key !== null) return; etat = lire(); if (boite.open && vue.nom !== 'code') montrer(cleActive()); });
  let attente = 0, taille = '';
  const refaire = () => {
    cancelAnimationFrame(attente);
    attente = requestAnimationFrame(() => {
      const ici = corps.clientWidth + 'x' + corps.clientHeight;
      if (!boite.open || !vue || ici === taille || vue.nom === 'code') return;
      taille = ici;
      montrer(cleActive());
    });
  };
  new ResizeObserver(refaire).observe(corps);
  if (document.fonts) document.fonts.ready.then(() => { taille = ''; refaire(); });
  preparer().catch(() => {});
  parLien();
})();
