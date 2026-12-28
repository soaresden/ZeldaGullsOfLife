/* Le jeu lui-même. Une version privée l'a déjà (jeu.gbc) ; la version publique demande une fois la ROM
   d'Oracle of Ages (USA), en .gbc ou en .zip, la garde, et applique le patch à chaque démarrage. */
'use strict';
const AGES = 0x3800a387;

const TABLE = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
function crc32(o) { let c = -1; for (let i = 0; i < o.length; i++) c = TABLE[(c ^ o[i]) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; }
const u32 = (o, p) => (o[p] | o[p + 1] << 8 | o[p + 2] << 16 | o[p + 3] << 24) >>> 0;

/** Appliquer un patch BPS. */
function appliquerBps(source, patch) {
  let p = 4;
  const nombre = () => { let n = 0, d = 1; for (;;) { const x = patch[p++]; n += (x & 127) * d; if (x & 128) return n; d *= 128; n += d; } };
  const signe = () => { const n = nombre(); return (n & 1 ? -1 : 1) * Math.floor(n / 2); };
  if (String.fromCharCode(...patch.subarray(0, 4)) !== 'BPS1') throw new Error(dit('patch illisible', 'unreadable patch'));
  const taille = nombre(), large = nombre(), fin = patch.length - 12, note = nombre();
  if (large > 8388608 || crc32(patch.subarray(0, patch.length - 4)) !== u32(patch, fin + 8)) throw new Error(dit('patch abîmé', 'damaged patch'));
  const sortie = new Uint8Array(large);
  p += note;
  if (taille !== source.length || crc32(source) !== u32(patch, fin)) throw new Error(dit('ce n’est pas la bonne ROM', 'not the right ROM'));
  let o = 0, ds = 0, dc = 0;
  while (p < fin) {
    const x = nombre(), n = Math.floor(x / 4) + 1;
    if ((x & 3) === 0) { sortie.set(source.subarray(o, o + n), o); o += n; }
    else if ((x & 3) === 1) { sortie.set(patch.subarray(p, p + n), o); p += n; o += n; }
    else if ((x & 3) === 2) { ds += signe(); sortie.set(source.subarray(ds, ds + n), o); ds += n; o += n; }
    else { dc += signe(); for (let i = 0; i < n; i++) sortie[o++] = sortie[dc++]; }
  }
  if (crc32(sortie) !== u32(patch, fin + 4)) throw new Error(dit('le patch s’est mal appliqué', 'the patch went wrong'));
  return sortie;
}

/** Les ROM Game Boy d'un zip. */
async function* dansLeZip(o) {
  let f = o.length - 22;
  while (f >= 0 && u32(o, f) !== 0x06054b50) f--;
  if (f < 0) return;
  let p = u32(o, f + 16);
  for (let i = o[f + 10] | o[f + 11] << 8; i > 0 && u32(o, p) === 0x02014b50; i--) {
    const mode = o[p + 10] | o[p + 11] << 8, serre = u32(o, p + 20), large = u32(o, p + 24), l = o[p + 28] | o[p + 29] << 8;
    const suite = (o[p + 30] | o[p + 31] << 8) + (o[p + 32] | o[p + 33] << 8), ici = u32(o, p + 42);
    const nom = new TextDecoder().decode(o.subarray(p + 46, p + 46 + l));
    p += 46 + l + suite;
    if (!/\.gbc?$/i.test(nom) || large > 8388608) continue;
    const debut = ici + 30 + (o[ici + 26] | o[ici + 27] << 8) + (o[ici + 28] | o[ici + 29] << 8), morceau = o.slice(debut, debut + serre);
    if (mode === 0) yield morceau;
    else if (mode === 8) yield new Uint8Array(await new Response(new Blob([morceau]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
  }
}

const prendre = async nom => { const r = await fetch(nom).catch(() => null); return r && r.ok ? new Uint8Array(await r.arrayBuffer()) : null; };

/** Le jeu prêt à jouer, à partir de la ROM choisie : Ages (USA) à patcher, ou Gulls of Life déjà patché. */
async function fabriquer(rom) {
  const patch = await prendre('gulls.bps'), c = crc32(rom);
  if (c === AGES) return appliquerBps(rom, patch);
  if (c === u32(patch, patch.length - 8)) return rom;
  return null;
}

/** Les ROM d'un fichier choisi : lui-même, ou celles du zip. */
async function lesRoms(f) {
  const o = new Uint8Array(await f.arrayBuffer()), roms = [];
  if (u32(o, 0) === 0x04034b50) for await (const r of dansLeZip(o)) roms.push(r); else roms.push(o);
  return roms;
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
  $('#premier').hidden = false;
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
          $('#premier').hidden = true;
          fini(pret); return;
        }
        verdict.textContent = roms.length ? dit('Ce n’est pas la bonne ROM. Il faut Oracle of Ages, version américaine (USA).', 'This is not the right ROM. It has to be Oracle of Ages, American version (USA).') : dit('Il n’y a pas de ROM Game Boy dans ce zip.', 'There is no Game Boy ROM in this zip.');
      } catch (e) { verdict.textContent = dit('Ce fichier ne se lit pas', 'This file cannot be read') + ' (' + e.message + ').'; }
    };
  });
}
