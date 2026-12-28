/* L'habillage : la mise en page (portrait, paysage), les doigts, la manette, les sauvegardes, la pause. */
'use strict';
const $ = s => document.querySelector(s);
const TOUCHES = ['up', 'down', 'left', 'right', 'A', 'B', 'start', 'select'];
let jeu, version = '0000';

/* ---- Ranger et relire (par l'appli Android ; dans un navigateur, pour les essais, le stockage de la page) ---- */
const enTexte = o => { let s = ''; for (let i = 0; i < o.length; i += 32768) s += String.fromCharCode.apply(null, o.subarray(i, i + 32768)); return btoa(s); };
const enOctets = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));
const boite = window.Gulls || {
  ecrire: (nom, t) => { try { localStorage.setItem('gulls-' + nom, t); return true; } catch (e) { return false; } },
  lire: nom => localStorage.getItem('gulls-' + nom),
  tic: () => {}, bas: () => {}
};
function relire(nom) { const t = boite.lire(nom); try { return t ? enOctets(t) : null; } catch (e) { return null; } }
const reglages = Object.assign({ son: true, vibre: true }, JSON.parse(localStorage.getItem('reglages') || '{}'));

/* ---- La mise en page : tout se mesure en « gros pixels » (u), pour que tout le décor ait le même grain ---- */
function ranger() {
  const r = window.devicePixelRatio || 1, page = document.documentElement.getBoundingClientRect();   // (innerWidth est arrondi)
  const W = Math.round(page.width * r), H = Math.round(page.height * r);
  const bord = c => { const d = document.createElement('div'); d.style.cssText = `position:fixed;visibility:hidden;height:env(safe-area-inset-${c})`; document.body.append(d); const h = d.offsetHeight * r; d.remove(); return h; };
  const haut = bord('top'), bas = bord('bottom'), gauche = bord('left'), droite = bord('right');
  const entier = k => { const e = Math.floor(k); return e / k >= 0.9 ? e : k; };
  const place = (el, x, y, l, h) => { const s = $(el).style; s.left = x / r + 'px'; s.top = y / r + 'px'; s.width = l / r + 'px'; if (h) s.height = h / r + 'px'; };
  const doigts = !document.body.classList.contains('sansdoigts');
  let u, k, X, Y, horizon;
  if (H >= W) {
    k = entier(Math.min(W / 160, (H - haut - bas) * (doigts ? 0.56 : 0.8) / 144));
    X = Math.round((W - 160 * k) / 2);
    if (X <= 2) X = 0;                                              // (la largeur annoncée déborde parfois d'un ou deux points)
    const R0 = H - haut - bas - 144 * k;
    u = Math.max(2, Math.floor(Math.min(W / 156, R0 / 118)));
    const logo = R0 >= 170 * u;
    Y = haut + 4 * u;
    const y = Y + 144 * k + 4 * u, R = H - bas - y;               // la place qui reste sous le jeu
    const tete = logo ? 66 * u : 36 * u, pied = 17 * u + 8 * u;
    const c = y + tete + (R - tete - pied) / 2;                       // le milieu de la croix et des boutons
    $('#logo').hidden = !logo;
    if (logo) place('#logo', 6 * u, y + 5 * u, 101 * u, 56 * u);
    place('#menu', W - 45 * u, y + (logo ? 16 : 3) * u, 37 * u);
    const mx = Math.min(8 * u, (W - 146 * u) / 2);
    place('#croix', mx, c - 31 * u, 62 * u, 62 * u);
    place('#a', W - mx - 40 * u, c - 34 * u, 40 * u, 40 * u);
    place('#b', W - mx - 77 * u, c - 6 * u, 40 * u, 40 * u);
    place('#select', W / 2 - 55 * u, H - bas - 23 * u, 49 * u, 17 * u);
    place('#start', W / 2 + 6 * u, H - bas - 23 * u, 43 * u, 17 * u);
    horizon = y + tete - 4 * u;
  } else {
    const cote = doigts ? Math.max(84 * 2, 0.17 * W) : 0;
    k = entier(Math.min((H - haut - bas) / 144, (W - 2 * cote - gauche - droite) / 160));
    const libre = (W - 160 * k) / 2;
    X = Math.round(libre); Y = Math.round(haut + (H - haut - bas - 144 * k) / 2);
    const m = Math.max(gauche, droite), S = libre - m;             // la place de chaque côté
    u = Math.max(2, Math.floor(Math.min(S / 90, (H - haut - bas) / 124)));
    const c = haut + (H - haut - bas) * 0.52;
    $('#logo').hidden = true;
    place('#croix', m + (S - 67 * u) / 2, c - 31 * u, 62 * u, 62 * u);
    const x = W - m - (S - 5 * u) / 2;                              // (5 u : le cadre du jeu)
    place('#a', x - 1.5 * u, c - 34 * u, 40 * u, 40 * u);
    place('#b', x - 38.5 * u, c - 6 * u, 40 * u, 40 * u);
    place('#select', m + (S - 54 * u) / 2, H - bas - 24 * u, 49 * u, 17 * u);
    place('#start', x - 21.5 * u, H - bas - 24 * u, 43 * u, 17 * u);
    place('#menu', W - m - 41 * u, haut + 3 * u, 37 * u);
    horizon = H * 0.4;
  }
  place('#ecran', X, Y, 160 * k, 144 * k);
  document.documentElement.style.setProperty('--u', u / r + 'px');
  peindre(W, H, u, X, Y, k, horizon);
  zones = null;
}

