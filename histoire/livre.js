window.LIVRE = function (D) {
'use strict';
/* D : les mots de l'interface, les cartes, les musiques… Le texte du livre attend dans #source. */
var doc = document, racine = doc.documentElement, corps = doc.body;
function $(id) { return doc.getElementById(id); }
function tous(sel, dans) { return Array.prototype.slice.call((dans || doc).querySelectorAll(sel)); }
function cree(nom, classe, texte) {
  var e = doc.createElement(nom);
  if (classe) e.className = classe;
  if (texte != null) e.textContent = texte;
  return e;
}
function borne(x, a, b) { return Math.max(a, Math.min(b, x)); }

/* Les mots de l'interface : dis('page', { p: 3 }) ; disN choisit le singulier ou le pluriel. */
function dis(cle, v) {
  var s = D.mots[cle], k;
  if (v) for (k in v) s = s.split('{' + k + '}').join(v[k]);
  return s;
}
function disN(cle, n, v) { v = v || {}; v.n = v.n == null ? n : v.n; return dis(cle + (n === 1 ? '.1' : '.n'), v); }
/* Une image du site n'est demandée que quand son chapitre s'ouvre ; en attendant, un point transparent tient sa place. */
var VIDE = 'data:image/gif;base64,R0lGODlhAQABAAAAACw=';
var TAILLES = [18, 20, 22, 25, 28, 32, 37], TAILLE_DEPART = 2;
var son = { id: null, etat: '' };       /* le morceau en cours ; etat : charge, joue ou pause */
var livre = $("livre"), zone = $('zone'), fenetre = $('fenetre');

var CLE = 'la-ballade-de-la-mouette';
function magasin() {
  try { var s = window.localStorage; s.setItem(CLE + '-essai', '1'); s.removeItem(CLE + '-essai'); return s; } catch (e) { return null; }
}
var boite = magasin(), MEMOIRE = !!boite;     /* faux si le navigateur refuse de garder quoi que ce soit */

/* ================= Les chapitres : sortis de la page, remis un par un ================= */
var chapitres = tous('#source > .chapitre').map(function (el, i) {
  var blocs = [], total = 0;
  Array.prototype.forEach.call(el.children, function (b) { blocs.push(b); });
  el.parentNode.removeChild(el);
  el.setAttribute('data-n', i);
  var c = {
    i: i, id: el.id, el: el, blocs: blocs,
    titre: el.getAttribute('data-titre') || '', partie: el.getAttribute('data-partie') || '',
    signe: '', pages: 1
  };
  c.debuts = blocs.map(function (b) { var d = total; total += longueur(b); return d; });
  c.total = Math.max(1, total);
  return c;
});
/* Une image qui sert plusieurs fois n'est rangée qu'une fois dans le fichier. */
chapitres.forEach(function (c) {
  tous('img[data-comme]', c.el).forEach(function (im) {
    var autre = null;
    chapitres.some(function (d) { autre = d.el.querySelector('img[data-cle="' + im.getAttribute('data-comme') + '"]'); return autre; });
    if (autre) im.src = autre.src;
  });
});
chapitres.forEach(function (c) { tous('img[data-src]', c.el).forEach(function (im) { im.src = VIDE; }); });
function imagesDe(c) {
  tous('img[data-src]', c.el).forEach(function (im) {
    var s = im.getAttribute('data-src');
    im.removeAttribute('data-src');
    im.onerror = function () { im.onerror = null; im.src = VIDE; im.setAttribute('data-src', s); };      /* pas de réseau : on redemandera */
    im.src = s;
  });
}
var parties = [];
chapitres.forEach(function (c) {
  var p = parties[parties.length - 1];
  if (!p || p.nom !== c.partie) { p = { nom: c.partie, chapitres: [] }; parties.push(p); }
  p.chapitres.push(c);
  c.p = p;
  var h = c.el.querySelector('h2');
  c.nomCourt = c.titre || (h ? h.textContent : dis('chapitreN', { n: c.i + 1 }));
  c.cache = (D.caches || []).indexOf(c.id) >= 0;
  if (p.chapitres.length === 1) p.cache = (D.partiesCachees || []).indexOf(c.id) >= 0;
});

function estTexte(b) { return !/^(FIGURE|HR|IMG)$/.test(b.nodeName) && !b.classList.contains('musique'); }
function longueur(b) {
  if (b._long != null) return b._long;
  if (!estTexte(b)) return (b._long = 0);
  var w = doc.createTreeWalker(b, NodeFilter.SHOW_TEXT, null), n, t = 0;
  b._noeuds = [];
  while ((n = w.nextNode())) { b._noeuds.push({ n: n, d: t }); t += n.data.length; }
  return (b._long = t);
}
function texteDe(b) { return estTexte(b) ? b.textContent : ''; }

/* L'habillage qui n'est pas du texte du livre : partie en tête, repos à la fin, boutons de musique. */
var nomsMus = {};
(D.musiques || []).forEach(function (m) { nomsMus[m.id] = m; });
chapitres.forEach(function (c) {
  var h2 = c.el.querySelector('h2'), k;
  c.num = +c.el.getAttribute('data-num') || 0;
  var o = cree('div', 'ouv'), rap = c.el.querySelector('.rappel');
  if (h2) {
    if (rap && rap.compareDocumentPosition(h2) & 4) {
      /* Une partie nouvelle s'ouvre sur sa propre page, avec le rappel de ce qui s'est passé. */
      var pp = cree('div', 'ouv-partie');
      pp.appendChild(cree('b', '', c.partie));
      if (c.el.getAttribute('data-sous')) pp.appendChild(cree('span', 'sous', c.el.getAttribute('data-sous')));
      var orn1 = cree('div', 'orn'); orn1.setAttribute('aria-hidden', 'true');
      pp.appendChild(orn1);
      if (D.tableau && D.tableau.ch === c.id) habillerTableau(c, pp);
      c.el.insertBefore(pp, rap);
      c.ouvPartie = pp;
      o.className = 'ouv neuf';
    } else if (c.partie && c.partie !== c.nomCourt) o.appendChild(cree('b', '', c.partie));
    if (c.num) o.appendChild(cree('span', '', dis('chapitreN', { n: c.num })));
    if (!o.firstChild) o.appendChild(cree('span', '', '\u00a0'));
    h2.parentNode.insertBefore(o, h2);
    c.orn = cree('div', 'orn'); c.orn.setAttribute('aria-hidden', 'true');
    h2.parentNode.insertBefore(c.orn, h2.nextSibling);
  } else c.el.insertBefore(o, c.el.firstChild);
  c.ouv = o;
  for (k = 0; k < c.blocs.length; k++) if (c.blocs[k].nodeName === 'P' && !c.blocs[k].className) break;
  if (k < c.blocs.length && /^[A-Za-zÀ-ÖØ-öø-ÿŒœ]/.test(c.blocs[k].textContent) && c.blocs[k].textContent.length > 60) {
    for (var j = 0, seul = true; j < k; j++) if (c.blocs[j].nodeName === 'P' && !c.blocs[j].classList.contains('rappel')) seul = false;
    if (seul && c.orn) c.premier = c.blocs[k];
  }
  tous('.musique', c.el).forEach(function (p) {
    var m = nomsMus[p.getAttribute('data-musique')];
    if (!m) { p.parentNode.removeChild(p); c.blocs.splice(c.blocs.indexOf(p), 1); c.debuts = null; return; }
    var t = p.textContent.trim() || m.titre, plus = p.getAttribute('data-plus');
    p.textContent = '';
    remplirEcoute(p, m, false, t);
    if (plus) { p.querySelector('.l-titre').appendChild(cree('span', 'plus', ' ' + plus)); }
  });
  if (!c.debuts) { var t = 0; c.debuts = c.blocs.map(function (b) { var d = t; t += longueur(b); return d; }); }
  c.mots = tous('[data-c]', c.el);
  c.repos = fabriqueRepos(c);
  c.el.appendChild(c.repos);
});

/* Une grande image (une carte…) a son bouton pour la voir de près. */
chapitres.forEach(function (c) {
  tous('figure[data-loupe]', c.el).forEach(function (f) {
    var im = f.querySelector('img');
    if (!im || +im.getAttribute('width') < 500) return;
    var b = cree('button', 'voir', dis('voirGrand'));
    b.type = 'button';
    b.addEventListener('click', function () { agrandir(im); });
    var cap = f.querySelector('figcaption');
    if (!cap) { cap = cree('figcaption'); f.appendChild(cap); }
    var l = cree('span', 'ligne-voir'); l.appendChild(b); cap.appendChild(l);
  });
});
/* L'image qui accompagne le nom d'une partie. */
function habillerTableau(c, pp) {
  var J = D.tableau, f = cree('figure', 'tableau'), b = cree('button', 'im-b'), im = cree('img');
  if (J.net) im.className = 'net';
  if (J.data) im.src = J.src; else { im.src = VIDE; im.setAttribute('data-src', J.src); }
  im.alt = J.mot; im.setAttribute('width', J.l); im.setAttribute('height', J.h);
  b.type = 'button'; b.setAttribute('aria-label', dis('voirGrandDe', { t: J.mot }));
  b.appendChild(im);
  b.addEventListener('click', function () { agrandir(im, !J.net); });
  f.appendChild(b); f.appendChild(cree('figcaption', '', J.mot));
  pp.appendChild(f);
  c.tableau = f;
}
function poserTableau(c, rap) {
  /* Le nom de la partie, l'image, sa légende et le rappel sur une seule page : les mots se serrent un peu, l'image prend le reste. */
  var pp = c.ouvPartie, f = c.tableau, im = f.querySelector('img'), cap = pp.querySelector('figcaption'), J = D.tableau, r = J.h / J.l, cote = M.h < 340 && M.col >= 400, t = 1.06, libre, voulu, seul = false;
  f.classList.toggle('cote2', cote);
  pp.insertBefore(f, cote ? pp.firstChild : null);
  (cote ? pp : f).appendChild(cap);                     /* téléphone couché : tous les mots à droite de l'image */
  function taille(l) { im.style.width = l.toFixed(1) + 'px'; im.style.height = (l * r).toFixed(1) + 'px'; f.style.width = cote ? Math.ceil(l) + 'px' : ''; }
  function bas(e) { var q = e.getClientRects(); return q[q.length - 1].bottom - c.el.getBoundingClientRect().top; }
  function mots(x) { pp.style.fontSize = x.toFixed(2) + 'em'; rap.style.fontSize = Math.max(0.62, x).toFixed(2) + 'em'; rap.style.lineHeight = x < 1 ? '1.35' : ''; }
  pp.style.paddingTop = '0px';
  if (cote) {
    taille(Math.min(M.col * 0.4, (M.h - 4) / r));
    do { t -= 0.06; mots(t); } while (t > 0.4 && (pageDuRect(c, rectFin(rap)) > 0 || bas(rap) > M.h));
    return;
  }
  voulu = Math.min(M.h * 0.44, M.col * 0.9 * r, 21 * M.em * r);
  do {
    t -= 0.06;
    if (t < 0.5) { if (seul) break; seul = true; rap.classList.add('saut'); t = 1; }
    mots(t); taille(2);
    libre = M.h - bas(seul ? cap : rap) - 4 + 2 * r;
    if (pageDuRect(c, rectFin(seul ? cap : rap)) > 0) libre = 0;
  } while (libre < voulu);
  var l = Math.min(M.col * 0.94, 24 * M.em, Math.max(libre, 40) / r);
  do { taille(l); l -= 4; } while (l > 30 && (pageDuRect(c, rectFin(seul ? cap : rap)) > 0 || f.getClientRects().length > 1));
  pp.style.paddingTop = Math.max(0, Math.floor((M.h - bas(seul ? cap : rap) - 1) * 0.36)) + 'px';
}
var vue = null;
function agrandir(im, entiere) {
  montrer('grand');
  var z = $('grand-zone'), g = $('grand-image'), n = +im.getAttribute('width'), h = +im.getAttribute('height');
  g.src = im.src; g.alt = im.alt;
  g.classList.toggle('lisse', !!entiere);
  vue = { n: n, h: h, x: 0, y: 0, tout: entiere };
  poserVue(true);
}
function poserVue(debut) {
  /* L'image remplit l'écran ; le doigt la promène, sans jamais en sortir. */
  if (!vue) return;
  var z = $('grand-zone'), g = $('grand-image'), L = z.clientWidth, H = z.clientHeight;
  if (debut) {
    var tout = Math.min(L / vue.n, H / vue.h);
    vue.k = vue.tout ? tout : Math.max(tout, Math.min(Math.max(L / vue.n, H / vue.h, Math.min(1, 1.9 * tout)), 2.6 * tout, 2));
    vue.x = (L - vue.n * vue.k) / 2; vue.y = (H - vue.h * vue.k) / 2;
  }
  var l = vue.n * vue.k, m = vue.h * vue.k;
  vue.x = l <= L ? (L - l) / 2 : borne(vue.x, L - l, 0);
  vue.y = m <= H ? (H - m) / 2 : borne(vue.y, H - m, 0);
  g.style.width = l + 'px'; g.style.height = m + 'px';
  g.style.transform = 'translate(' + Math.round(vue.x) + 'px,' + Math.round(vue.y) + 'px)';
  $('grand-mot').textContent = l > L + 2 || m > H + 2 ? dis('glisseImage') : '';
}
(function () {
  var z = $('grand-zone'), g = null;
  z.addEventListener('pointerdown', function (e) { if (vue && e.isPrimary) { g = { x: e.clientX - vue.x, y: e.clientY - vue.y }; try { z.setPointerCapture(e.pointerId); } catch (x) {} } });
  z.addEventListener('pointermove', function (e) { if (g && e.isPrimary) { vue.x = e.clientX - g.x; vue.y = e.clientY - g.y; poserVue(); } });
  ['pointerup', 'pointercancel'].forEach(function (t) { z.addEventListener(t, function () { g = null; }); });
})();

function boutonGros(texte, classe, faire) {
  var b = cree('button', 'gros ' + classe, texte);
  b.type = 'button';
  b.addEventListener('click', faire);
  return b;
}
function fabriqueRepos(c) {
  var r = cree('div', 'repos'), suivant = chapitres[c.i + 1], orn = cree('div', 'orn'), choix = cree('div', 'choix');
  orn.setAttribute('aria-hidden', 'true');
  if (suivant) {
    var np = suivant.p !== c.p;
    var fini = c.num && !(+suivant.el.getAttribute('data-num'));
    r.appendChild(cree('p', 'fin', dis(fini ? 'finHistoire' : np ? 'finPartie' : 'finChapitre')));
    r.appendChild(cree('p', 'quoi', dis('cite', { t: np && c.partie ? c.partie : c.nomCourt })));
    r.appendChild(orn);
    r.appendChild(cree('p', 'quoi', np && suivant.partie ? dis('ensuite', { t: suivant.partie }) : dis('suivant')));
    r.appendChild(cree('p', 'apres', suivant.nomCourt));
    r.appendChild(choix);
    choix.appendChild(boutonGros(dis('continuer'), 'plein', function () { allerChapitre(c.i + 1, null, true); }));
    choix.appendChild(boutonGros(dis(MEMOIRE ? 'arret' : 'arretNu'), 'clair', faireUnePause));
  } else {
    r.appendChild(cree('p', 'fin', dis('finLivre')));
    r.appendChild(orn);
    r.appendChild(cree('p', 'apres', dis('merci')));
    r.appendChild(choix);
    choix.appendChild(boutonGros(dis('revoirSommaire'), 'plein', function () { ouvrir('sommaire'); }));
    choix.appendChild(boutonGros(dis('revoirCouv'), 'clair', function () { montrer('couverture'); }));
  }
  return r;
}

/* ================= Ce qu'elle retient ================= */
var etat;               /* {p:{c,b,k,x,f,l,r}, t, n, vus:{id:part lue}, places:{id:ancre}, aide} */
function lireAdresse() {
  var h = location.hash.slice(1), o = {}, e;
  if (h.indexOf('p=') < 0) return null;
  h.split('&').forEach(function (m) { var k = m.indexOf('='); o[m.slice(0, k)] = decodeURIComponent(m.slice(k + 1)); });
  e = { t: o.t != null ? +o.t : null, n: +o.n || 0, vus: {}, places: {}, aide: 1 };
  var q = (o.p || '').split('.');
  if (q.length >= 3) e.p = { c: q[0], b: +q[1] || 0, k: +q[2] || 0, f: q[3] === 'f' ? 1 : 0, l: o.g };
  (o.l || '').split('').forEach(function (v, i) {
    v = parseInt(v, 36);
    if (v && chapitres[i]) e.vus[chapitres[i].id] = v >= 35 ? 1 : v / 35;
  });
  return e;
}
function ecrireAdresse() {
  var p = etat.p;
  if (!p) return;
  var l = chapitres.map(function (c) { var v = etat.vus[c.id] || 0; return (v >= 1 ? 35 : Math.min(34, Math.ceil(v * 35))).toString(36); }).join('').replace(/0+$/, '');
  var h = '#p=' + encodeURIComponent(p.c) + '.' + p.b + '.' + p.k + (p.f ? '.f' : '') + '&t=' + etat.t + '&n=' + (etat.n ? 1 : 0) + (p.l ? '&g=' + p.l : '') + (l ? '&l=' + l : '');
  try { history.replaceState(history.state, '', h); } catch (e) { try { location.replace(h); } catch (e2) {} }
}
function charger() {
  var e = null;
  if (boite) try { e = JSON.parse(boite.getItem(CLE) || 'null'); } catch (x) { e = null; }
  if (!e || typeof e !== 'object') e = lireAdresse() || {};
  e.vus = e.vus || {}; e.places = e.places || {};
  if (e.t == null || !TAILLES[e.t]) e.t = TAILLE_DEPART;
  return e;
}
function sauver() {
  if (boite) try { boite.setItem(CLE, JSON.stringify(etat)); } catch (e) { MEMOIRE = false; }
  ecrireAdresse();
}

/* Une place = chapitre, bloc, lettre, et un bout de la phrase pour la retrouver si le texte a été corrigé depuis. */
function place(c, a) {
  if (a.f) return { c: c.id, b: 0, k: 0, f: 1 };
  function o(p) { if (D.langue) { p.l = D.langue; if (a.k) p.r = Math.round(1000 * a.k / Math.max(1, longueur(c.blocs[a.b]))) / 1000; } return p; }
  /* La page commence par une image ou une musique : c'est la phrase d'après qui sert de repère. */
  var d = 0;
  while (!texteDe(c.blocs[a.b + d]) && c.blocs[a.b + d + 1]) d++;
  return o({ c: c.id, b: a.b, k: a.k, x: texteDe(c.blocs[a.b + d]).substr(d ? 0 : a.k, 40), d: d });
}
function retrouver(p) {
  if (!p) return null;
  var c = null, i, a = { b: p.b || 0, k: p.k || 0 }, ec = p.d || 0;
  for (i = 0; i < chapitres.length; i++) if (chapitres[i].id === p.c) c = chapitres[i];
  if (p.f && c) return { c: c, a: { f: 1 } };
  if (c && p.l && p.l !== D.langue) {
    /* Une place prise dans une autre langue : le même paragraphe, au même endroit à peu près, au début d'un mot. */
    a.b = borne(a.b, 0, c.blocs.length - 1);
    var tx = texteDe(c.blocs[a.b]), k = Math.floor((p.r || 0) * longueur(c.blocs[a.b]));
    while (k > 0 && !/\s/.test(tx.charAt(k - 1))) k--;
    return { c: c, a: { b: a.b, k: k } };
  }
  function dans(ch) {
    /* La même phrase, la plus proche de l'endroit d'avant. */
    var mieux = null, loin = 1e9;
    for (var j = 0; j < ch.blocs.length; j++) {
      var t = texteDe(ch.blocs[j]), o = t.indexOf(p.x);
      while (o >= 0 && t.substr(o, 40) !== p.x) o = t.indexOf(p.x, o + 1);
      if (o >= 0 && Math.abs(j - ec - a.b) < loin) { loin = Math.abs(j - ec - a.b); mieux = { c: ch, a: { b: Math.max(0, j - ec), k: ec ? 0 : o } }; }
    }
    return mieux;
  }
  if (p.x && p.x.length > 5 && !(c && c.blocs[a.b + ec] && texteDe(c.blocs[a.b + ec]).substr(ec ? 0 : a.k, 40) === p.x)) {
    var r = c && dans(c);
    for (i = 0; !r && i < chapitres.length; i++) r = dans(chapitres[i]);
    if (r) return r;
  }
  if (!c) return null;
  a.b = borne(a.b, 0, c.blocs.length - 1);
  a.k = borne(a.k, 0, Math.max(0, longueur(c.blocs[a.b]) - 1));
  return { c: c, a: a };
}

/* ================= La mise en pages ================= */
var M = {};             /* mesures : colonne, gouttière, pas, hauteur, pages par vue */
var cur = { c: chapitres[0], v: 0 }, ancre = { b: 0, k: 0 }, ici = null;
var portee = doc.createRange();

function mesurer() {
  var L = Math.floor(zone.clientWidth), H = Math.floor(zone.clientHeight), em = TAILLES[etat.t];
  var marge = Math.round(borne(L * 0.055, 16, 40)), mv = Math.round(borne(H * 0.03, 8, 34));
  var nb = 1, col = Math.min(L - 2 * marge, Math.round(em * 33));
  if (L > H && L >= 760) {
    var demi = Math.floor(L / 2) - 2 * marge;
    if (demi >= em * 16) { nb = 2; col = Math.min(demi, Math.round(em * 30)); }
  }
  M = { em: em, L: L, nb: nb, col: col, gap: 2 * marge, pas: col + 2 * marge, h: H - 2 * mv, mv: mv };
  M.vue = M.pas * nb;
  M.signe = [em, nb, col, marge, M.h].join('/');
  fenetre.style.width = M.vue + 'px';
  fenetre.style.height = M.h + 'px';
  fenetre.style.left = Math.floor((L - M.vue) / 2) + 'px';
  fenetre.style.top = mv + 'px';
  livre.classList.toggle('double', nb === 2);
}
function rectCar(b, k) {
  var ns = b._noeuds, i = ns.length - 1, r, j, q, o;
  while (i > 0 && ns[i].d > k) i--;
  for (; i < ns.length; i++) {
    for (o = Math.max(0, k - ns[i].d); o < ns[i].n.data.length; o++) {
      if (/\s/.test(ns[i].n.data.charAt(o))) continue;
      portee.setStart(ns[i].n, o); portee.setEnd(ns[i].n, o + 1);
      r = portee.getClientRects();
      for (j = 0; j < r.length; j++) { q = r[j]; if (q.width > 0 && q.height > 0) return q; }
    }
  }
  r = b.getClientRects();
  return r[r.length - 1] || b.getBoundingClientRect();
}
function rectDebut(b) {
  if (b._noeuds && b._noeuds.length) return rectCar(b, 0);
  var r = b.getClientRects();
  return r[0] || b.getBoundingClientRect();
}
function rectFin(b) {
  if (b._noeuds && b._noeuds.length) {
    var t = b.textContent.replace(/\s+$/, '').length;
    return rectCar(b, Math.max(0, t - 1));
  }
  var r = b.getClientRects();
  return r[r.length - 1] || b.getBoundingClientRect();
}
function pageDuRect(c, r) { return Math.max(0, Math.floor((r.left + 2 - c.el.getBoundingClientRect().left) / M.pas)); }
function pageDuBloc(c, b) { return pageDuRect(c, rectDebut(b)); }

function serrer(el, max, base, mini) {
  /* Rapetisse un bloc qu'on ne peut pas couper, jusqu'à ce qu'il tienne dans la page. */
  var t = base, saut = el.classList.contains('saut');
  el.style.fontSize = '';
  el.classList.add('saut');               /* mesuré en haut d'une page, là où il est entier */
  while (el.scrollHeight > max && t > mini) { t = Math.max(mini, t - 0.06); el.style.fontSize = t.toFixed(2) + 'em'; }
  if (!saut) el.classList.remove('saut');
}
function tailleImage(im, l, max) {
  /* Si l'on peut, chaque pixel du dessin couvre un nombre entier de points de l'écran : rien ne bave, rien ne tremble. */
  var n = +im.getAttribute('width') || 1, h = +im.getAttribute('height') || 1, d = window.devicePixelRatio || 1;
  var x = l * d / n, k = Math.round(x), net = x >= 3;
  if (k * n / d > (max || l) + 0.5) k = Math.floor(x + 0.02);
  if (k >= 1 && k * n / d >= l * 0.84) { l = k * n / d; net = true; }
  im.classList.toggle('net', net);
  im.style.width = l.toFixed(3) + 'px';
  im.style.height = (l * h / n).toFixed(3) + 'px';
}
function largeurVoulue(f, im) {
  /* En proportion des lettres : qui lit gros voit gros. */
  var g = /\b(fig|ill|portrait|large|photo)\b/.exec(f.className), e = { fig: 21, ill: 21, portrait: 7.5, large: 40, photo: 17 };
  if (g) return e[g[1]] * M.em;
  return Math.max(+im.getAttribute('data-l') || 0, 6 * M.em);
}
function poserFigure(c, f, avant) {
  var ims = tous('img', f), im = ims[0], cap = f.querySelector('figcaption');
  if (!im) return;
  var n = +im.getAttribute('width') || 1, h = +im.getAttribute('height') || 1, voulu = largeurVoulue(f, im);
  if (cap) cap.style.fontSize = '';
  f.classList.remove('cote');
  var mt = parseFloat(getComputedStyle(f).marginTop) || 0;
  if (cap && M.h < 340 && M.col >= 420) {
    /* Téléphone couché : la légende se met à côté de l'image, qui garde toute la hauteur. */
    f.classList.add('cote', 'saut');
    var rc = h / n, libre = M.h - mt - 6, mc = Math.min(M.col * 0.56, libre / rc), tc = 0.84;
    var poser = function (h, m) {
      tc = 0.84; cap.style.fontSize = '';
      tailleImage(im, Math.min(m, voulu), m);
      while (cap.offsetHeight > h && tc > 0.4) { tc -= 0.05; cap.style.fontSize = tc.toFixed(2) + 'em'; }
    };
    poser(libre, mc);
    f.classList.remove('saut');
    if (avant) {
      /* Quelques lignes seules, puis l'image à la page d'après : elle rapetisse un peu et reste avec elles. */
      var fa = rectFin(avant), reste2 = M.h - (fa.bottom - c.el.getBoundingClientRect().top) - mt - 8;
      if (pageDuRect(c, im.getBoundingClientRect()) > pageDuRect(c, fa) && reste2 >= Math.max(110, libre * 0.55)) {
        poser(reste2, Math.min(mc, reste2 / rc));
        if (pageDuRect(c, im.getBoundingClientRect()) > pageDuRect(c, fa) || f.getClientRects().length > 1) poser(libre, mc);
      }
    }
    if (f.getClientRects().length > 1 || (avant && (avant === c.orn || avant.nodeName === 'H2') && pageDuRect(c, im.getBoundingClientRect()) > pageDuRect(c, rectFin(avant)))) f.classList.add('saut');
    return;
  }
  /* Mesurer la légende en haut d'une page, là où rien ne peut la couper. */
  f.classList.add('saut');
  tailleImage(im, 1);
  var texte = f.getBoundingClientRect().height - 1, t = 0.84;
  while (cap && texte > M.h * 0.5 && t > 0.45) { t -= 0.05; cap.style.fontSize = t.toFixed(2) + 'em'; texte = f.getBoundingClientRect().height - 1; }
  f.classList.remove('saut');
  var plein = M.h - texte - mt - 3, r = h / n;
  /* Une grande image ne mange pas toute la page si un peu de texte peut vivre avec elle. */
  var hmax = Math.min(plein, M.h < 340 ? Math.max(M.h * 0.5, 110) : M.h * 0.6);
  var lmax = Math.min(M.col, hmax / r), l = Math.min(lmax, voulu);
  tailleImage(im, l, lmax);
  function ailleurs() { return pageDuRect(c, im.getBoundingClientRect()) > pp || coupee(); }
  function coupee() { return cap && cap.textContent && pageDuRect(c, rectFin(cap)) !== pageDuRect(c, im.getBoundingClientRect()); }
  var pa, pp = 0;
  if (avant) {
    pa = rectFin(avant); pp = pageDuRect(c, pa);
    if (ailleurs()) {
      /* Elle ne tient pas sous le texte : la rapetisser un peu plutôt que de laisser un grand blanc. */
      var reste = M.h - (pa.bottom - c.el.getBoundingClientRect().top) - mt - texte - 8;
      var titre = /^H[234]$/.test(avant.nodeName) || avant === c.orn;
      var bas = Math.min(l * r, Math.max(l * r * (titre ? 0.4 : 0.55), titre ? 60 : 90));
      if (reste >= bas) {
        tailleImage(im, reste / r);
        if (ailleurs()) tailleImage(im, l, lmax);
      }
    }
  }
  if (coupee() || f.getClientRects().length > 1 || (avant && (avant === c.orn || avant.nodeName === 'H2') && ailleurs())) f.classList.add('saut');
}
function disposer(c) {
  if (c.el.parentNode !== fenetre) fenetre.appendChild(c.el);
  if (c.signe === M.signe) return;
  var s = c.el.style, k, b, lig = Math.round(M.em * 1.5);
  s.fontSize = M.em + 'px';
  s.lineHeight = lig + 'px';
  s.left = (M.gap / 2) + 'px';
  s.height = M.h + 'px';
  s.width = (M.nb * M.col + (M.nb - 1) * M.gap) + 'px';
  s.webkitColumnWidth = s.columnWidth = M.col + 'px';
  s.webkitColumnGap = s.columnGap = M.gap + 'px';
  c.el.classList.toggle('etroit', M.col < M.em * 17);
  tous('.saut', c.el).forEach(function (e) { e.classList.remove('saut'); });
  tous('hr', c.el).forEach(function (e) { e.style.display = ''; });
  c.repos.style.height = M.h + 'px';
  var h2 = c.el.querySelector('h2');
  if (h2) {
    h2.style.fontSize = c.ouv.style.fontSize = '';
    /* Tout l'en-tête doit tenir sur une page, titre entier compris. On le mesure en haut d'une page. */
    h2.classList.add('saut');
    var t = 1.5, dessus = c.ouv.offsetHeight + parseFloat(getComputedStyle(c.ouv).marginBottom || 0), dessous = c.orn.offsetHeight + 1.2 * M.em;
    while (t > 0.7 && (h2.scrollWidth > h2.clientWidth + 1 || h2.scrollHeight + (t > 1 ? dessus : 0) > M.h * 0.52 || h2.scrollHeight + dessus + dessous > M.h * 0.96)) {
      t -= 0.06; h2.style.fontSize = t.toFixed(2) + 'em';
    }
    h2.classList.remove('saut');
    c.orn.style.display = '';
    var eparse = function () { var po = pageDuRect(c, c.ouv.getBoundingClientRect()); return pageDuRect(c, rectFin(h2)) !== po || (c.orn.offsetHeight && (pageDuRect(c, rectFin(c.orn)) !== po || c.orn.getBoundingClientRect().width > 120)); };
    if (eparse()) c.orn.style.display = 'none';
    while (eparse() && t > 0.45) { t -= 0.05; h2.style.fontSize = t.toFixed(2) + 'em'; }
  }
  if (c.ouvPartie) {
    /* La page d'une partie nouvelle : le nom et le rappel, posés un peu au-dessus du milieu. */
    c.ouvPartie.style.paddingTop = '';
    var rap = c.ouvPartie.nextElementSibling, fr;
    if (c.tableau) poserTableau(c, rap); else serrer(c.ouvPartie, M.h * 0.45, 1, 0.55);
    fr = rectFin(rap);
    if (pageDuRect(c, fr) === 0 && !c.tableau) c.ouvPartie.style.paddingTop = Math.round(M.em * 0.6 + (M.h - (fr.bottom - c.el.getBoundingClientRect().top)) * 0.36) + 'px';
  }
  if (h2) {
    /* Sous le titre du chapitre, au moins deux lignes de texte ; sinon le titre a sa page à lui. */
    var un = c.blocs[c.blocs.indexOf(h2) + 1];
    if (un) {
      un.classList.add('saut');
      var pied = c.orn.offsetHeight ? c.orn : h2;
      var place2 = M.h - (pied.getBoundingClientRect().bottom - c.el.getBoundingClientRect().top) - parseFloat(getComputedStyle(pied).marginBottom || 0);
      var assez = place2 >= (un.nodeName === 'FIGURE' ? 60 : un.classList.contains('musique') ? 0 : lig * 2 + 6);
      if (assez) un.classList.remove('saut');
      if (c.premier) c.premier.classList.toggle('premier', assez && c.premier === un && place2 >= lig * 4 && M.col >= M.em * 14);
    }
  }
  for (k = 0; k < c.blocs.length; k++) {
    b = c.blocs[k];
    var avant = c.blocs[k - 1];
    if (b.classList.contains('musique')) {
      /* « (Link's Awakening) » après le titre, si cela ne prend pas une ligne de plus. */
      var plus = b.querySelector('.plus');
      if (plus) { plus.hidden = true; var ht = b.offsetHeight; plus.hidden = false; if (b.offsetHeight > ht) plus.hidden = true; }
      serrer(b, M.h - 8, 1, 0.5);
      if (b.getClientRects().length > 1) b.classList.add('saut');
    }
    if (b.nodeName === 'FIGURE') {
      poserFigure(c, b, avant ? (avant.nodeName === 'H2' && c.orn.offsetHeight ? c.orn : avant) : null);
    }
    /* Un signe de pause ne reste pas seul sur une page. */
    if (avant && avant.nodeName === 'HR' && pageDuBloc(c, b) > pageDuBloc(c, avant) && avant.getBoundingClientRect().top - c.el.getBoundingClientRect().top < lig) avant.style.display = 'none';
    if (/^H[34]$/.test(b.nodeName)) serrer(b, Math.min(M.h * 0.55, M.h - 2.4 * lig), 1.14, 0.62);
    /* Un titre ne reste jamais seul en bas de page. */
    if (avant && /^H[34]$/.test(avant.nodeName) && pageDuBloc(c, b) > pageDuRect(c, rectFin(avant))) {
      var tr = rectDebut(avant), haut = tr.top - c.el.getBoundingClientRect().top;
      if (haut > lig) {
        avant.classList.add('saut');
        if (b.nodeName === 'FIGURE') poserFigure(c, b, avant);
      }
    }
  }
  serrerRepos(c.repos);
  c.pages = pageDuRect(c, c.repos.getBoundingClientRect());
  c.vues = Math.ceil((c.pages + 1) / M.nb);
  marquer(c);
  c.signe = M.signe;
  retenirCompte(c);
}
function serrerRepos(r) {
  var t = 1;
  r.style.fontSize = '';
  r.classList.toggle('court', M.h < 330);
  r.classList.toggle('cote', M.h < 330 && M.col >= 440);
  while (t > 0.4 && r.scrollHeight > r.clientHeight) { t -= 0.05; r.style.fontSize = t.toFixed(2) + 'em'; }
}

/* Première lettre d'une page, et page d'une lettre. */
function ancreDe(c, page) {
  if (page >= c.pages) return { f: 1 };
  if (page === 0) return { b: 0, k: 0 };
  for (var i = 0; i < c.blocs.length; i++) {
    var b = c.blocs[i];
    if (pageDuRect(c, rectFin(b)) < page) continue;
    if (!longueur(b) || pageDuBloc(c, b) >= page) return { b: i, k: 0 };
    var g = 0, d = longueur(b) - 1, m;
    while (g < d) { m = (g + d) >> 1; if (pageDuRect(c, rectCar(b, m)) >= page) d = m; else g = m + 1; }
    while (/\s/.test(b.textContent.charAt(g))) g++;
    return { b: i, k: g };
  }
  return { f: 1 };
}
function pageDe(c, a) {
  if (a.f) return c.pages;
  if (!a.b && !a.k) return 0;
  var b = c.blocs[a.b];
  return Math.min(c.pages, a.k && longueur(b) ? pageDuRect(c, rectCar(b, a.k)) : pageDuBloc(c, b));
}
function partLue(c, page) {
  if (page >= c.pages) return 1;
  var a = ancreDe(c, page);
  return a.f ? 1 : Math.min(0.99, (c.debuts[a.b] + a.k) / c.total);
}

/* Le chapitre courant et ses deux voisins sont côte à côte, comme des wagons. */
function ranger(anime, dx) {
  var i = cur.c.i, W = M.vue;
  chapitres.forEach(function (c) {
    if (!c.el.parentNode) return;
    var d = c.i - i, x;
    if (Math.abs(d) > 1) { fenetre.removeChild(c.el); return; }
    if (d === 0) x = -cur.v * W; else if (d === 1) x = (cur.c.vues - cur.v) * W; else x = -(c.vues + cur.v) * W;
    c.el.classList.toggle('anime', !!anime);
    c.el.style.transform = 'translateX(' + Math.round(x + (dx || 0)) + 'px)';
    c.el.style.webkitTransform = c.el.style.transform;
    if (d) c.el.setAttribute('aria-hidden', 'true'); else c.el.removeAttribute('aria-hidden');
    c.el.inert = !!d;
  });
}
var attenteVoisins = 0;
function voisins(vite) {
  clearTimeout(attenteVoisins);
  function f() {
    [cur.c.i + 1, cur.c.i - 1].forEach(function (i) { if (chapitres[i]) { disposer(chapitres[i]); imagesDe(chapitres[i]); } });
    ranger(false);
    cartesDevant();
  }
  if (vite) f(); else attenteVoisins = setTimeout(f, 380);
}
function aller(c, v, anime) {
  disposer(c);
  imagesDe(c);
  if (anime && c !== cur.c && Math.abs(c.i - cur.c.i) === 1) { ranger(false); void fenetre.offsetWidth; }
  else if (c !== cur.c) anime = false;
  cur = { c: c, v: borne(v, 0, c.vues - 1) };
  ranger(anime);
  voisins();
}
/* Retenir la place après chaque page tournée (pas après un changement de taille : la place reste la même). */
function noter() {
  depliee = null;
  var c = cur.c, p = cur.v * M.nb;
  ancre = ancreDe(c, p);
  etat.p = place(c, ancre);
  var lu = partLue(c, p + M.nb);
  if (p + M.nb <= c.pages && lu >= 1) lu = 0.99;
  if (!(etat.vus[c.id] >= lu)) etat.vus[c.id] = Math.round(lu * 1000) / 1000;
  if (ancre.f) delete etat.places[c.id]; else etat.places[c.id] = etat.p;
  sauver();
}
var tDevant = 0;
function afficher() {
  var c = cur.c, p = cur.v * M.nb, r = c.pages - p - M.nb, t, astuce = false, bord = false;
  $('titre-courant').textContent = c.nomCourt;
  ajusterLigne($('titre-courant'));
  var bref = $('titre-courant').clientWidth < 230;
  if (p >= c.pages) t = dis('chapFini');
  else if (r <= 0) t = dis(bref ? 'derniereB' : 'derniere');
  else t = disN(bref ? 'resteB' : 'reste', r);
  /* Le numéro d'abord ; ce qui reste du chapitre, seulement s'il y a la place. */
  var no = numero(c, cur.v);
  if (no) t = no + (bref2() || ($('b-suite').offsetLeft - $('b-avant').offsetLeft < 400 && r > 0) ? '' : '|' + t);
  livre.classList.toggle('apprend', !etat.aide);
  if (!etat.aide) t = dis('aideTourner');
  else if ((etat.mots || 0) < 3 && marques().length) { t = dis('aideMot'); astuce = true; }
  else if ((etat.bord || 0) < 2 && etat.mots >= 3 && !corps.classList.contains('v-large')) { t = dis('aideBord'); astuce = bord = true; }
  else if (son.id) t = t.split('|')[0];
  livre.classList.toggle('astuce', astuce);
  livre.classList.toggle('bord', bord);
  $('reste').textContent = '';
  $('reste').classList.toggle('num', !!no && !astuce && !!etat.aide);
  t.split('|').forEach(function (m, i) { if (i) $('reste').appendChild(doc.createTextNode(' ')); $('reste').appendChild(cree('span', '', m)); });
  ajusterEtat();
  c.mots.forEach(function (s) {
    /* Au clavier et au lecteur d'écran : seulement les mots marqués de la page qu'on lit. */
    if (s._v === cur.v && s.classList.contains('m')) { s.setAttribute('role', 'button'); s.tabIndex = 0; }
    else if (s.hasAttribute('role')) { s.removeAttribute('role'); s.removeAttribute('tabindex'); }
  });
  $('b-suite').disabled = c.i === chapitres.length - 1 && cur.v >= c.vues - 1;
  $('b-moins').disabled = etat.t <= 0;
  $('b-plus').disabled = etat.t >= TAILLES.length - 1;
  cur.part = partLue(c, p + M.nb);
  situer();
  if (D.fichiers) { clearTimeout(tDevant); tDevant = setTimeout(cartesDevant, 700); }
}
function ajusterEtat() {
  var e = $('reste'), b = e.parentNode, t;
  e.style.fontSize = '';
  t = parseFloat(getComputedStyle(e).fontSize);
  while ((e.offsetHeight > (bref2() && !/astuce|apprend/.test(livre.className) ? 17 : son.id ? 34 : 48) || e.scrollWidth > b.clientWidth) && t > 10) { t -= 0.5; e.style.fontSize = t + 'px'; }
}
function bref2() { return getComputedStyle($('titre-courant')).display === 'flex'; }
function ajusterLigne(e) {
  e.style.fontSize = '';
  var t = parseFloat(getComputedStyle(e).fontSize);
  while ((e.scrollWidth > e.clientWidth || e.scrollHeight > e.clientHeight) && t > 11) { t -= 0.5; e.style.fontSize = t + 'px'; }
}
function tourner(sens, sansAnime) {
  dernierGeste = Date.now();
  var c = cur.c, v = cur.v + sens;
  if (etat.aide && (etat.mots || 0) < 3) { if (marques().length) etat.mots = (etat.mots || 0) + 1; }
  else if (etat.aide && (etat.bord || 0) < 2) etat.bord = (etat.bord || 0) + 1;
  cacherAide();
  if (v >= 0 && v < c.vues) aller(c, v, !sansAnime);
  else if (v < 0) {
    if (!c.i) { ranger(false); if (ecran === 'livre') montrer('couverture'); return false; }
    disposer(chapitres[c.i - 1]);
    aller(chapitres[c.i - 1], chapitres[c.i - 1].vues - 1, !sansAnime);
  } else {
    if (c.i === chapitres.length - 1) { ranger(true); return false; }
    aller(chapitres[c.i + 1], 0, !sansAnime);
  }
  if (cur.c !== c && son.etat === 'pause') arreterMusique();
  noter(); afficher();
  return true;
}
function allerChapitre(i, a, anime) {
  var c = chapitres[i];
  if (ecran !== 'livre') montrer('livre');
  if (a) { disposer(c); aller(c, Math.floor(pageDe(c, a) / M.nb), false); } else aller(c, 0, anime);
  noter(); afficher();
}
function refaire() {
  dernierGeste = Date.now();
  /* Nouvelle taille d'écran ou de lettres : retrouver la page qui contient la même lettre. */
  mesurer();
  var c = cur.c;
  disposer(c);
  cur.v = Math.floor(pageDe(c, ancre) / M.nb);
  ranger(false); afficher(); voisins(); compter();
}

/* ================= Les numéros de page ================= */
/* Ils dépendent de l'écran et des lettres : chaque chapitre est mis en pages à son tour, quand on ne touche à rien, et
   les nombres sont gardés pour chaque réglage. La place de lecture, elle, ne s'en sert jamais. */
var PAGES = CLE + '-pages' + (D.langue ? '-' + D.langue : ''), comptes = {}, num = null, dernierGeste = 0, tCompte = 0;
(function () {
  var g = null;
  if (boite) try { g = JSON.parse(boite.getItem(PAGES) || 'null'); } catch (e) {}
  if (g && g.v === D.version && g.s) comptes = g.s;
})();
function retenirCompte(c) {
  var t = comptes[M.signe] || (comptes[M.signe] = []), n = M.nb > 1 ? c.vues * M.nb : c.pages + 1;
  if (t[c.i] !== n) { t[c.i] = n; num = null; }
}
function numeros() {
  /* debut[i] : la page où commence le chapitre i, si on la connaît ; total : quand tout est compté. */
  if (num && num.signe === M.signe) return num;
  var t = comptes[M.signe] || [], n = 1, i, d = [];
  for (i = 0; i < chapitres.length && n; i++) { d.push(n); n = t[i] ? n + t[i] : 0; }
  return (num = { signe: M.signe, debut: d, total: n ? n - 1 : 0 });
}
function numero(c, v) {
  var q = numeros(), d = q.debut[c.i], p;
  if (!d) return '';
  p = d + v * M.nb;
  return dis(M.nb > 1 ? 'pages' : 'page', { p: p, q: p + 1 }) + (q.total ? dis('surTotal', { n: q.total }) : '');
}
function compter() {
  clearTimeout(tCompte);
  if (ouvert && !numeros().total) tCompte = setTimeout(compterUn, 260);
}
function compterUn() {
  /* Un chapitre à la fois : ceux d'avant d'abord, ils donnent le numéro de la page. */
  var q = numeros(), t = comptes[M.signe] || [], i = 0, h = performance.now(), su = q.debut[cur.c.i], c;
  if (!ouvert || q.total) return;
  if (doc.hidden || carte || Date.now() - dernierGeste < 600) { compter(); return; }
  while (t[i]) i++;
  c = chapitres[i];
  disposer(c);
  ranger(false);                                       /* il retourne aussitôt à sa place, hors de la page qu'on lit */
  h = performance.now() - h;
  q = numeros();
  if (q.total) garderComptes();
  if (q.total || q.debut[cur.c.i] !== su) renumeroter();
  if (!q.total) tCompte = setTimeout(function () { if (window.requestIdleCallback) requestIdleCallback(compterUn, { timeout: 900 }); else compterUn(); }, Math.max(16, h));
}
function garderComptes() {
  /* Les dix derniers réglages, pas plus. */
  var o = {}, k = Object.keys(comptes).filter(function (s) { return s !== M.signe; }).slice(-9);
  k.push(M.signe);
  k.forEach(function (s) { for (var i = 0; i < chapitres.length; i++) if (!comptes[s][i]) return; o[s] = comptes[s]; });
  if (boite) try { boite.setItem(PAGES, JSON.stringify({ v: D.version, s: o })); } catch (e) {}
}
function renumeroter() {
  if (ecran === 'livre') afficher(); else situer();
  if (ecran === 'sommaire') poserNumeros(sommaire);
}
function poserNumeros(l) {
  var d = numeros().debut;
  l.pages.forEach(function (p) { tous('[data-pg]', p).forEach(function (e) { e.textContent = d[+e.getAttribute('data-pg')] || ''; }); });
}
function avance() {
  /* La part du livre déjà passée : en pages si on les connaît, sinon en lettres. */
  var q = numeros(), c = cur.c, tout = 0, avant = 0;
  if (q.total) return Math.min(1, (q.debut[c.i] - 1 + (cur.v + 1) * M.nb) / q.total);
  chapitres.forEach(function (d) { tout += d.total; if (d.i < c.i) avant += d.total; });
  return (avant + c.total * (cur.part || 0)) / tout;
}

/* ================= Le volet : où l'on en est ================= */
/* Large écran : il se tient à gauche du texte, et on peut le replier. Téléphone : un tiroir, par-dessus la page. */
var volet, tiroir = null, depliee = null, dessinVolet = '';
function poserVolet() {
  var large = window.innerWidth >= 1000 && window.innerHeight >= 560;
  corps.classList.toggle('v-large', large);
  corps.classList.toggle('v-fixe', large && etat.volet !== 0);
  if (large && tiroir) { fermerTiroir(); reculer(1); }
}
function basculerVolet() {
  if (tiroir) { fermerTiroir(); reculer(1); return; }
  etat.bord = 2;
  if (corps.classList.contains('v-large')) {
    etat.volet = corps.classList.contains('v-fixe') ? 0 : 1;
    poserVolet(); refaire(); sauver();
    try { (etat.volet ? $('v-fermer') : $('languette')).focus({ preventScroll: true }); } catch (e) {}
    return;
  }
  tiroir = { quand: Date.now() };
  depliee = null;
  poser('volet');
  corps.classList.add('v-tiroir');
  livre.inert = true;
  situer(true);
  sauver();
  try { $('v-fermer').focus({ preventScroll: true }); } catch (e) {}
}
function fermerTiroir() {
  if (!tiroir) return;
  tiroir = null;
  corps.classList.remove('v-tiroir');
  livre.inert = false;
  try { $('languette').focus({ preventScroll: true }); } catch (e) {}
}
function dernierAtteint() {
  for (var i = chapitres.length - 1; i > cur.c.i; i--) if (etat.vus[chapitres[i].id]) return i;
  return cur.c.i;
}
/* Un titre qui dévoile une surprise attend qu'on y arrive. */
function connu(c) { return !c.cache || c.i <= dernierAtteint(); }
function nomPartie(p) { return p.cache && p.chapitres[0].i > dernierAtteint() ? '???' : p.nom; }
function pointChapitre(c) {
  /* Ce que disent le sommaire et le volet d'un chapitre : le même titre, la même part lue, le même numéro. */
  var la = c === cur.c && ouvert, su = connu(c);
  return { la: la, lu: etat.vus[c.id] >= 1, part: la ? cur.part || 0 : etat.vus[c.id] || 0, nom: su ? c.nomCourt : '???', cache: !su };
}
function nomDit(c, s) {
  var n = s.cache ? dis('titreSecret') : s.nom;
  return c.num ? dis('chapitreT', { n: c.num, t: n }) : n;
}
function numeroDe(c) {
  var e = cree('span', 'pg', String(numeros().debut[c.i] || ''));
  e.setAttribute('data-pg', c.i);
  return e;
}
function versChapitre(c) {
  /* Le chapitre où l'on est : on ne bouge pas. Un autre : là où on l'avait laissé, ou à son début. */
  if (tiroir) { fermerTiroir(); reculer(1); }
  if (c === cur.c) montrer('livre'); else allerChapitre(c.i, placeDans(c));
}
function lignePartie(p, ouverte) {
  var ici = p === ouverte, lus = p.chapitres.every(function (c) { return etat.vus[c.id] >= 1; }), nom = nomPartie(p);
  var b = cree('button', 'v-partie' + (ici ? ' ouverte' : '') + (lus ? ' lu' : '') + (p === cur.c.p ? ' la' : ''));
  b.type = 'button';
  b.appendChild(cree('span', 't', nom));
  if (lus) b.appendChild(cree('span', 'coche'));
  b.setAttribute('aria-expanded', ici ? 'true' : 'false');
  b.setAttribute('aria-label', (nom === '???' ? dis('partieSecrete') : nom) + (lus ? dis('aToutLu') : ''));
  b.addEventListener('click', function () { if (!ici) { depliee = p; dessinerVolet(true); } });
  return b;
}
function ligneChapitre(c) {
  var s = pointChapitre(c), l = cree('button', 'v-ch' + (s.la ? ' ici' : '') + (s.lu ? ' lu' : '')), tx = cree('span', 't', s.nom);
  l.type = 'button';
  l.setAttribute('data-ch', c.i);
  l.appendChild(cree('span', 'coche', s.lu || !c.num ? '' : String(c.num)));
  if (s.la) { var j = cree('span', 'jauge'); j.appendChild(cree('i')); tx.appendChild(j); l.setAttribute('aria-current', 'true'); }
  l.setAttribute('aria-label', nomDit(c, s) + (s.la ? dis('aIci') : s.lu ? dis('aLu') : ''));
  l.appendChild(tx); l.appendChild(numeroDe(c));
  l.addEventListener('click', function () { versChapitre(c); });
  return l;
}
function dessinerVolet(force) {
  if (!tiroir && !corps.classList.contains('v-fixe')) { dessinVolet = ''; return; }
  var e = $('v-corps'), ouverte = depliee || cur.c.p, H = e.clientHeight;
  var signe = [e.clientWidth, H, cur.c.i, ouverte.chapitres[0].i, tiroir ? 1 : 0, Object.keys(etat.vus).filter(function (k) { return etat.vus[k] >= 1; }).length].join('/');
  if (!force && signe === dessinVolet) return;
  dessinVolet = signe;
  /* Tout sur une page, en serrant un peu les lignes s'il le faut ; sinon plusieurs pages, à l'aise. */
  var crans = tiroir ? [[19, 48], [18, 44], [17, 40]] : [[17, 40], [16, 36], [16, 32], [15, 29]], k = 0;
  function essai(cran) {
    var repere = null;
    e.style.setProperty('--h', cran[1] + 'px');
    volet.police = cran[0];
    var g = parties.map(function (p) {
      var t = lignePartie(p, ouverte);
      if (p !== ouverte) return { tete: null, items: [t] };
      return { tete: t, uneFois: true, items: p.chapitres.map(function (c) { var l = ligneChapitre(c); if (c === cur.c || !repere) repere = l; return l; }) };
    });
    volet.couler(g, repere);
    return volet.pages.length;
  }
  while (essai(crans[k]) > 1 && k < crans.length - 1) k++;
  if (volet.pages.length > 1) essai(crans[1]);
  $('volet').classList.toggle('en-pages', volet.pages.length > 1);
}
function situer(force) {
  /* Après chaque page : le repère au bord, et le volet s'il est là. */
  var a = avance(), part = (100 * (cur.part || 0)).toFixed(1) + '%';
  $('rail').firstChild.style.height = (100 * a).toFixed(2) + '%';
  $('languette').style.top = 'calc((100% - 64px) * ' + a.toFixed(4) + ')';
  $('v-page').textContent = numero(cur.c, cur.v) || cur.c.nomCourt;
  $('v-part').textContent = enPourcent(a);
  $('v-jauge').style.width = (100 * a).toFixed(1) + '%';
  dessinerVolet(force);
  if (!dessinVolet) return;
  poserNumeros(volet);
  volet.pages.forEach(function (q) { tous('.v-ch.ici .jauge i', q).forEach(function (i) { i.style.width = part; }); });
}
function voirCouverture() {
  /* Depuis le volet : Retour ramène à la page. */
  retour = 1;
  if (tiroir) {
    fermerTiroir();
    try { history.replaceState({ e: 'couverture', n: pas, s: 1 }, ''); } catch (e) {}
  } else poser('couverture');
  montrer('couverture', true);
}

/* ================= Les écrans ================= */
/* L'historique : couverture, livre, puis sommaire, musiques… par-dessus, et la couverture encore si l'on y vient du sommaire. */
/* `pas` : à combien de pas on est de la première couverture ; `retour` : sur la couverture, combien de pas ramènent au livre. */
var ecran = 'couverture', pas = 0, retour = 0, quandEcran = 0, DESSUS = /^(sommaire|musiques|pause|grand)$/;
var enRoute = false, file = [], tRoute = 0;
function poser(e) {
  /* Un pas en arrière n'est pas immédiat : la trace suivante attend qu'il soit fait. */
  if (enRoute) { file.push(e); return true; }
  try { history.pushState({ e: e, n: pas + 1, s: retour }, ''); pas++; return true; } catch (x) { return false; }
}
function reculer(n) {
  if (enRoute) { file.push(n); return; }
  if (pas < n) return;
  try { history.go(-n); enRoute = true; clearTimeout(tRoute); tRoute = setTimeout(arrive, 700); } catch (x) {}
}
function arrive() {
  clearTimeout(tRoute);
  enRoute = false;
  while (file.length && !enRoute) { var f = file.shift(); if (typeof f === 'number') reculer(f); else poser(f); }
}
function montrer(nom, sansTrace) {
  if (nom === ecran) return;
  var avant = ecran;
  quandEcran = Date.now();
  ecran = nom;
  corps.setAttribute('data-ecran', nom);
  if (!sansTrace) {
    if (nom === 'couverture') {
      if (avant === 'livre') reculer(1);
      else { retour = 2; poser(nom); }
    } else if (nom === 'livre' && DESSUS.test(avant)) reculer(1);
    else if (nom === 'livre' && retour) { var n = retour; retour = 0; reculer(n); }
    else if (DESSUS.test(avant)) { try { history.replaceState({ e: nom, n: pas }, ''); } catch (e) {} }
    else poser(nom);
  }
  if (nom !== 'livre') fermerTiroir();
  if (nom === 'livre') { poserVolet(); if (M.signe !== signeActuel()) refaire(); setTimeout(ecrireAdresse, 350); }
  if (nom === 'couverture') { preparerCouverture(); if (son.etat === 'charge') arreterMusique(); else mettreEnPause(); }
  if (nom === 'sommaire') { dessinerSommaire(); }
  if (nom === 'musiques') { dessinerMusiques(); }
}
function signeActuel() { var m = M, s; mesurer(); s = M.signe; M = m; return s; }
window.addEventListener('popstate', function (ev) {
  if (!ev.state && !pas) return;                       /* aucune trace n'a pu être posée : rien à suivre */
  var s = ev.state || {}, e = s.e || (DESSUS.test(ecran) ? 'livre' : 'couverture');
  pas = s.n || 0;
  if (enRoute) { arrive(); return; }                   /* c'est nous qui reculions : l'écran est déjà le bon */
  retour = ouvert && s.s || 0;
  if (tiroir) { fermerTiroir(); return; }
  if (carte) { fermerCarte(); return; }
  if (!ouvert) e = 'couverture';
  else if (!/^(couverture|livre|sommaire|musiques)$/.test(e)) e = 'livre';
  montrer(e, true);
  quandEcran = 0;                                      /* aucun doigt sur la page : le prochain appui compte tout de suite */
});
function ouvrir(nom) { montrer(nom); }

var ouvert = false;
function commencer(r) {
  ouvert = true;
  poserVolet();
  /* La mise en pages se fait écran caché, puis on montre. */
  mesurer();
  var c = r ? r.c : chapitres[0];
  ancre = r ? r.a : { b: 0, k: 0 };
  disposer(c);
  aller(c, Math.floor(pageDe(c, ancre) / M.nb), false);
  montrer('livre');
  if (!r) noter(); else sauver();
  afficher(); compter();
}
function cacherAide() {
  /* La toute petite aide du premier jour s'en va dès la première page tournée. */
  etat.aide = 1;
}
function ouReprendre() {
  var r = retrouver(etat.p);
  if (r && r.a.f) r = chapitres[r.c.i + 1] ? { c: chapitres[r.c.i + 1], a: { b: 0, k: 0 } } : r;
  return r;
}
function enPourcent(v) { return dis('pourcent', { n: Math.max(1, Math.round(v * 100)) }); }
function preparerCouverture() {
  var r = ouReprendre(), debut = !r || (!r.c.i && !r.a.b && !r.a.k && !r.a.f);
  $('cv-attente').hidden = true;
  corps.classList.toggle('entame', !debut);
  $('b-commencer').hidden = !debut;
  $('b-reprendre').hidden = $('b-debut').hidden = debut;
  if (!debut) {
    var v = etat.vus[r.c.id] || 0, deb = !r.a.f && !r.a.b && !r.a.k;
    $('ou-tu-en-es').textContent = r.a.f ? dis('livreFini') : r.c.nomCourt + (deb || v >= 1 ? '' : dis('partLue', { p: enPourcent(v) }));
  }
}
function ouvrirLivre(debut) {
  /* Le doigt qui vient d'arriver sur la couverture ne doit pas appuyer aussi sur son bouton. */
  if (Date.now() - quandEcran > 350) commencer(debut ? null : ouReprendre());
}
$('b-commencer').addEventListener('click', function () { ouvrirLivre(true); });
$('b-debut').addEventListener('click', function () { ouvrirLivre(true); });
$('b-reprendre').addEventListener('click', function () { ouvrirLivre(false); });
function depuisCouverture() { ouvrirLivre($('b-reprendre').hidden); }

function faireUnePause() {
  var r = ouReprendre();
  $('pause-titre').textContent = dis(MEMOIRE ? 'placeGardee' : 'aTantot');
  $('pause-ou').textContent = r && !r.a.f ? dis('pauseOu', { t: r.c.nomCourt }) : '';
  $('pause-conseil').textContent = dis(MEMOIRE ? 'pauseFerme' : 'pausePas');
  arreterMusique();
  montrer('pause');
  serrerEcran($('pause').firstElementChild, $('pause'));
}
function serrerEcran(e, dans) {
  var t = 21;
  e.style.fontSize = '';
  while (t > 12 && e.offsetHeight > dans.clientHeight) { t--; e.style.fontSize = t + 'px'; }
}
$('b-revenir').addEventListener('click', function () {
  var r = ouReprendre();
  montrer('livre');
  if (r && r.c !== cur.c) { aller(r.c, 0, false); noter(); afficher(); }
});

/* ================= Listes en pages : le sommaire et les musiques ================= */
function Liste(id, corpsId) {
  this.el = $(id); this.corps = $(corpsId); this.p = 0; this.pages = [];
  var moi = this;
  this.el.querySelector('[data-av]').addEventListener('click', function () { moi.voir(moi.p - 1); });
  this.el.querySelector('[data-ap]').addEventListener('click', function () { moi.voir(moi.p + 1); });
  gestes(this.corps, function (s, cote) { if (!moi.glisse || !moi.glisse(s, cote)) moi.voir(moi.p + s); }, null);
}
/* groupes : [{tete: élément ou null, items: [éléments]}] ; un groupe reste entier s'il peut tenir seul. */
Liste.prototype.couler = function (groupes, repere) {
  var L = this.corps.clientWidth, H = this.corps.clientHeight, nb = L >= 1180 ? 3 : L >= 720 ? 2 : (L >= 600 && H < 400 ? 2 : 1), ec = 22;
  if (this.police) nb = L >= 480 && H < 400 ? 2 : 1;
  var police = this.police || borne(Math.round(TAILLES[etat.t] * 0.92), 18, H < 330 ? 21 : 25);
  var large = Math.min(560, Math.floor((L - (nb - 1) * ec) / nb)), moi = this;
  this.corps.style.fontSize = police + 'px';
  this.corps.textContent = '';
  this.nb = nb;
  var banc = cree('div', 'colonne'), colonnes = [], col = null, reste = 0;
  banc.style.width = large + 'px'; banc.style.visibility = 'hidden';
  this.corps.appendChild(banc);
  function nouvelle() { col = []; colonnes.push(col); reste = H; }
  function mettre(e, h) { col.push(e); reste -= h; }
  groupes.forEach(function (g) {
    var ht = 0, hs, tout;
    if (g.tete) { banc.appendChild(g.tete); ht = g.tete.getBoundingClientRect().height; }
    hs = g.items.map(function (e) {
      banc.appendChild(e);
      var h = e.getBoundingClientRect().height, t = 1;
      while (h > H - ht && t > 0.55) { t -= 0.07; e.style.fontSize = t + 'em'; h = e.getBoundingClientRect().height; }
      return h;
    });
    tout = ht + hs.reduce(function (a, b) { return a + b; }, 0);
    if (!col || (tout > reste && (tout <= H || reste < ht + hs[0] || reste < H * 0.4))) nouvelle();
    if (g.tete) mettre(g.tete, ht);
    g.items.forEach(function (e, i) {
      if (hs[i] > reste) {
        nouvelle();
        if (g.tete && !g.uneFois) { var s = g.tete.cloneNode(true); s.classList.add('suite'); mettre(s, ht); }
      }
      mettre(e, hs[i]);
    });
  });
  this.corps.textContent = '';
  this.pages = [];
  for (var i = 0; i < colonnes.length; i += nb) {
    var page = cree('div'), total = nb * large + (nb - 1) * ec;
    for (var j = 0; j < nb && colonnes[i + j]; j++) {
      var d = cree('div', 'colonne');
      d.style.width = large + 'px';
      d.style.left = Math.floor((L - total) / 2 + j * (large + ec)) + 'px';
      colonnes[i + j].forEach(function (e) { d.appendChild(e); });
      page.appendChild(d);
    }
    this.pages.push(page);
  }
  var ou = 0;
  this.pages.forEach(function (p, k) { if (repere && p.contains(repere)) ou = k; });
  this.p = -1;
  moi.voir(ou);
};
Liste.prototype.voir = function (p) {
  p = borne(p, 0, this.pages.length - 1);
  if (p !== this.p) { this.corps.textContent = ''; this.corps.appendChild(this.pages[p]); this.p = p; }
  this.el.querySelector('[data-num]').textContent = this.pages.length > 1 ? dis('pageSur', { p: p + 1, n: this.pages.length }) : '';
  this.el.querySelector('[data-av]').disabled = p <= 0;
  this.el.querySelector('[data-ap]').disabled = p >= this.pages.length - 1;
};
var sommaire = new Liste('sommaire', 'som-corps'), listeMus = new Liste('musiques', 'mus-corps');
volet = new Liste('volet', 'v-corps');
/* Glisser vers la gauche repousse le tiroir ; vers le haut ou le bas, on voit la suite de la liste. */
volet.glisse = function (s, cote) { if (cote && s > 0 && tiroir) basculerVolet(); return cote; };
$('v-couv').firstChild.src = $('couverture').querySelector('img').src;
$('v-couv').addEventListener('click', voirCouverture);
$('v-fermer').addEventListener('click', basculerVolet);
$('languette').addEventListener('click', basculerVolet);
$('voile').addEventListener('click', function () { if (tiroir && Date.now() - tiroir.quand > 350) basculerVolet(); });
[$('titre-courant'), $('reste')].forEach(function (e) { e.addEventListener('click', function () { if (!corps.classList.contains('v-fixe')) basculerVolet(); }); });

/* Où rouvrir un chapitre commencé, ou qu'on relit ; null : au début. */
function placeDans(c) {
  var r = etat.places[c.id] ? retrouver(etat.places[c.id]) : null, part;
  if (!r || r.c !== c || r.a.f) return null;
  part = (c.debuts[r.a.b] + r.a.k) / c.total;
  return part <= 0 || (etat.vus[c.id] >= 1 && part > 0.85) ? null : r.a;
}
function dessinerSommaire() {
  var repere = null;
  var groupes = parties.map(function (p) {
    var lus = p.chapitres.filter(function (c) { return etat.vus[c.id] >= 1; }).length, n = p.chapitres.length;
    var t = null;
    if (p.nom) {
      t = cree('h2', 't-partie', nomPartie(p));
      if (n > 1) t.appendChild(cree('small', '', lus === n ? dis('toutLu') : lus ? disN('lus', lus, { k: lus, n: n }) : dis('nChapitres', { n: n })));
    }
    return {
      tete: t, items: p.chapitres.map(function (c) {
        var o = pointChapitre(c), v = o.part, la = o.la, lu = o.lu, d = cree('div', 'item');
        var b = cree('button', 'ligne' + (lu ? ' lu' : v ? ' encours' : '') + (la ? ' ici' : '')), tx = cree('span', 't', o.nom), s;
        if (o.cache) b.setAttribute('aria-label', nomDit(c, o));
        b.type = 'button';
        b.setAttribute('data-ch', c.i);
        b.appendChild(cree('span', 'coche', lu || !c.num ? '' : String(c.num)));
        s = la ? dis(lu ? 'iciLu' : 'iciPart', { p: enPourcent(v) }) : lu ? dis(placeDans(c) ? 'relu' : 'lu') : v ? dis('commence', { p: enPourcent(v) }) : '';
        if (s) tx.appendChild(cree('span', 's', s));
        if (v && !lu) { var j = cree('span', 'jauge'), i = cree('i'); i.style.width = Math.max(1, Math.round(v * 100)) + '%'; j.appendChild(i); tx.appendChild(j); }
        if (la) { b.setAttribute('aria-current', 'true'); repere = d; }
        b.appendChild(tx); b.appendChild(numeroDe(c));
        b.addEventListener('click', function () { versChapitre(c); });
        d.appendChild(b);
        return d;
      })
    };
  });
  /* La couverture d'abord, avec sa vignette : on y va voir l'image, la place dans le livre ne bouge pas. */
  var dc = cree('div', 'item'), bc = cree('button', 'ligne'), ic = cree('img', 'vignette');
  bc.type = 'button'; bc.setAttribute('data-couverture', '');
  ic.src = $('couverture').querySelector('img').src; ic.alt = '';
  bc.appendChild(ic); bc.appendChild(cree('span', 't', dis('laCouverture')));
  bc.addEventListener('click', function () { montrer('couverture'); });
  dc.appendChild(bc);
  groupes.unshift({ tete: null, items: [dc] });
  sommaire.couler(groupes, repere);
}
/* Le petit lecteur : un rond lecture ou pause, le titre, une barre qui avance, le temps. */
function duree(s) { s = Math.max(0, Math.floor(s || 0)); return Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); }
function remplirEcoute(p, m, liste, titre) {
  titre = titre || m.titre;
  titre = titre.charAt(0).toUpperCase() + titre.slice(1);
  var l = cree('span', 'lecteur'), d = cree('span', 'dr'), bas = cree('span', 'l-bas');
  l.setAttribute('role', 'group');
  l.setAttribute('aria-label', dis('musiqueDe', { t: titre }));
  l.setAttribute('data-ecoute', m.id);
  l.appendChild(rond(function () { basculer(m.id); }));
  d.appendChild(cree('span', 'l-titre', titre));
  bas.appendChild(piste(function () { return m.id; }));
  bas.appendChild(cree('span', 'temps'));
  d.appendChild(bas);
  l.appendChild(d);
  l.addEventListener('click', function (e) { if (!e.target.closest('button,.piste')) basculer(m.id); });
  p.appendChild(l);
  if (m.phrase) p.appendChild(cree('span', 'phrase', m.phrase));
  habiller(l);
}
function rond(faire) {
  var b = cree('button', 'rond');
  b.type = 'button';
  b.appendChild(cree('i'));
  b.addEventListener('click', faire);
  return b;
}
function piste(id) {
  /* La barre : on la touche, ou on la fait glisser, pour aller plus loin dans le morceau. */
  var e = cree('span', 'piste'), tenue = false;
  e.appendChild(cree('i')); e.appendChild(cree('u'));
  e.tabIndex = 0;
  e.setAttribute('role', 'slider');
  e.setAttribute('aria-label', dis('avancer'));
  e.setAttribute('aria-valuemin', '0');
  function part(ev) { var r = e.getBoundingClientRect(); return borne((ev.clientX - r.left) / Math.max(1, r.width), 0, 1); }
  e.addEventListener('pointerdown', function (ev) {
    ev.stopPropagation();
    if (ev.button || !ev.isPrimary) return;
    tenue = true; e._tenue = part(ev);
    try { e.setPointerCapture(ev.pointerId); } catch (x) {}
    peindre(e, e._tenue);
  });
  e.addEventListener('pointermove', function (ev) { if (tenue) { e._tenue = part(ev); peindre(e, e._tenue); } });
  e.addEventListener('pointerup', function (ev) {
    if (!tenue) return;
    tenue = false; e._tenue = null;
    ev.stopPropagation();
    allerA(id(), part(ev));
  });
  e.addEventListener('pointercancel', function () { tenue = false; e._tenue = null; avancer(); });
  e.addEventListener('click', function (ev) { ev.stopPropagation(); });
  e.addEventListener('keydown', function (ev) {
    var d = /^(ArrowRight|ArrowUp)$/.test(ev.key) ? 5 : /^(ArrowLeft|ArrowDown)$/.test(ev.key) ? -5 : 0, t = dureeDe(id());
    if (!d) return;
    ev.preventDefault(); ev.stopPropagation();
    allerA(id(), borne((son.id === id() ? position() : 0) + d, 0, t) / t);
  });
  return e;
}
function peindre(e, part) {
  var x = (100 * part).toFixed(2) + '%';
  e.firstChild.style.width = x; e.lastChild.style.left = x;
}
function dureeDe(id) { return son.id === id && son.duree || (nomsMus[id] || {}).secondes || 1; }
function montrerTemps(l, id) {
  var ici = son.id === id, t = dureeDe(id), p = ici ? position() : 0, e = l.querySelector('.piste'), q = l.querySelector('.temps');
  if (e._tenue != null) p = e._tenue * t; else peindre(e, p / t);
  if (q) q.textContent = duree(p) + ' / ' + duree(t);
  e.setAttribute('aria-valuemax', Math.round(t));
  e.setAttribute('aria-valuenow', Math.round(p));
  e.setAttribute('aria-valuetext', dis('tempsSur', { a: duree(p), b: duree(t) }));
}
function habiller(l) {
  var id = l.getAttribute('data-ecoute') || son.id, ici = son.id === id, titre = (nomsMus[id] || {}).titre || '';
  l.classList.toggle('joue', ici && son.etat === 'joue');
  l.classList.toggle('charge', ici && son.etat === 'charge');
  l.querySelector('.rond').setAttribute('aria-label', dis(ici && son.etat !== 'pause' ? 'mPause' : ici ? 'mReprendre' : 'mEcouter', { t: titre }));
  if (id) montrerTemps(l, id);
}
function dessinerMusiques() {
  function groupe(titre, mot, p) {
    var t = cree('h2', 't-partie', titre);
    if (mot) t.appendChild(cree('small', '', mot));
    return { tete: t, uneFois: true, items: (D.musiques || []).filter(function (m) { return !!m.p === p; }).map(function (m) { var d = cree('div', 'm-item'); remplirEcoute(d, m, true); return d; }) };
  }
  listeMus.couler([groupe(dis('musiquesJeu'), dis('musiquesTouche'), false), groupe((D.groupe || [])[0], (D.groupe || [])[1], true)].filter(function (g) { return g.items.length; }), null);
}
$('b-sommaire').addEventListener('click', function () { ouvrir('sommaire'); });
$('b-sommaire2').addEventListener('click', function () { ouvrir('sommaire'); });
$('b-musiques').addEventListener('click', function () { ouvrir('musiques'); });
$('b-musiques').hidden = !(D.musiques || []).length;
tous('[data-retour]').forEach(function (b) { b.addEventListener('click', function () { montrer('livre'); }); });

