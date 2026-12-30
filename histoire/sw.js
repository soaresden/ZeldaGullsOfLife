/* Le livre se lit sans Internet, une fois gardé (depart.js le garde en entier).
   La page elle-même : le réseau d'abord, donc une nouvelle version arrive toute seule ; sans réseau, la dernière vue.
   Les fichiers du livre portent leur empreinte (?v=…) : gardés tels quels, l'ancienne version s'en va quand la nouvelle est là.
   Rien d'autre du site n'est touché. */
'use strict';
var BOITE = 'livre-mouette-1', ICI = self.registration.scope;

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (l) {
    return Promise.all(l.filter(function (n) { return /^livre-mouette-/.test(n) && n !== BOITE; }).map(function (n) { return caches.delete(n); }));
  }).then(function () { return self.clients.claim(); }));
});

function ranger(cle, reponse) {
  /* Garde une réponse entière, et retire les autres versions du même fichier. */
  if (!reponse || reponse.status !== 200 || reponse.type !== 'basic') return Promise.resolve();
  return caches.open(BOITE).then(function (b) {
    return b.put(cle, reponse).then(function () { return b.keys(new URL(cle).pathname === new URL(ICI).pathname ? ICI : cle, { ignoreSearch: true }); }).then(function (l) {
      return Promise.all(l.filter(function (r) { return r.url !== cle; }).map(function (r) { return b.delete(r); }));
    });
  }).catch(function () {});
}
function estPage(u) { return u.pathname === new URL(ICI).pathname || u.pathname === new URL('index.html', ICI).pathname; }

self.addEventListener('fetch', function (e) {
  var r = e.request, u;
  if (r.method !== 'GET' || r.url.indexOf(ICI) !== 0 || r.headers.has('range')) return;
  u = new URL(r.url);
  if (r.mode === 'navigate') {
    if (!estPage(u)) return;
    e.respondWith(new Promise(function (oui, non) {
      var fait = false, reseau = fetch(ICI, { cache: 'no-cache' });      /* redemande au site si elle a changé */
      function vieille(err) { caches.match(ICI).then(function (v) { if (fait) return; if (v) { fait = true; oui(v); } else if (err) non(err); }); }
      reseau.then(function (n) {
        if (n.status !== 200) return caches.match(ICI).then(function (v) { if (!fait) { fait = true; oui(v || n); } });      /* le site en panne */
        e.waitUntil(ranger(ICI, n.clone()));
        if (!fait) { fait = true; oui(n); }
      }, function (err) { vieille(err); });
      setTimeout(function () { if (!fait) vieille(null); }, 5000);       /* un réseau qui ne répond pas */
    }));
    return;
  }
  if (!u.searchParams.has('v') || r.credentials === 'omit') return;      /* omit : depart.js, qui range lui-même */
  e.respondWith(caches.match(r.url).then(function (v) {
    return v || fetch(r).then(function (n) {
      if (n.status === 200) e.waitUntil(ranger(r.url, n.clone()));
      return n;
    }, function (err) {
      return caches.match(r.url, { ignoreSearch: true }).then(function (a) { if (a) return a; throw err; });
    });
  }));
});