/** Le décor : l'aube de l'écran titre, la mer, et un cadre en bois flotté autour du jeu. */
function peindre(W, H, u, X, Y, k, horizon) {
  const w = Math.ceil(W / u), h = Math.ceil(H / u), toile = $('#fond'), g = toile.getContext('2d');
  toile.width = w; toile.height = h;
  toile.style.width = w * u / devicePixelRatio + 'px'; toile.style.height = h * u / devicePixelRatio + 'px';
  const hz = Math.round(horizon / u), point = (x, y, c) => { g.fillStyle = c; g.fillRect(x, y, 1, 1); };
  const bandes = [[0, '#142437'], [0.34, '#2c4a68'], [0.6, '#436c89'], [0.82, '#a88a96'], [0.9, '#df9c94']].map(([a, c]) => [Math.round(a * hz), c]);
  const mer = [[hz, '#4288a6'], [hz + Math.round((h - hz) * 0.32), '#2f6a8c'], [hz + Math.round((h - hz) * 0.68), '#234e6e']];
  const toutes = bandes.concat(mer);
  toutes.forEach(([y, c], i) => {
    g.fillStyle = c; g.fillRect(0, y, w, h - y);
    if (i && y !== hz) for (let j = 0; j < 4; j++) for (let x = (y + j) % 2; x < w; x += j < 2 ? 2 : 4) point(x, y - 1 - j, c);     // le tramage
  });
  // le hasard, toujours le même
  let n = 7; const hasard = m => (n = (n * 1103515245 + 12345) % 2147483648, Math.floor(n / 65536) % m);
  for (let i = 0; i < w * hz / 260; i++) point(hasard(w), hasard(Math.max(1, Math.round(hz * 0.5))), i % 3 ? '#7d9cb4' : '#fff4dc');
  // le soleil : à moitié levé, au milieu en portrait, à gauche en paysage
  const sx = H >= W ? w >> 1 : Math.round(X / u / 2), rs = 17;
  for (let y = -rs; y < 0; y++) for (let x = -rs; x <= rs; x++) { const d = Math.hypot(x, y); if (d <= rs) point(sx + x, hz + y, d > rs - 2 ? '#f7a55a' : d > rs - 5 && (x + y) % 2 ? '#fbc98a' : '#ffecb4'); }
  for (let y = 1; y < 26; y += 2) { const l = Math.round(15 - y * 0.5 + (y * 5) % 4); g.fillStyle = y % 4 === 1 ? '#ffecb4' : '#df9c94'; g.fillRect(sx - (l >> 1), hz + y, l, 1); }
  // les nuages
  for (const [cx, cy, t] of [[w * 0.16, hz * 0.72, 9], [w * 0.86, hz * 0.63, 11], [w * 0.62, hz * 0.8, 6]])
    for (const [a, b, l, c] of [[0, 0, 2.6, '#c9a3ae'], [0.1, -1, 2.4, '#f3dcd8'], [-0.2, -2, 1.5, '#fff4ec'], [0.3, -3, 0.8, '#fff4ec']]) { g.fillStyle = c; g.fillRect(Math.round(cx + a * t - l * t / 2), Math.round(cy + b), Math.round(l * t), 1); }
  // les vagues
  for (let i = 0; i < w * (h - hz) / 170; i++) { const y = hz + 2 + hasard(Math.max(1, h - hz - 2)); g.fillStyle = i % 3 ? '#5fa0bc' : '#dfecf0'; g.fillRect(hasard(w), y, 2 + hasard(5), 1); }
  // le cadre du jeu
  const x0 = Math.floor(X / u), y0 = Math.floor(Y / u), x1 = Math.ceil((X + 160 * k) / u), y1 = Math.ceil((Y + 144 * k) / u);
  [[4, '#181020'], [3, '#ecbe7c'], [2, '#a5662e'], [1, '#4a2818']].forEach(([e, c]) => { g.fillStyle = c; g.fillRect(x0 - e, y0 - e, x1 - x0 + 2 * e, y1 - y0 + 2 * e); });
  for (let x = x0 - 2; x < x1 + 2; x++) for (const y of [y0 - 2, y1 + 1]) if ((x * 7 + (x >> 3) * 5) % 11 < 3) point(x, y, '#7a4626');
  for (let y = y0 - 2; y < y1 + 2; y++) for (const x of [x0 - 2, x1 + 1]) if ((y * 7 + (y >> 3) * 5) % 11 < 3) point(x, y, '#7a4626');
}