/* ================= Les musiques : jamais sans qu'on l'ait demandé ================= */
/* Le son passe par Web Audio, et non par un élément audio : certaines applis ouvrent leur propre lecteur, en plein
   écran, dès qu'un élément audio joue. Cet élément ne sert que de secours. Un seul morceau décodé à la fois. */
var contexte = null, petits = tous('[data-son]').map(function (e) {
  var b = rond(function () { if (son.id) basculer(son.id); });
  e.insertBefore(b, e.firstChild);
  e.lastElementChild.appendChild(piste(function () { return son.id; }));
  return e;
});
function ouvrirContexte() {
  /* À appeler pendant le toucher : sinon le téléphone refuse le son. */
  var C = window.AudioContext || window.webkitAudioContext;
  if (!C) return null;
  try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) {}      /* iPhone en silencieux */
  try {
    if (!contexte || contexte.state === 'closed') {
      contexte = new C();
      contexte.onstatechange = function () {
        /* Un appel, une autre appli : le téléphone coupe le son, on se met en pause pour reprendre au même endroit. */
        if (contexte.state === 'running') son.parti = true;
        else if (son.parti && son.etat === 'joue') mettreEnPause();
      };
    }
    var p = contexte.resume(), s = contexte.createBufferSource();
    if (p && p.catch) p.catch(function () {});
    s.buffer = contexte.createBuffer(1, 1, 22050); s.connect(contexte.destination); s.start(0);
    return contexte;
  } catch (e) { return null; }
}
function moteurWeb(ctx, tampon) {
  var m = { web: true, duree: tampon.duration, pos: 0, joue: false }, src = null, gain = null, t0 = 0;
  function couper() {
    var s = src, g = gain, t = ctx.currentTime;
    src = null; m.joue = false;
    s.onended = function () { s.disconnect(); g.disconnect(); };
    try { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 0.06); s.stop(t + 0.08); }
    catch (e) { try { s.stop(); } catch (x) {} }
  }
  m.position = function () { return m.joue ? Math.min(m.duree, m.pos + Math.max(0, ctx.currentTime - t0)) : m.pos; };
  m.jouer = function () {
    if (m.joue || !tampon) return;
    if (m.pos > m.duree - 0.15) m.pos = 0;
    var s = src = ctx.createBufferSource();
    gain = ctx.createGain();
    s.buffer = tampon; s.connect(gain); gain.connect(ctx.destination);
    t0 = ctx.currentTime;
    gain.gain.setValueAtTime(0, t0); gain.gain.linearRampToValueAtTime(1, t0 + 0.05);
    s.onended = function () { if (src === s) { src = null; m.joue = false; m.pos = 0; if (m.fin) m.fin(); } };
    s.start(0, m.pos);
    m.joue = true;
  };
  m.pause = function () { if (m.joue) { m.pos = m.position(); couper(); } };
  m.aller = function (p) { var j = m.joue; if (j) couper(); m.pos = borne(p, 0, m.duree); if (j) m.jouer(); };
  m.fermer = function () { if (m.joue) couper(); tampon = null; };
  return m;
}
function moteurSecours(octets, rate) {
  /* octets : le morceau, ou son adresse */
  var a = new Audio(), url = typeof octets === 'string' ? octets : URL.createObjectURL(new Blob([octets], { type: 'audio/mpeg' })), m = { duree: 0, joue: false }, voulu = 0;
  a.setAttribute('playsinline', '');
  a.addEventListener('loadedmetadata', function () { if (isFinite(a.duration)) { m.duree = a.duration; if (son.m === m) son.duree = a.duration; } if (voulu) a.currentTime = voulu; });
  a.addEventListener('ended', function () { m.joue = false; a.currentTime = 0; if (m.fin) m.fin(); });
  a.addEventListener('error', function () { if (url) rate(); });
  a.src = url;
  m.position = function () { return a.readyState ? a.currentTime : voulu; };
  m.jouer = function () { m.joue = true; var p = a.play(); if (p && p.catch) p.catch(function (e) { if (e && e.name !== 'AbortError') rate(); }); };
  m.pause = function () { m.joue = false; a.pause(); };
  m.aller = function (p) { voulu = p; if (a.readyState) a.currentTime = p; };
  m.fermer = function () { var u = url; url = null; a.pause(); a.removeAttribute('src'); try { a.load(); } catch (e) {} if (/^blob:/.test(u)) URL.revokeObjectURL(u); };
  return m;
}
function octetsDe(id) {
  /* Le MP3 n'est lu qu'ici, au moment de l'écouter : dans la page, ou dans son fichier (alors une promesse). */
  var s = $('mp3-' + id), src = (nomsMus[id] || {}).src;
  if (!s && src && window.fetch) return fetch(src).then(function (r) { if (!r.ok) throw r; return r.arrayBuffer(); }).then(function (o) { return new Uint8Array(o); });
  if (!s) return src || null;
  var b = atob(s.textContent.replace(/\s+/g, '')), n = b.length, u = new Uint8Array(n), i;
  for (i = 0; i < n; i++) u[i] = b.charCodeAt(i);
  return u;
}
function position() { return son.m ? son.m.position() : (son.part || 0) * (son.duree || 0); }
function lancer(id, part) {
  arreterMusique();
  var ctx = ouvrirContexte(), moi = son = { id: id, etat: 'charge', part: part || 0, duree: (nomsMus[id] || {}).secondes || 0 }, u = octetsDe(id), loin = false;
  function rate() { if (son === moi) { arreterMusique(); mot(dis(loin ? 'musReseau' : 'musRate')); } }
  function pret(m) {
    if (son !== moi) { m.fermer(); return; }
    moi.m = m;
    if (m.duree) moi.duree = m.duree;
    m.fin = function () { if (son === moi) arreterMusique(); };           /* fini : la barre revient au début */
    if (moi.part) m.aller(moi.part * moi.duree);
    if (moi.etat === 'charge') { moi.etat = 'joue'; m.jouer(); }
    majMusique();
  }
  function secours() { if (son === moi && !(moi.m && !moi.m.web)) { if (moi.m) { moi.part = position() / (moi.duree || 1); moi.m.fermer(); } moi.etat = 'charge'; pret(moteurSecours(u, rate)); } }
  function lire(o) {
    if (son !== moi) return;
    u = o;
    if (!u) { arreterMusique(); mot(dis(doc.readyState === 'loading' ? 'musArrive' : 'musManque')); return; }
    if (!ctx || typeof u === 'string') { secours(); return; }
    decoder();
  }
  majMusique();
  if (u && u.then) u.then(lire, function () { loin = true; lire((nomsMus[id] || {}).src); });
  else lire(u);
  function decoder() {
    moi.parti = ctx.state === 'running';
    try {
      var fait = false, p = ctx.decodeAudioData(u.slice(0).buffer, function (t) { if (!fait) { fait = true; pret(moteurWeb(ctx, t)); } }, function () { if (!fait) { fait = true; secours(); } });
      if (p && p.catch) p.catch(function () { if (!fait) { fait = true; secours(); } });
    } catch (e) { secours(); }
    setTimeout(function () { if (son === moi && moi.etat === 'joue' && moi.m.web && ctx.state !== 'running') secours(); }, 2500);
  }
}
function mettreEnPause() { if (son.m && son.etat === 'joue') { son.m.pause(); son.etat = 'pause'; majMusique(); } }
function basculer(id) {
  if (son.id !== id) lancer(id, 0);
  else if (son.etat === 'joue') mettreEnPause();
  else if (son.etat === 'pause') { if (son.m.web) ouvrirContexte(); son.etat = 'joue'; son.m.jouer(); majMusique(); }
  else arreterMusique();
}
function allerA(id, part) {
  if (!id) return;
  if (son.id !== id) lancer(id, part);
  else if (son.m) son.m.aller(part * son.duree);
  else son.part = part;
  avancer();
}
function arreterMusique() {
  if (!son.id) return;
  var m = son.m;
  son = { id: null, etat: '' };
  if (m) m.fermer();
  majMusique();
}
var suivis = [], tSon = 0;
function majMusique() {
  corps.classList.toggle('musique', !!son.id);
  suivis = [];
  function voir(l) { habiller(l); if (son.id && l.getAttribute('data-ecoute') === son.id) suivis.push(l); }
  chapitres.forEach(function (c) { tous('[data-ecoute]', c.el).forEach(voir); });
  listeMus.pages.forEach(function (p) { tous('[data-ecoute]', p).forEach(voir); });
  petits.forEach(function (e) { habiller(e); if (son.id) suivis.push(e); });
  clearInterval(tSon);
  if (son.etat === 'joue') tSon = setInterval(avancer, 200);
  if (ecran === 'livre' && ouvert) afficher();
}
function avancer() { suivis.forEach(function (l) { if (son.id && corps.contains(l)) montrerTemps(l, son.id); }); }
window.addEventListener('pagehide', arreterMusique);
doc.addEventListener('visibilitychange', function () { if (doc.hidden) { if (son.etat === 'charge') arreterMusique(); else mettreEnPause(); } });

