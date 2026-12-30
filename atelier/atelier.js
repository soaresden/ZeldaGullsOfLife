/* L'atelier : on donne sa ROM d'Oracle of Ages (USA), et le jeu sort tout prêt. Tout se passe dans le navigateur : la
   ROM n'est envoyée nulle part. Le patch : atelier/patchs/gulls.bps (tools/make_patchs.py). La langue et la place des
   cœurs se choisissent dans le jeu. La fenêtre parle la langue du navigateur, si c'est une des cinq du jeu. */
'use strict';
const ATELIER = {
  fr: { titre: 'Fabrique ton jeu', langues: 'Cinq langues', langues2: 'Le jeu demande la tienne au début.', coeurs: 'Les cœurs en haut ou en bas', coeurs2: 'Dans le jeu : menu, page Options.',
    donner: 'Donner ma ROM Oracle of Ages (USA)', aide: '.gbc ou .zip · elle ne quitte pas ton appareil',
    prendre: '▶ Prendre le jeu', attente: 'Un instant…', bonne: 'Bonne ROM !', changer: 'changer', pret: 'C’est prêt : ouvre-le dans un émulateur Game Boy Color.',
    mauvaise: 'Ce n’est pas la bonne ROM. Il faut Oracle of Ages, version américaine (USA).', vide: 'Pas de ROM Game Boy dans ce zip.',
    illisible: 'Ce fichier ne se lit pas.', panne: 'Le patch n’est pas arrivé. Vérifie ta connexion et réessaie.', fermer: 'Fermer', apercu: 'Le premier écran du jeu : cinq drapeaux' },
  en: { titre: 'Build your game', langues: 'Five languages', langues2: 'The game asks for yours at the start.', coeurs: 'Hearts at the top or the bottom', coeurs2: 'In the game: menu, Options page.',
    donner: 'Give my Oracle of Ages (USA) ROM', aide: '.gbc or .zip · it never leaves your device',
    prendre: '▶ Get the game', attente: 'One moment…', bonne: 'Right ROM!', changer: 'change', pret: 'Ready: open it in any Game Boy Color emulator.',
    mauvaise: 'This is not the right ROM. It has to be Oracle of Ages, American version (USA).', vide: 'There is no Game Boy ROM in this zip.',
    illisible: 'This file cannot be read.', panne: 'The patch did not arrive. Check your connection and try again.', fermer: 'Close', apercu: 'The first screen of the game: five flags' },
  es: { titre: 'Crea tu juego', langues: 'Cinco idiomas', langues2: 'El juego pregunta el tuyo al empezar.', coeurs: 'Los corazones arriba o abajo', coeurs2: 'En el juego: menú, página Opciones.',
    donner: 'Dar mi ROM de Oracle of Ages (USA)', aide: '.gbc o .zip · no sale de tu dispositivo',
    prendre: '▶ Descargar el juego', attente: 'Un momento…', bonne: '¡ROM correcta!', changer: 'cambiar', pret: 'Listo: ábrelo en un emulador de Game Boy Color.',
    mauvaise: 'No es la ROM correcta. Tiene que ser Oracle of Ages, versión americana (USA).', vide: 'No hay ninguna ROM de Game Boy en este zip.',
    illisible: 'Este archivo no se puede leer.', panne: 'El parche no ha llegado. Revisa tu conexión e inténtalo de nuevo.', fermer: 'Cerrar', apercu: 'La primera pantalla del juego: cinco banderas' },
  de: { titre: 'Bau dir dein Spiel', langues: 'Fünf Sprachen', langues2: 'Das Spiel fragt am Anfang nach deiner.', coeurs: 'Die Herzen oben oder unten', coeurs2: 'Im Spiel: Menü, Seite Optionen.',
    donner: 'Mein Oracle of Ages (USA) wählen', aide: '.gbc oder .zip · es verlässt dein Gerät nicht',
    prendre: '▶ Spiel holen', attente: 'Einen Moment…', bonne: 'Richtiges ROM!', changer: 'ändern', pret: 'Fertig: Öffne es in einem Game-Boy-Color-Emulator.',
    mauvaise: 'Das ist nicht das richtige ROM. Es muss Oracle of Ages sein, amerikanische Version (USA).', vide: 'In diesem Zip ist kein Game-Boy-ROM.',
    illisible: 'Diese Datei lässt sich nicht lesen.', panne: 'Der Patch ist nicht angekommen. Prüfe deine Verbindung und versuche es noch einmal.', fermer: 'Schließen', apercu: 'Der erste Bildschirm des Spiels: fünf Flaggen' },
  pt: { titre: 'Monte o seu jogo', langues: 'Cinco idiomas', langues2: 'O jogo pergunta o seu no começo.', coeurs: 'Os corações em cima ou embaixo', coeurs2: 'No jogo: menu, página Opções.',
    donner: 'Dar minha ROM de Oracle of Ages (USA)', aide: '.gbc ou .zip · ela não sai do seu aparelho',
    prendre: '▶ Baixar o jogo', attente: 'Um momento…', bonne: 'ROM certa!', changer: 'trocar', pret: 'Pronto: abra em um emulador de Game Boy Color.',
    mauvaise: 'Esta não é a ROM certa. Tem que ser Oracle of Ages, versão americana (USA).', vide: 'Não há nenhuma ROM de Game Boy neste zip.',
    illisible: 'Não dá para ler este arquivo.', panne: 'O patch não chegou. Verifique sua conexão e tente de novo.', fermer: 'Fechar', apercu: 'A primeira tela do jogo: cinco bandeiras' },
};
const dit = SBT;                                  // (la langue de la page, pour rom.js)

(function () {
  const $ = s => document.querySelector('#atelier ' + s), boite = document.getElementById('atelier');
  const premiere = (navigator.languages || [navigator.language || '']).map(l => l.slice(0, 2)).find(l => ATELIER[l]) || 'en';
  const langue = SB_LANG === 'fr' ? 'fr' : premiere === 'fr' ? 'en' : premiere, t = ATELIER[langue];
  let rom = null, patch = null;
  boite.lang = langue;
  boite.querySelectorAll('[data-mot]').forEach(e => { e.textContent = t[e.dataset.mot]; });
  $('.fermer').setAttribute('aria-label', t.fermer);
  $('.apercu').alt = t.apercu;

  function verdict(texte, sorte) { const v = $('.verdict'); v.textContent = texte; v.className = 'verdict ' + (sorte || ''); }

  function montrer() {
    $('.donner').classList.toggle('donnee', !!rom);
    if (rom) { $('.donner b').textContent = '♥ ' + t.bonne; $('.donner small').textContent = 'Oracle of Ages (USA) · ' + t.changer; }
    $('.prendre').disabled = !rom;
    verdict('');
  }

  async function recevoir(fichier) {
    if (!fichier) return;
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
    const b = $('.prendre');
    b.disabled = true; verdict(t.attente);
    try {
      if (!patch) {
        const r = await fetch('atelier/patchs/gulls.bps', { cache: 'no-cache' });
        if (!r.ok) throw new Error(r.status);
        patch = new Uint8Array(await r.arrayBuffer());
      }
      const jeu = appliquerBps(rom, patch), a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([jeu], { type: 'application/octet-stream' }));
      a.download = 'Legend of Zelda, The - Gulls of Life.gbc';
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
