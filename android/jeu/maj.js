/* Les mises à jour du jeu : au démarrage, l'appli demande à GitHub la dernière version publiée. S'il y en a une
   nouvelle, la pause la propose ; rien ne se fait sans un appui. On télécharge le patch (0,7 Mo), on l'applique
   sur la ROM de départ (base, premier.js), on vérifie le résultat, et on le garde. L'ancienne version reste là :
   on peut y revenir. L'appli elle-même ne change pas.
   Rangés à côté des sauvegardes : maj (le patch), majfiche (sa version, la somme du jeu obtenu, la version d'avant). */
'use strict';
let numero = '', nouvelle = null, fiche0 = null;            // la version jouée ; la dernière publiée ; la fiche de la mise à jour en place

const plusRecente = (a, b) => { const [x, y] = [a, b].map(v => v.split('.').map(Number)); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
const hexa = n => n.toString(16).padStart(8, '0');
/** Le patch qu'il faut : celui de tout le monde sur Oracle of Ages ; sinon, celui fait exprès pour cette ROM. */
const patchDe = rom => { const c = crc32(rom); return c === AGES ? 'gulls_of_life.bps' : 'gulls_of_life_depuis_' + hexa(c) + '.bps'; };

/** Au démarrage : la mise à jour gardée, si elle est plus récente que le jeu de l'appli ; sinon, le jeu de l'appli. */
async function mettreAJour(jeuDedans) {
  const r = await prendre('version.txt');
  numero = r ? new TextDecoder().decode(r).trim() : '';
  if (!numero) return jeuDedans;                            // (une appli faite pour un autre patch : pas de mise à jour)
  try {
    const f = JSON.parse(atob(boite.lire('majfiche') || '')), patch = relire('maj');
    if (patch && plusRecente(f.version, numero)) {
      const depart = [base, relire('rom')].find(o => o && crc32(o) === u32(patch, patch.length - 12)), rom = appliquerBps(depart, patch);
      fiche0 = f; numero = f.version;
      return rom;
    }
  } catch (e) { /* rien de gardé, ou abîmé : le jeu de l'appli */ }
  return jeuDedans;
}

/** Demander à GitHub. Pas de réseau, pas de réponse : on n'en parle pas. */
async function chercherMaj() {
  if (!numero) return;
  try {
    const r = await prendre('maj/derniere'), d = JSON.parse(new TextDecoder().decode(r)), v = d.tag_name.replace(/^v/, '');
    if (!/^\d+(\.\d+){1,2}$/.test(v) || !plusRecente(v, numero)) return;
    nouvelle = { version: v, etiquette: d.tag_name, patchs: d.assets.map(a => a.name) };
    montrerMaj();
    if (reglages.majvue === v) return;                      // (annoncée une fois ; ensuite, elle attend dans la pause)
    reglages.majvue = v; montrerReglages();
    dire(dit('Version ' + v + ' disponible', 'Version ' + v + ' is out'), dit('Voir', 'See'), () => { $('#mot').classList.remove('vu'); ouvrir(); page('maj'); });
  } catch (e) { /* une autre fois */ }
}

function montrerMaj() {
  $('#numero').textContent = numero ? 'Gulls of Life ' + numero + '. ' : '';
  $('#maj').hidden = !nouvelle;
  $('#majretour').hidden = !fiche0 || !fiche0.avant;      // (un seul pas en arrière)
  const v = $('#versions'); v.hidden = $('#maj').hidden && $('#majretour').hidden; v.classList.toggle('neuf', !!nouvelle);
  v.textContent = nouvelle ? dit('Passer à la ', 'Update to ') + nouvelle.version : dit('Changer de version', 'Change version');
  if (nouvelle) {
    const b = $('#majfaire'); b.disabled = false;
    b.textContent = dit('Passer à la version ', 'Update to version ') + nouvelle.version;
    deuxFois(b, dit('Partie enregistrée ? Appuie encore', 'Game saved? Tap again'), () => nouvelle.patchs.includes(patchDe(base)) ? installer(base) : demanderAges());
  }
  if (fiche0 && fiche0.avant) {
    $('#majretour').textContent = dit('Revenir à la version ', 'Go back to version ') + fiche0.avant;
    deuxFois($('#majretour'), dit('Tu perds ce que tu as joué depuis. Sûr ?', 'You lose what you played since. Sure?'), revenirAvant);
  }
}

/** La ROM de départ est un Gulls of Life déjà patché, et il n'y a pas de patch pour elle : il faut Oracle of Ages. */
function demanderAges() {
  const champ = $('#fichier');
  dire(dit('Choisis ta ROM d’Oracle of Ages (USA)', 'Choose your Oracle of Ages (USA) ROM'));
  champ.onchange = async () => {
    const roms = champ.files[0] ? await lesRoms(champ.files[0]).catch(() => []) : [], ages = roms.find(r => crc32(r) === AGES);
    champ.value = '';
    if (ages) installer(ages); else dire(dit('Ce n’est pas la bonne ROM', 'Not the right ROM'));
  };
  champ.click();
}

async function installer(depart) {
  const b = $('#majfaire');
  b.disabled = true; b.textContent = dit('Un instant…', 'One moment…');
  try {
    const patch = await prendre('maj/' + nouvelle.etiquette + '/' + patchDe(depart));
    if (!patch) throw new Error(dit('pas de réseau', 'no network'));
    const rom = appliquerBps(depart, patch);                // (vérifie le patch, la ROM et le résultat)
    garderAuto();
    // la nouvelle version part de la partie enregistrée dans le jeu, pas d'un vieil instant à elle
    boite.ecrire('auto-' + somme(rom), '');
    const vieux = boite.lire('maj') || '', fiche = { version: nouvelle.version, avant: numero, patchAvant: vieux && fiche0 ? { version: numero } : null };
    if (vieux && !boite.ecrire('majavant', vieux)) throw new Error(dit('pas assez de place', 'not enough room'));
    if (depart !== base && !boite.ecrire('rom', enTexte(depart))) throw new Error(dit('pas assez de place', 'not enough room'));
    if (!boite.ecrire('maj', enTexte(patch)) || !boite.ecrire('majfiche', btoa(JSON.stringify(fiche)))) throw new Error(dit('pas assez de place', 'not enough room'));
    location.reload();
  } catch (e) { montrerMaj(); dire(dit('La mise à jour n’a pas marché : ', 'The update did not work: ') + e.message); }
}

function revenirAvant() {
  const f = fiche0.patchAvant;
  garderAuto();
  if (f) boite.ecrire('maj', boite.lire('majavant') || '');
  boite.ecrire('majfiche', f ? btoa(JSON.stringify(f)) : '');
  if (!f) boite.ecrire('maj', '');
  location.reload();
}