/* ================= Les cartes : on touche un mot, on voit son image ================= */
var carte = null;
function marquer(c) {
  /* Le premier de chaque page a son pointillé ; les suivants restent nus, mais répondent aussi. */
  var vus = {};
  c.mots.forEach(function (s) {
    var r = s.getClientRects()[0], v = r ? Math.floor(pageDuRect(c, r) / M.nb) : -1, k = v + ' ' + s.getAttribute('data-c').split('.')[0];
    s._v = v;
    s.classList.toggle('m', !vus[k]);
    vus[k] = 1;
  });
}
function marques() { return cur.c.mots.filter(function (s) { return s._v === cur.v && s.classList.contains('m'); }); }
function motSous(x, y) {
  /* Autour d'un mot marqué, la place d'un pouce ; un mot nu répond aussi, sur toute la hauteur de sa ligne. */
  var mieux = null, loin = 1e9;
  cur.c.mots.forEach(function (s) {
    if (s._v !== cur.v) return;
    var m = s.classList.contains('m');
    Array.prototype.forEach.call(s.getClientRects(), function (r) {
      var mx = m ? Math.max(10, (44 - r.width) / 2) : 6, my = Math.max(5, (44 - r.height) / 2);
      if (x < r.left - mx || x > r.right + mx || y < r.top - my || y > r.bottom + my) return;
      var d = Math.max(0, r.left - x, x - r.right) + Math.max(0, r.top - y, y - r.bottom);
      if (d < loin) { loin = d; mieux = s; }
    });
  });
  return mieux;
}
function cartesDevant() {
  /* Les images des mots marqués de la page, demandées d'avance quand elles sont dans des fichiers. */
  if (!D.fichiers) return;
  marques().forEach(function (s) {
    var q = s.getAttribute('data-c').split('.'), v = D.cartes[q[0]].v[+q[1]], im = v && D.images[v[0]];
    if (im && !im.vue) { im.vue = new Image(); im.vue.src = im[0]; }
  });
}
function ouvrirCarte(s, sansTrace) {
  var q = s.getAttribute('data-c').split('.'), d = D.cartes[q[0]], v = d && d.v[+q[1]], im = v && D.images[v[0]];
  if (!v || carte) return;
  $('carte-nom').textContent = d.nom;
  $('carte-mot').textContent = v[1];
  var g = $('carte-image');
  if (im) { g.width = im[1]; g.height = im[2]; g.src = im[0]; }
  $('carte').querySelector('.fiche-image').hidden = !im;
  carte = { mot: s, quand: Date.now(), trace: false, im: im };
  if (!sansTrace) carte.trace = poser('carte');
  $('carte').hidden = false;
  livre.inert = true;
  poserCarte();
  etat.mots = 3; sauver(); afficher();
  try { $('carte-fermer').focus({ preventScroll: true }); } catch (e) {}
}
function poserCarte() {
  /* L'image d'abord grande, puis on serre ce qu'il faut : tout tient toujours dans l'écran. */
  var e = $('carte'), f = e.firstElementChild, st = getComputedStyle(e), g = $('carte-image'), i = carte.im;
  var L = e.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight), H = e.clientHeight - parseFloat(st.paddingTop) - parseFloat(st.paddingBottom);
  var cote = L > H * 1.25 && L >= 520, t = borne(TAILLES[etat.t], 18, H < 380 ? 22 : 30), bord = 36, r = i ? i[2] / i[1] : 1, mots = f.lastElementChild;
  f.classList.toggle('cote', cote);
  for (; ; t--) {
    f.style.fontSize = t + 'px';
    f.style.width = Math.min(L, cote ? 680 : 440) + 'px';
    var large = f.clientWidth - bord, l, h, nom = $('carte-nom'), u;
    if (i) tailleImage(g, 10);
    /* Un nom en un seul long mot se serre pour tenir en largeur. */
    nom.style.fontSize = '';
    for (u = parseFloat(getComputedStyle(nom).fontSize); nom.scrollWidth > nom.clientWidth && u > 14; ) nom.style.fontSize = --u + 'px';
    if (cote) {
      l = Math.min(large * 0.46, (H - bord) / r, 330);
      if (i) tailleImage(g, l, l);
      if (mots.offsetHeight <= H - bord || t <= 13) break;
    } else {
      h = H - bord - mots.offsetHeight - 4;
      l = Math.min(large, h / r, r > 0.8 ? 340 : 270);
      if (!i || h / r >= large || l * r >= Math.min(120, H * 0.27) || t <= 13) { if (i) tailleImage(g, Math.max(20, l), Math.max(20, l)); break; }
    }
  }
}
function refermer() {
  /* Le bouton Retour et l'appui font la même chose : on revient d'un pas dans l'historique. */
  if (!carte || Date.now() - carte.quand < 350) return;
  var t = carte.trace;
  fermerCarte();
  if (t) reculer(1);
}
function fermerCarte() {
  if (!carte) return;
  var s = carte.mot;
  carte = null;
  livre.inert = false;
  $('carte').hidden = true;
  if (s.hasAttribute('role')) try { s.focus({ preventScroll: true }); } catch (e) {}
}
$('carte').addEventListener('click', function (e) { e.stopPropagation(); refermer(); });