/* ---- Les doigts : on peut glisser d'un bouton à l'autre, et tenir A et B ensemble du même pouce ---- */
let zones = null;
const doigts = new Map(), clavier = new Set(), tenues = new Set(), depuis = {};
let manette = new Set();

function mesurer() {
  zones = {};
  for (const id of ['croix', 'a', 'b', 'start', 'select']) { const c = $('#' + id).getBoundingClientRect(); zones[id] = { x: c.x + c.width / 2, y: c.y + c.height / 2, l: c.width / 2, h: c.height / 2 }; }
}

function sousLeDoigt(d) {
  if (!zones) mesurer();
  const z = zones, dx = d.x - z.croix.x, dy = d.y - z.croix.y, loin = Math.hypot(dx, dy);
  if (d.debut === undefined) d.debut = loin < z.croix.l * 1.35 ? 'croix' : 'boutons';
  if (d.debut === 'croix') {
    // le pouce parti de la croix y reste, même s'il déborde ; huit directions
    if (loin < z.croix.l * 0.2) return [];
    const t = [], a = Math.abs(dx) / loin, b = Math.abs(dy) / loin;
    if (a > 0.42) t.push(dx < 0 ? 'left' : 'right');
    if (b > 0.42) t.push(dy < 0 ? 'up' : 'down');
    return t;
  }
  const da = Math.hypot(d.x - z.a.x, d.y - z.a.y) / z.a.l, db = Math.hypot(d.x - z.b.x, d.y - z.b.y) / z.b.l;
  if (Math.min(da, db) < 1.45) return Math.abs(da - db) < 0.3 ? ['A', 'B'] : [da < db ? 'A' : 'B'];
  for (const id of ['start', 'select']) if (Math.abs(d.x - z[id].x) < z[id].l + 8 && Math.abs(d.y - z[id].y) < z[id].h + 12) return [id];
  return [];
}

function appliquer() {
  const veut = new Set([...clavier, ...manette]);
  for (const d of doigts.values()) for (const t of sousLeDoigt(d)) veut.add(t);
  if (veut.has('left') && veut.has('right')) { veut.delete('left'); veut.delete('right'); }
  if (veut.has('up') && veut.has('down')) { veut.delete('up'); veut.delete('down'); }
  let nouvelle = false;
  for (const t of TOUCHES) {
    const oui = veut.has(t);
    if (oui === tenues.has(t)) continue;
    if (oui) { tenues.add(t); depuis[t] = performance.now(); nouvelle = true; }
    else {
      // un appui dure au moins trois images : le jeu ne lit les touches qu'une fois par image
      const reste = 55 - (performance.now() - depuis[t]);
      if (reste > 0) { setTimeout(appliquer, reste + 1); continue; }
      tenues.delete(t);
    }
    if (jeu) jeu.touche(t, oui);
    const el = ['up', 'down', 'left', 'right'].includes(t) ? $(`.fl[data-t=${t}]`) : $('#' + t.toLowerCase());
    el.classList.toggle('on', oui);
  }
  if (nouvelle && reglages.vibre && doigts.size) boite.tic();
}
function toutLacher() { doigts.clear(); clavier.clear(); manette = new Set(); appliquer(); }

