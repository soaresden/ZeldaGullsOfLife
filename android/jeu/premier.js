/* Le jeu lui-même. Une version privée l'a déjà (jeu.gbc) ; la version publique demande une fois la ROM
   d'Oracle of Ages (USA), en .gbc ou en .zip, la garde, et applique le patch à chaque démarrage. */
'use strict';
const prendre = async nom => { const r = await fetch(nom).catch(() => null); return r && r.ok ? new Uint8Array(await r.arrayBuffer()) : null; };

/** Le jeu prêt à jouer, à partir de la ROM choisie : Ages (USA) à patcher, ou Gulls of Life déjà patché. */
async function fabriquer(rom) {
  const patch = await prendre('gulls.bps'), c = crc32(rom);
  if (c === AGES) return appliquerBps(rom, patch);
  if (c === u32(patch, patch.length - 8)) return rom;
  return null;
}

/** Donner le jeu : dedans, gardé d'une autre fois, ou demandé maintenant. `base` est la ROM de départ : c'est
    sur elle que se posent les mises à jour (maj.js). */
let base = null;
async function trouverLeJeu() {
  base = await prendre('jeu.gbc');
  if (base) return base;
  base = relire('rom');
  const prete = base && await fabriquer(base);
  if (prete) return prete;
  $('#premier').hidden = false; boite.premier(true);
  return new Promise(fini => {
    const champ = $('#fichier'), verdict = $('#verdict');
    champ.onchange = async () => {
      const f = champ.files[0];
      if (!f) return;
      verdict.textContent = dit('Un instant…', 'One moment…');
      try {
        const roms = await lesRoms(f);
        champ.value = '';
        for (const r of roms) {
          const pret = await fabriquer(r);
          if (!pret) continue;
          if (!boite.ecrire('rom', enTexte(r))) dire('Pas assez de place : il faudra la redonner la prochaine fois');
          base = r;
          $('#premier').hidden = true; boite.premier(false);
          fini(pret); return;
        }
        verdict.textContent = roms.length ? dit('Ce n’est pas la bonne ROM. Il faut Oracle of Ages, version américaine (USA).', 'This is not the right ROM. It has to be Oracle of Ages, American version (USA).') : dit('Il n’y a pas de ROM Game Boy dans ce zip.', 'There is no Game Boy ROM in this zip.');
      } catch (e) { verdict.textContent = dit('Ce fichier ne se lit pas', 'This file cannot be read') + ' (' + e.message + ').'; }
    };
  });
}