/* ================= Réglages ================= */
var tMot = 0;
function mot(t, duree) {
  var m = $('mot');
  m.textContent = t; m.classList.add('vu');
  clearTimeout(tMot); tMot = setTimeout(function () { m.classList.remove('vu'); }, duree || 1800);
}
function lettres(s) {
  var t = borne(etat.t + s, 0, TAILLES.length - 1);
  if (t === etat.t) return;
  etat.t = t;
  refaire(); sauver();
  mot(dis('lettres', { t: D.mots.tailles[t] }));
}
function nuit(oui) {
  etat.n = oui ? 1 : 0;
  racine.classList.toggle('nuit', !!oui);
  $('b-nuit').textContent = dis(oui ? 'jour' : 'nuit');
  $('b-nuit').setAttribute('aria-label', dis(oui ? 'versJour' : 'versNuit'));
  doc.querySelector('meta[name=theme-color]').content = oui ? '#191613' : '#faf4e4';
}
$('b-moins').addEventListener('click', function () { lettres(-1); });
$('b-plus').addEventListener('click', function () { lettres(1); });
$('b-nuit').addEventListener('click', function () { nuit(!etat.n); sauver(); });
$('b-avant').addEventListener('click', function () { tourner(-1); });
$('b-suite').addEventListener('click', function () { tourner(1); });