for (const nom of ['touchstart', 'touchmove', 'touchend', 'touchcancel'])
  document.addEventListener(nom, e => {
    if (!$('#pause').hidden || !$('#premier').hidden || e.target.closest('#menu, #mot')) return;
    e.preventDefault();
    if (nom === 'touchstart' && document.body.classList.contains('sansdoigts')) { document.body.classList.remove('sansdoigts'); ranger(); }
    if (jeu && jeu.marche && jeu.son.ctx.state !== 'running') jeu.son.reprendre();
    for (const t of e.changedTouches) {
      if (nom === 'touchstart') doigts.set(t.identifier, { x: t.clientX, y: t.clientY });
      else if (nom === 'touchmove') { const d = doigts.get(t.identifier); if (d) { d.x = t.clientX; d.y = t.clientY; } }
      else doigts.delete(t.identifier);
    }
    appliquer();
  }, { passive: false });

/* ---- Clavier et manette Bluetooth ---- */
const CLAVIER = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right', x: 'A', w: 'B', z: 'B', Enter: 'start', Shift: 'select' };
for (const nom of ['keydown', 'keyup']) document.addEventListener(nom, e => {
  const t = CLAVIER[e.key.length === 1 ? e.key.toLowerCase() : e.key];
  if (!t || !$('#pause').hidden) return;
  e.preventDefault();
  if (nom === 'keydown') clavier.add(t); else clavier.delete(t);
  appliquer();
});
let menuTenu = false;
function lireManette() {
  const veut = new Set(); let menu = false;
  for (const p of navigator.getGamepads ? navigator.getGamepads() : []) {
    if (!p) continue;
    const b = i => p.buttons[i] && p.buttons[i].pressed, [x = 0, y = 0] = p.axes;
    // la disposition des touches de la console : A à droite, B en bas (ou à gauche)
    for (const [i, t] of [[1, 'A'], [0, 'B'], [2, 'B'], [3, 'A'], [8, 'select'], [9, 'start'], [12, 'up'], [13, 'down'], [14, 'left'], [15, 'right']]) if (b(i)) veut.add(t);
    if (x < -0.5) veut.add('left'); if (x > 0.5) veut.add('right'); if (y < -0.5) veut.add('up'); if (y > 0.5) veut.add('down');
    menu = menu || b(4) || b(5) || b(16);
  }
  if (menu && !menuTenu) { if ($('#pause').hidden) ouvrir(); else fermer(); }
  menuTenu = menu;
  if (!$('#pause').hidden) return;
  if (veut.size && !document.body.classList.contains('sansdoigts')) { document.body.classList.add('sansdoigts'); ranger(); }
  if ([...veut].join() !== [...manette].join()) { manette = veut; appliquer(); }
}

/* ---- Les sauvegardes ---- */
const somme = rom => rom[0x14e].toString(16).padStart(2, '0') + rom[0x14f].toString(16).padStart(2, '0');
const nomEtat = n => `${n}-${version}`;                 // un instant ne vaut que pour la version du jeu qui l'a fait
function garderPile() { jeu.pileChange = false; boite.ecrire('pile', enTexte(jeu.pile())); }
/** L'instant présent, pour reprendre là où on s'est arrêté. */
function garderAuto() { if (jeu) { garderPile(); boite.ecrire(nomEtat('auto'), enTexte(jeu.etat())); } }

function sauver(n) {
  const v = document.createElement('canvas'); v.width = 160; v.height = 144;
  v.getContext('2d').drawImage($('#ecran'), 0, 0);
  const ok = boite.ecrire(nomEtat('place' + n), enTexte(jeu.etat()));
  if (ok) boite.ecrire(nomEtat('fiche' + n), btoa(JSON.stringify({ date: Date.now(), vue: v.toDataURL('image/png') })));
  dire(ok ? dit('C’est sauvé !', 'Saved!') : dit('Pas assez de place sur le téléphone', 'Not enough room on the phone'));
  lesPlaces();
}
function charger(n) {
  const etat = relire(nomEtat('place' + n)), avant = jeu.etat();
  if (!etat || !jeu.remettre(etat)) { dire(dit('Cette sauvegarde ne se charge pas', 'This save cannot be loaded')); return; }
  jeu.image(); jeu.montrer(); garderAuto(); fermer();
  dire(dit('Chargé.', 'Loaded.'), dit('Annuler', 'Undo'), () => { jeu.remettre(avant); garderAuto(); dire(dit('Comme avant.', 'As it was.')); });
}
function fiche(n) { try { return JSON.parse(atob(boite.lire(nomEtat('fiche' + n)) || '')); } catch (e) { return null; } }

/** Un bouton qui demande confirmation : le deuxième appui fait vraiment la chose. */
function deuxFois(bouton, question, faire) {
  const texte = bouton.textContent; let sur = 0;
  bouton.onclick = () => {
    if (sur) { clearTimeout(sur); sur = 0; bouton.textContent = texte; bouton.classList.remove('sur'); faire(); return; }
    bouton.textContent = question; bouton.classList.add('sur');
    sur = setTimeout(() => { sur = 0; bouton.textContent = texte; bouton.classList.remove('sur'); }, 3000);
  };
}

