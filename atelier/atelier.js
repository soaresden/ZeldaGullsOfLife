/* L'atelier : on choisit la langue du jeu, la place des cœurs, on donne sa ROM d'Oracle of Ages (USA), et le jeu
   sort tout prêt. Tout se passe dans le navigateur : la ROM n'est envoyée nulle part.
   Les patchs : atelier/patchs/<langue>.bps, un par langue, à côté de l'anglais (tools/make_patchs.py). Une fois le
   patch appliqué, deux octets d'options (oracles-disasm/code/ages/balladeOptions.s) : les cœurs, la langue. */
'use strict';
const ATELIER = {
  fr: { nom: 'Français', patch: 'fr', option: 2, titre: 'Fabrique ton jeu', langue: 'La langue du jeu', coeurs: 'Les cœurs',
    haut: 'En haut', bas: 'En bas', rom: 'Ta ROM', donner: 'Donner ma ROM Oracle of Ages (USA)', aide: '.gbc ou .zip · elle ne quitte pas ton appareil',
    prendre: '▶ Prendre le jeu', attente: 'Un instant…', bonne: 'Bonne ROM !', changer: 'changer', pret: 'C’est prêt : ouvre-le dans un émulateur Game Boy Color.',
    mauvaise: 'Ce n’est pas la bonne ROM. Il faut Oracle of Ages, version américaine (USA).', vide: 'Pas de ROM Game Boy dans ce zip.',
    illisible: 'Ce fichier ne se lit pas.', panne: 'Le patch n’est pas arrivé. Vérifie ta connexion et réessaie.', fermer: 'Fermer', apercu: 'Aperçu du jeu' },
  en: { nom: 'English', patch: 'fr', option: 1, titre: 'Build your game', langue: 'Game language', coeurs: 'The hearts',
    haut: 'At the top', bas: 'At the bottom', rom: 'Your ROM', donner: 'Give my Oracle of Ages (USA) ROM', aide: '.gbc or .zip · it never leaves your device',
    prendre: '▶ Get the game', attente: 'One moment…', bonne: 'Right ROM!', changer: 'change', pret: 'Ready: open it in any Game Boy Color emulator.',
    mauvaise: 'This is not the right ROM. It has to be Oracle of Ages, American version (USA).', vide: 'There is no Game Boy ROM in this zip.',
    illisible: 'This file cannot be read.', panne: 'The patch did not arrive. Check your connection and try again.', fermer: 'Close', apercu: 'Preview of the game' },
  es: { nom: 'Español', patch: 'es', option: 2, titre: 'Crea tu juego', langue: 'El idioma del juego', coeurs: 'Los corazones',
    haut: 'Arriba', bas: 'Abajo', rom: 'Tu ROM', donner: 'Dar mi ROM de Oracle of Ages (USA)', aide: '.gbc o .zip · no sale de tu dispositivo',
    prendre: '▶ Descargar el juego', attente: 'Un momento…', bonne: '¡ROM correcta!', changer: 'cambiar', pret: 'Listo: ábrelo en un emulador de Game Boy Color.',
    mauvaise: 'No es la ROM correcta. Tiene que ser Oracle of Ages, versión americana (USA).', vide: 'No hay ninguna ROM de Game Boy en este zip.',
    illisible: 'Este archivo no se puede leer.', panne: 'El parche no ha llegado. Revisa tu conexión e inténtalo de nuevo.', fermer: 'Cerrar', apercu: 'Vista previa del juego' },
  de: { nom: 'Deutsch', patch: 'de', option: 2, titre: 'Bau dir dein Spiel', langue: 'Die Sprache des Spiels', coeurs: 'Die Herzen',
    haut: 'Oben', bas: 'Unten', rom: 'Dein ROM', donner: 'Mein Oracle of Ages (USA) wählen', aide: '.gbc oder .zip · es verlässt dein Gerät nicht',
    prendre: '▶ Spiel holen', attente: 'Einen Moment…', bonne: 'Richtiges ROM!', changer: 'ändern', pret: 'Fertig: Öffne es in einem Game-Boy-Color-Emulator.',
    mauvaise: 'Das ist nicht das richtige ROM. Es muss Oracle of Ages sein, amerikanische Version (USA).', vide: 'In diesem Zip ist kein Game-Boy-ROM.',
    illisible: 'Diese Datei lässt sich nicht lesen.', panne: 'Der Patch ist nicht angekommen. Prüfe deine Verbindung und versuche es noch einmal.', fermer: 'Schließen', apercu: 'Vorschau des Spiels' },
  pt: { nom: 'Português', patch: 'pt', option: 2, titre: 'Monte o seu jogo', langue: 'O idioma do jogo', coeurs: 'Os corações',
    haut: 'Em cima', bas: 'Embaixo', rom: 'Sua ROM', donner: 'Dar minha ROM de Oracle of Ages (USA)', aide: '.gbc ou .zip · ela não sai do seu aparelho',
    prendre: '▶ Baixar o jogo', attente: 'Um momento…', bonne: 'ROM certa!', changer: 'trocar', pret: 'Pronto: abra em um emulador de Game Boy Color.',
    mauvaise: 'Esta não é a ROM certa. Tem que ser Oracle of Ages, versão americana (USA).', vide: 'Não há nenhuma ROM de Game Boy neste zip.',
    illisible: 'Não dá para ler este arquivo.', panne: 'O patch não chegou. Verifique sua conexão e tente de novo.', fermer: 'Fechar', apercu: 'Prévia do jogo' },
};
const dit = SBT;                                  // (la langue de la page, pour rom.js)

