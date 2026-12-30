/* Le départ du livre sur le site : la langue, la couverture, puis le texte de cette langue, et lui seul.
   LIVRE_SITE (dans la page) : l'ordre des langues, et l'empreinte de chaque fichier, pour qu'une nouvelle version arrive seule. */
(function () {
'use strict';
var S = window.LIVRE_SITE, doc = document, C = {"en": {"code": "en", "langue": "English", "titre": "The Ballad of the Seagull", "titreCourt": "The Seagull", "auteur": "a story by Soaresden", "altCouv": "Cover: a white seagull with a red flower on its head flies in front of the setting sun; on the beach, everyone in the story is smiling.", "avertit": "This story tells the whole game, right up to the very end.", "versJeu": "Play first? The game’s page", "choisirLangue": "Choose the language", "attente": "The book is opening…", "pasOuvert": "The book won’t open. Check your connection.", "reessayer": "Try again", "gardeCours": "Saving the book on this device: {p}%", "gardeFait": "Saved: it can be read without Internet"}, "fr": {"code": "fr", "langue": "Français", "titre": "La Ballade de la Mouette", "titreCourt": "La Mouette", "auteur": "une histoire de Soaresden", "altCouv": "Couverture : une mouette blanche, une fleur rouge sur la tête, vole devant le soleil couchant ; sur la plage, tous les personnages de l’histoire sourient.", "avertit": "Cette histoire raconte tout le jeu, jusqu’à la toute fin.", "versJeu": "Jouer d’abord ? La page du jeu", "choisirLangue": "Choisir la langue", "attente": "Le livre s’ouvre…", "pasOuvert": "Le livre n’arrive pas. Vérifie la connexion.", "reessayer": "Réessayer", "gardeCours": "Le livre se garde sur cet appareil : {p} %", "gardeFait": "Livre gardé : il se lit sans Internet"}, "pt": {"code": "pt-BR", "langue": "Português", "titre": "A Balada da Gaivota", "titreCourt": "A Gaivota", "auteur": "uma história de Soaresden", "altCouv": "Capa: uma gaivota branca, com uma flor vermelha na cabeça, voa diante do pôr do sol; na praia, todos os personagens da história sorriem.", "avertit": "Esta história conta o jogo inteiro, até o finalzinho.", "versJeu": "Quer jogar antes? A página do jogo", "choisirLangue": "Escolher o idioma", "attente": "O livro está abrindo…", "pasOuvert": "O livro não abriu. Confira a conexão.", "reessayer": "Tentar de novo", "gardeCours": "Guardando o livro neste aparelho: {p}%", "gardeFait": "Livro guardado: dá para ler sem Internet"}, "de": {"code": "de", "langue": "Deutsch", "titre": "Die Ballade der Möwe", "titreCourt": "Die Möwe", "auteur": "eine Geschichte von Soaresden", "altCouv": "Titelbild: Eine weiße Möwe mit einer roten Blume auf dem Kopf fliegt vor der untergehenden Sonne; am Strand lächeln alle Figuren der Geschichte.", "avertit": "Diese Geschichte erzählt das ganze Spiel, bis ganz zum Schluss.", "versJeu": "Lieber erst spielen? Zur Seite des Spiels", "choisirLangue": "Sprache wählen", "attente": "Das Buch geht auf …", "pasOuvert": "Das Buch lädt nicht. Prüfe deine Verbindung.", "reessayer": "Noch einmal", "gardeCours": "Das Buch wird auf diesem Gerät gespeichert: {p} %", "gardeFait": "Gespeichert: lesbar auch ohne Internet"}, "es": {"code": "es", "langue": "Español", "titre": "La Balada de la Gaviota", "titreCourt": "La Gaviota", "auteur": "una historia de Soaresden", "altCouv": "Portada: una gaviota blanca, con una flor roja en la cabeza, vuela ante el sol poniente; en la playa, todos los personajes de la historia sonríen.", "avertit": "Esta historia cuenta todo el juego, hasta el mismísimo final.", "versJeu": "¿Prefieres jugar antes? La página del juego", "choisirLangue": "Elegir el idioma", "attente": "El libro se abre…", "pasOuvert": "El libro no llega. Comprueba la conexión.", "reessayer": "Probar otra vez", "gardeCours": "Guardando el libro en este dispositivo: {p} %", "gardeFait": "Libro guardado: se puede leer sin Internet"}};
var dispo = S.ordre.filter(function (l) { return S.textes[l]; }), l = window.SB_LANG;
if (dispo.indexOf(l) < 0) l = dispo.indexOf('en') >= 0 ? 'en' : dispo[0];
var M = C[l], script = null;
function $(id) { return doc.getElementById(id); }
function tous(s) { return Array.prototype.slice.call(doc.querySelectorAll(s)); }
function poser(m) {
  /* data-t : le texte d'un élément (son dessin reste) ; data-ta : son nom pour les lecteurs d'écran. */
  tous('[data-t]').forEach(function (e) {
    var t = m[e.getAttribute('data-t')], n = e.firstChild;
    if (t == null) return;
    while (n && n.nodeType !== 3) n = n.nextSibling;
    if (n) n.data = t; else e.appendChild(doc.createTextNode(t));
  });
  tous('[data-ta]').forEach(function (e) { var t = m[e.getAttribute('data-ta')]; if (t != null) e.setAttribute('aria-label', t); });
}
doc.documentElement.lang = M.code;
doc.title = M.titre;
doc.querySelector('meta[name="apple-mobile-web-app-title"]').content = M.titreCourt;
$('manifeste').href = 'manifestes/' + l + '.webmanifest?v=' + S.manifestes[l];
$('cv-titre').textContent = M.titre + ', ' + M.auteur;
var couv = doc.querySelector('.cv-image img');
couv.alt = M.altCouv;
couv.src = 'images/couverture-' + l + '.png?v=' + S.couvertures[l];
poser(M);

/* Les langues, dans l'ordre du jeu ; le choix est le même que sur la page du jeu. */
function changer(x) {
  var garde = false, q = '';
  try { localStorage.setItem('sb.lang', x); garde = localStorage.getItem('sb.lang') === x; } catch (e) {}
  if (!garde) q = '?lang=' + x;
  if (location.search !== q) location.replace(location.pathname + q + location.hash); else location.reload();
}
if (dispo.length > 1) {
  dispo.forEach(function (x) {
    var b = doc.createElement('button'), d = doc.createElement('span');
    b.type = 'button'; b.title = C[x].langue; b.lang = C[x].code;
    b.setAttribute('aria-label', C[x].langue); b.setAttribute('aria-pressed', String(x === l));
    d.className = 'drapeau ' + x; b.appendChild(d);
    b.addEventListener('click', function () { if (x !== l) changer(x); });
    $('cv-langues').appendChild(b);
  });
  $('cv-langues').hidden = false;
}

function rate() {
  if (script) { script.onerror = null; script.parentNode.removeChild(script); script = null; }
  $('cv-attente').textContent = M.pasOuvert;
  $('cv-attente').classList.add('rate');
  $('b-reessayer').hidden = false;
}
function demander() {
  $('cv-attente').textContent = M.attente;
  $('cv-attente').classList.remove('rate');
  $('b-reessayer').hidden = true;
  script = doc.createElement('script');
  script.src = 'textes/' + l + '.js?v=' + S.textes[l];
  script.onerror = rate;
  doc.head.appendChild(script);
}
$('b-reessayer').addEventListener('click', demander);
window.LIVRE_TEXTE = function (t) {
  if (!window.LIVRE || window.__livre) return;
  var s = doc.createElement('style');
  s.textContent = t.css;
  doc.head.appendChild(s);
  $('source').innerHTML = t.corps;
  poser(t.donnees.mots);
  window.LIVRE(t.donnees);
  garder(t);
};
demander();

/* Lire sans Internet : la page garde d'elle-même tout le livre de sa langue (texte, images, musiques), un peu à la fois,
   et dit où elle en est sur la couverture ; sw.js sert ce qui est gardé. Ce qui manque reprend plus tard, ou à la prochaine ouverture. */
var BOITE = 'livre-mouette-1';                             /* la même que dans sw.js */
function garder(t) {
  var W = navigator.serviceWorker, ici = new URL('./', location.href).href, liste = [ici], total = 0, fait = 0, essais = 0, occupe = false, neuf = false;
  if (!W || !window.caches || !window.isSecureContext) return;
  function poids(a) { return /[/]musiques[/]/.test(a) ? 40 : 1; }
  function noter(a) { a = new URL(a, ici).href; if (liste.indexOf(a) < 0) liste.push(a); }
  tous('link[rel=stylesheet],link[rel=manifest]').forEach(function (e) { noter(e.href); });
  tous('script[src]').forEach(function (e) { noter(e.src); });
  noter(couv.src);
  (JSON.stringify(t).match(/(?:images|musiques)[/][^"'?\s\\]+[?]v=\w+/g) || []).sort(function (a, b) { return poids('/' + a) - poids('/' + b); }).forEach(noter);
  liste.forEach(function (a) { total += poids(a); });
  function dire() {
    var p = Math.floor(100 * fait / total), e = $('cv-garde');
    e.textContent = p < 100 ? M.gardeCours.replace('{p}', p) : M.gardeFait;
    e.hidden = false;
    if (p === 100 && neuf && doc.body.getAttribute('data-ecran') !== 'couverture') window.__livre.mot(M.gardeFait, 5000);
  }
  function lancer(attente) {
    if (occupe || fait === total && total) return;
    occupe = true;
    caches.open(BOITE).then(function (b) {
      return b.keys().then(function (l) {
        var la = {}, ou = {}, manque, vieux;
        l.forEach(function (r) { la[r.url] = 1; });
        liste.forEach(function (a) { ou[a.split('?')[0]] = a; });
        manque = liste.filter(function (a) { return !la[a]; });
        vieux = l.filter(function (r) { var a = ou[r.url.split('?')[0]]; return a && a !== r.url; });      /* les versions d'avant */
        fait = total; manque.forEach(function (a) { fait -= poids(a); });
        dire();
        function suivant() {
          var a = manque.shift();
          if (!a) return null;
          neuf = true;
          return fetch(a, { credentials: 'omit' }).then(function (n) { if (n.status !== 200) throw n; return b.put(a, n); }).then(function () { fait += poids(a); dire(); return suivant(); });
        }
        return new Promise(function (r) { setTimeout(r, manque.length && attente || 0); }).then(function () {
          return Promise.all([suivant(), suivant(), suivant(), suivant()]);
        }).then(function () { return Promise.all(vieux.map(function (r) { return b.delete(r); })); });
      });
    }).then(function () { occupe = false; }, function () {
      occupe = false;
      if (++essais < 6) setTimeout(function () { lancer(0); }, 20000);
    });
  }
  W.register('sw.js').catch(function () {});
  /* Demander au navigateur de ne pas jeter le livre quand la place manque (Firefox poserait la question : on ne la lui fait pas poser). */
  if (navigator.storage && navigator.storage.persist && !/Firefox/.test(navigator.userAgent)) navigator.storage.persist().catch(function () {});
  window.addEventListener('online', function () { lancer(0); });
  doc.addEventListener('visibilitychange', function () { if (!doc.hidden) lancer(0); });
  lancer(1500);                                            /* la première page d'abord */
}
})();