function lesPlaces() {
  const liste = $('#places'); liste.textContent = '';
  for (let n = 1; n <= 4; n++) {
    const f = fiche(n), el = document.createElement('div');
    el.className = 'place';
    el.innerHTML = '<canvas width="160" height="144"></canvas><span></span><div class="deux"><button>' + dit('Sauver', 'Save') + '</button><button>' + dit('Charger', 'Load') + '</button></div>';
    const [sauve, charge] = el.querySelectorAll('button');
    if (f) {
      const im = new Image(); im.onload = () => el.querySelector('canvas').getContext('2d').drawImage(im, 0, 0); im.src = f.vue;
      el.querySelector('span').textContent = new Date(f.date).toLocaleString(dit('fr-FR', navigator.language || 'en'), { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
      deuxFois(sauve, dit('Sûr ?', 'Sure?'), () => sauver(n));
      charge.onclick = () => charger(n);
    } else {
      el.querySelector('span').textContent = dit('Place ' + n + ' : vide', 'Slot ' + n + ': empty');
      sauve.onclick = () => sauver(n);
      charge.disabled = true;
    }
    liste.append(el);
  }
}

/* ---- La pause ---- */
function ouvrir() { if (!jeu || !$('#pause').hidden) return; toutLacher(); jeu.arreter(); garderAuto(); lesPlaces(); montrerMaj(); $('#pause').hidden = false; $('#pause').scrollTop = 0; }
function fermer() { $('#pause').hidden = true; if (document.visibilityState === 'visible') jeu.jouer(); }
let minuterie;
function dire(texte, bouton, faire) {
  const m = $('#mot'); m.textContent = texte; clearTimeout(minuterie);
  if (bouton) { const b = document.createElement('button'); b.textContent = bouton; b.onclick = faire; m.append(b); }
  m.classList.add('vu'); minuterie = setTimeout(() => m.classList.remove('vu'), bouton ? 6000 : 1800);
}
function montrerReglages() {
  $('#son').textContent = dit('Son : ', 'Sound: ') + (reglages.son ? dit('oui', 'on') : dit('non', 'off')); $('#vibre').textContent = dit('Vibreur : ', 'Vibrate: ') + (reglages.vibre ? dit('oui', 'on') : dit('non', 'off'));
  if (jeu) jeu.son.muet(!reglages.son);
  localStorage.setItem('reglages', JSON.stringify(reglages));
}
$('#menu').onclick = ouvrir;
$('#reprendre').onclick = fermer;
$('#son').onclick = () => { reglages.son = !reglages.son; montrerReglages(); };
$('#vibre').onclick = () => { reglages.vibre = !reglages.vibre; montrerReglages(); };
deuxFois($('#zero'), dit('Sûr ? Appuie encore', 'Sure? Tap again'), () => { const pile = jeu.pile(); jeu.naitre(); jeu.remettrePile(pile); fermer(); });

/** Le bouton Retour du téléphone : ouvrir la pause, puis mettre l'appli de côté. */
window.retour = () => { if (jeu && $('#pause').hidden) ouvrir(); else boite.bas(); };
/** L'appli passe derrière une autre : tout garder, et se taire. */
window.partir = () => { if (!jeu) return; toutLacher(); garderAuto(); jeu.arreter(); };
window.revenir = () => { if (jeu && $('#pause').hidden) jeu.jouer(); };
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') window.partir(); else window.revenir(); });

/* ---- En route ---- */
addEventListener('resize', ranger);
ranger();
(async () => {
  const rom = await mettreAJour(await trouverLeJeu());
  version = somme(rom);
  jeu = await Noyau.ouvrir(rom, $('#ecran'));
  const pile = relire('pile'), auto = relire(nomEtat('auto'));
  if (pile) jeu.remettrePile(pile);
  if (auto) jeu.remettre(auto);
  montrerReglages();
  if (document.visibilityState === 'visible') jeu.jouer();
  setInterval(lireManette, 16);
  setInterval(() => { if (jeu.marche && jeu.pileChange) garderPile(); }, 1500);
  setInterval(() => { if (jeu.marche) garderAuto(); }, 30000);
  chercherMaj();
})().catch(e => { $('#mot').textContent = dit('Le jeu ne démarre pas : ', 'The game does not start: ') + e.message; $('#mot').classList.add('vu'); });