/** Les options du jeu, après la signature « GULLSOPT », puis la somme de contrôle de l'en-tête. */
function regler(jeu, coeursEnBas, langue) {
  const signature = [...'GULLSOPT'].map(c => c.charCodeAt(0));
  let p = 0;
  while (p < 0x4000 && !signature.every((c, i) => jeu[p + i] === c)) p++;
  if (p === 0x4000) throw new Error('GULLSOPT');
  jeu[p + 0x10] = coeursEnBas ? 1 : 0;
  jeu[p + 0x11] = langue;
  jeu[0x14e] = jeu[0x14f] = 0;
  let somme = 0;
  for (const o of jeu) somme += o;
  jeu[0x14e] = somme >> 8 & 255; jeu[0x14f] = somme & 255;
  return jeu;
}

(function () {
  const $ = s => document.querySelector('#atelier ' + s), boite = document.getElementById('atelier');
  const premiere = (navigator.languages || [navigator.language || '']).map(l => l.slice(0, 2)).find(l => ATELIER[l]) || 'en';
  let langue = SB_LANG === 'fr' ? 'fr' : premiere === 'fr' ? 'en' : premiere, bas = false, rom = null;
  const patchs = {};

  for (const [code, t] of Object.entries(ATELIER)) {
    const b = document.createElement('button');
    b.type = 'button'; b.dataset.langue = code; b.lang = code;
    b.innerHTML = '<i class="drapeau ' + code + '"></i><span></span>'; b.lastChild.textContent = t.nom;
    b.onclick = () => { langue = code; montrer(); };
    $('.langues').append(b);
  }
  boite.querySelectorAll('[data-coeurs]').forEach(b => { b.onclick = () => { bas = b.dataset.coeurs === 'bas'; montrer(); }; });

  function verdict(texte, sorte) { const v = $('.verdict'); v.textContent = texte; v.className = 'verdict ' + (sorte || ''); }

  function montrer() {
    const t = ATELIER[langue];
    boite.lang = langue;
    boite.querySelectorAll('[data-mot]').forEach(e => { e.textContent = t[e.dataset.mot]; });
    boite.querySelectorAll('[data-langue]').forEach(b => b.setAttribute('aria-pressed', b.dataset.langue === langue));
    boite.querySelectorAll('[data-coeurs]').forEach(b => b.setAttribute('aria-pressed', (b.dataset.coeurs === 'bas') === bas));
    $('.fermer').setAttribute('aria-label', t.fermer);
    $('.apercu').src = 'atelier/img/' + langue + (bas ? '_bas' : '_haut') + '.png'; $('.apercu').alt = t.apercu;
    $('.donner').classList.toggle('donnee', !!rom);
    if (rom) { $('.donner b').textContent = '♥ ' + t.bonne; $('.donner small').textContent = 'Oracle of Ages (USA) · ' + t.changer; }
    $('.prendre').disabled = !rom;
    verdict('');
  }

  async function recevoir(fichier) {
    if (!fichier) return;
    const t = ATELIER[langue];
    verdict(t.attente);
    try {
      const roms = await lesRoms(fichier), bonne = roms.find(r => crc32(r) === AGES);
      if (bonne) { rom = bonne; montrer(); $('.prendre').focus(); }
      else verdict(roms.length ? t.mauvaise : t.vide, 'non');
    } catch (e) { verdict(t.illisible, 'non'); }
  }
  const champ = $('input');
  champ.onchange = () => { recevoir(champ.files[0]); champ.value = ''; };
  boite.addEventListener('dragover', e => { e.preventDefault(); boite.classList.add('survol'); });
  boite.addEventListener('dragleave', () => boite.classList.remove('survol'));
  boite.addEventListener('drop', e => { e.preventDefault(); boite.classList.remove('survol'); recevoir(e.dataTransfer.files[0]); });

  $('.prendre').onclick = async () => {
    const t = ATELIER[langue], b = $('.prendre');
    b.disabled = true; verdict(t.attente);
    try {
      if (!patchs[t.patch]) {
        const r = await fetch('atelier/patchs/' + t.patch + '.bps', { cache: 'no-cache' });
        if (!r.ok) throw new Error(r.status);
        patchs[t.patch] = new Uint8Array(await r.arrayBuffer());
      }
      const jeu = regler(appliquerBps(rom, patchs[t.patch]), bas, t.option), a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([jeu], { type: 'application/octet-stream' }));
      a.download = 'Legend of Zelda, The - Gulls of Life (' + t.nom + ').gbc';
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      verdict('✔ ' + t.pret, 'oui');
    } catch (e) { verdict(t.panne, 'non'); }
    b.disabled = false;
  };

  $('.fermer').onclick = () => boite.close();
  boite.addEventListener('click', e => { if (e.target === boite) boite.close(); });
  document.querySelectorAll('[data-atelier]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); montrer(); boite.showModal(); }));
  if (location.hash === '#atelier') { montrer(); boite.showModal(); }
})();