/* ================= Le doigt, la souris, le clavier ================= */
function zoome() { return window.visualViewport && window.visualViewport.scale > 1.05; }
function gestes(el, tourne, touche, suivre, appui) {
  var g = null, doigts = 0, tenir = 0;
  el.addEventListener('pointerdown', function (e) {
    doigts = e.isPrimary ? 1 : doigts + 1;
    if (doigts > 1) { if (g && g.glisse && suivre) suivre(null); g = null; return; }
    if (e.button) return;
    g = { id: e.pointerId, x: e.clientX, y: e.clientY, t: Date.now(), glisse: false, souris: e.pointerType === 'mouse', b: e.target.closest && e.target.closest('button,a,.lecteur') };
    clearTimeout(tenir);
    if (appui && !g.souris && !g.b) tenir = setTimeout(function () { if (g && !g.glisse && appui(g.x, g.y)) g = null; }, 420);
  });
  el.addEventListener('pointermove', function (e) {
    if (!g || e.pointerId !== g.id || g.souris || zoome()) return;
    var dx = e.clientX - g.x, dy = e.clientY - g.y;
    if (Math.abs(dx) + Math.abs(dy) > 12) clearTimeout(tenir);
    if (!g.glisse && Math.abs(dx) > 14 && Math.abs(dx) > Math.abs(dy)) { g.glisse = true; try { el.setPointerCapture(e.pointerId); } catch (x) {} }
    if (g.glisse && suivre) suivre(dx);
  });
  function fin(e, annule) {
    clearTimeout(tenir);
    if (!g || e.pointerId !== g.id) return;
    var h = g, dx = e.clientX - h.x, dy = e.clientY - h.y;
    g = null;
    if (annule || zoome() && Math.abs(dx) + Math.abs(dy) > 14) { if (h.glisse && suivre) suivre(null); return; }
    if (!h.souris) {
      if (h.glisse) { if (Math.abs(dx) > 34) tourne(dx < 0 ? 1 : -1, true); else if (suivre) suivre(null); if (h.b) avale(); return; }
      /* Un doigt qui veut faire défiler tourne la page aussi. */
      if (Math.abs(dy) > 46) { tourne(dy < 0 ? 1 : -1); if (h.b) avale(); return; }
    } else if (Math.abs(dx) + Math.abs(dy) > 8) return;
    if (h.b || !touche || Date.now() - h.t > 1600) return;
    touche(e.clientX, e.clientY);
  }
  el.addEventListener('pointerup', function (e) { fin(e, false); });
  el.addEventListener('pointercancel', function (e) { fin(e, true); });
}
function avale() {
  /* Le doigt a glissé sur un bouton : ce n'est pas un appui. */
  function non(e) { e.stopPropagation(); e.preventDefault(); }
  doc.addEventListener('click', non, true);
  setTimeout(function () { doc.removeEventListener('click', non, true); }, 60);
}
gestes(zone, function (s) { tourner(s); }, function (x, y) {
  var s = window.getSelection && String(window.getSelection()), m = motSous(x, y);
  if (m) { ouvrirCarte(m); return; }
  if (s) return;
  var r = zone.getBoundingClientRect();
  tourner(x < r.left + r.width * (M.nb === 2 ? 0.5 : 0.34) ? -1 : 1);
}, function (dx) {
  if (dx == null) { ranger(true); return; }
  var bout = (dx > 0 && !cur.c.i && !cur.v) || (dx < 0 && cur.c.i === chapitres.length - 1 && cur.v === cur.c.vues - 1);
  if (cur.v === 0 && dx > 0 && cur.c.i) disposer(chapitres[cur.c.i - 1]);
  if (cur.v === cur.c.vues - 1 && dx < 0 && chapitres[cur.c.i + 1]) disposer(chapitres[cur.c.i + 1]);
  ranger(false, bout ? dx / 4 : dx);
}, function (x, y) {
  /* Le doigt posé longtemps : le mot, marqué ou non. */
  var m = motSous(x, y);
  if (m) ouvrirCarte(m);
  return m;
});
if (window.visualViewport) window.visualViewport.addEventListener('resize', function () {
  racine.classList.toggle('loupe', !!zoome());          /* loupe ouverte : le doigt promène la loupe */
});
doc.addEventListener('keydown', function (e) {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (carte) {
    if (/^(Escape|Enter| |ArrowLeft|ArrowRight|ArrowUp|ArrowDown|PageUp|PageDown)$/.test(e.key)) { e.preventDefault(); refermer(); }
    return;
  }
  if (tiroir) {
    if (e.key === 'Escape') { e.preventDefault(); basculerVolet(); }
    else if (/^(ArrowDown|PageDown|ArrowUp|PageUp)$/.test(e.key)) { e.preventDefault(); volet.voir(volet.p + (/Down/.test(e.key) ? 1 : -1)); }
    return;
  }
  var m = e.target.closest && e.target.closest('[data-c][role]');
  if (m && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); ouvrirCarte(m); return; }
  var k = e.key, sens = /^(ArrowRight|PageDown|ArrowDown)$/.test(k) ? 1 : /^(ArrowLeft|PageUp|ArrowUp)$/.test(k) ? -1 : 0;
  if (k === ' ' && !(e.target.closest && e.target.closest('button,a'))) sens = e.shiftKey ? -1 : 1;
  if (k === 'Escape' && DESSUS.test(ecran)) { montrer('livre'); return; }
  if (k === 'Escape' && ecran === 'couverture' && retour) { try { history.back(); } catch (x) {} return; }
  if (!sens) return;
  if (ecran === 'livre') tourner(sens);
  else if (ecran === 'sommaire') sommaire.voir(sommaire.p + sens);
  else if (ecran === 'musiques') listeMus.voir(listeMus.p + sens);
  else if (ecran === 'couverture' && sens > 0) depuisCouverture();
  else return;
  e.preventDefault();
});
/* Un lecteur d'écran, ou « rechercher dans la page », peut pousser la fenêtre : on en fait une page tournée. */
fenetre.addEventListener('scroll', function () {
  var x = fenetre.scrollLeft;
  fenetre.scrollLeft = 0; fenetre.scrollTop = 0;
  if (Math.abs(x) < M.pas / 2) return;
  var v = cur.v + Math.round(x / M.vue);
  if (v >= 0 && v < cur.c.vues) { aller(cur.c, v, false); noter(); afficher(); }
});
[corps, racine].forEach(function (e) { e.addEventListener('scroll', function () { e.scrollTop = 0; e.scrollLeft = 0; }); });

