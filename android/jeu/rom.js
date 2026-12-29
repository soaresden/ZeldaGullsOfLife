/* Les ROM et les patchs : la somme de contrôle, un patch BPS, les ROM d'un zip. Pour l'appli Android et pour
   l'atelier de la page (atelier/atelier.js) ; dit('français', 'English') vient de celui qui s'en sert. */
'use strict';
const AGES = 0x3800a387;                          // The Legend of Zelda: Oracle of Ages (USA)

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

/** Les ROM d'un fichier choisi : lui-même, ou celles du zip. */
async function lesRoms(f) {
  const o = new Uint8Array(await f.arrayBuffer()), roms = [];
  if (u32(o, 0) === 0x04034b50) for await (const r of dansLeZip(o)) roms.push(r); else roms.push(o);
  return roms;
}