var tTaille = 0;
function change() {
  clearTimeout(tTaille);
  tTaille = setTimeout(function () {
    if (ouvert) { poserVolet(); if (signeActuel() !== M.signe) refaire(); else afficher(); }
    if (tiroir) situer(true);
    if (ecran === 'sommaire') dessinerSommaire();
    if (ecran === 'musiques') dessinerMusiques();
    if (ecran === 'grand') poserVue(true);
    if (carte) poserCarte();
    if (ecran === 'pause') serrerEcran($('pause').firstElementChild, $('pause'));
  }, 90);
}
window.addEventListener('resize', change);
window.addEventListener('orientationchange', change);
if (window.ResizeObserver) new ResizeObserver(change).observe(zone);

/* ================= C'est parti ================= */
etat = charger();
nuit(etat.n);
try { history.replaceState({ e: 'couverture', n: 0 }, ''); } catch (e) {}
gestes($('couverture'), function (s) { if (s > 0) depuisCouverture(); }, null);
preparerCouverture();

/* Pour les contrôles automatiques. */
window.__livre = {
  D: D, dis: dis, mot: mot,
  chapitres: chapitres, tourner: tourner, lettres: lettres, allerChapitre: allerChapitre, montrer: montrer,
  traces: function () { return [pas, history.state && history.state.e]; }, sommaire: sommaire, listeMus: listeMus, son: function () { return { id: son.id, etat: son.etat, pos: position(), duree: son.duree, web: !!(son.m && son.m.web), contexte: contexte }; },
  carte: function () { return carte; }, ouvrirCarte: ouvrirCarte, fermerCarte: fermerCarte, basculerVolet: basculerVolet, volet: volet, tiroir: function () { return !!tiroir; }, numeros: numeros, CLE: CLE,
  toutCompter: function () { chapitres.forEach(function (c) { disposer(c); ranger(false); }); renumeroter(); return numeros(); },
  motSous: motSous, marques: marques,
  etat: function () { return { ch: cur.c.i, v: cur.v, vues: cur.c.vues, pages: cur.c.pages, nb: M.nb, M: M, ancre: ancre, ecran: ecran, memo: etat, memoire: MEMOIRE }; },
  aller: function (i, v) { disposer(chapitres[i]); aller(chapitres[i], v, false); noter(); afficher(); }
};
};
/* Un seul fichier : tout est déjà là. Sur le site, c'est depart.js qui appelle, une fois le texte arrivé. */
if (document.getElementById('donnees')) window.LIVRE(JSON.parse(document.getElementById('donnees').textContent));
