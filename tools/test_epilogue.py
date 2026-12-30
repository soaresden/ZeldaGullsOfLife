"""Test de la fin du jeu et de l'après-jeu (code/ages/balladeFin.s), par le menu de test caché :

- en haut de la Tour (5:c7), Ganon battu (après l'Insomnis) : Zelda apparaît, en rêve, sur sa berceuse ; le duo :
  Marine (mouette) lui chante sa chanson, Zelda chante avec elle, Marine redevient humaine, le
  huitième couplet ; Zelda s'endort ; fondu : la plage du réveil (1:aa) ;
- l'épilogue : Marine humaine ; le générique qui défile, comme dans Link's Awakening ; la dernière
  image (Zelda, Link et Marine, le bisou, FIN, la signature) ; un bouton : retour sur la plage, le jeu continue (GLOBALFLAG_BALLADE_FIN) ;
- l'île de Marine : le téléphone appelle Zelda ; elle arrive en bateau, débarque et va à sa place ; la maison et
  ses deux portes ; Marine et le volley (la partie : tools/test_volley.py).

Usage : python tools/test_epilogue.py DOSSIER_CAPTURES   (ROM=chemin pour une autre ROM)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, INV_A, INV_B, Game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
RHYTHM_STAGE = 0xcdec
EPILOGUE = 0xc5ab
VOLLEY_STATE, VOLLEY_SCORE = 0xc5ac, 0xc5ad
FLAG_FIN = 0x5d
INTERAC = 0xeb
MUSIC = 0xcc35   # wActiveMusic
DISABLED = Game.symbol('wDisabledObjects')[1]
CUTSCENE, CUTSCENE_STATE, SCY = 0xc2ef, 0xcc03, 0xc486   # wCutsceneIndex, wCutsceneState, wGfxRegs1.SCY
errors = []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def objects(subid):
    return [s for s in range(0xd0, 0xe0)
            if g.m[(s << 8) + 0x40] and g.m[(s << 8) + 0x41] == INTERAC and g.m[(s << 8) + 0x42] == subid]


def obj(slot, field):
    return (slot << 8) + 0x40 + field


def follow(shots, until, limit=60):
    """Les textes l'un après l'autre (A) ; une capture du texte dont le numéro est dans shots."""
    seen = []
    for _ in range(limit):
        if g.m[0xcba0]:
            idx = g.text & 0xff
            if not seen or seen[-1] != idx:
                seen.append(idx)
                g.w(50)
                if idx in shots:
                    g.shot(os.path.join(OUT, shots[idx] + '.png'))
            g.press('a', 20)
        else:
            g.w(20)
        if until():
            break
    return seen


def flag(f):
    return bool(g.m[GLOBAL_FLAGS + f // 8] & (1 << (f % 8)))


g = Game()
g.level(8, 'Boss')
g.m[INV_A], g.m[INV_B] = 0x00, 0x00
g.m[0xca00 + 0xcc] |= 0x80      # (l'Insomnis battu : le rythme ne recommence pas)
g.text_through()
# Ganon battu (le boss final, après l'Insomnis : 5:c7)
g.m[0xca00 + 0xc7] |= 0x80
g.warp(5, 0xc7, 0x5d)
g.settled()
g.w(60)
g.text_through()
check(g.where() == (5, 0xc7), 'le sommet de la Tour, Ganon battu (5:c7)')
g.w(200)
check(len(objects(0x11)) == 1, 'Zelda apparaît, en rêve')
check(g.m[MUSIC] == 0x38, 'sa berceuse (MUS_BALLADE_BERCEUSE $38)')
g.w(70)
check(g.wait_text(120), 'Zelda : « Link... ? C\'est toi... ? »')
g.shot(os.path.join(OUT, 'f01_zelda.png'))
seen = follow({0x02: 'f02_chanson'}, lambda: g.m[MUSIC] == 0x2a)
# (en anglais, le numéro lu est celui du mot du dictionnaire en train de s'écrire)
english = g.m[0xc62a] == 0
check(english or 0x01 in seen and 0x02 in seen, 'Marine : « C\'est elle, hein ? », « Dors, princesse » (%s)' % [hex(i) for i in seen])
check(g.m[MUSIC] == 0x2a, 'le duo commence (MUS_BALLADE_DUO $2a)')
# Le duo : on ne touche à rien (les répliques se ferment seules) ; la mouette chante (5), Zelda avec
# elle (6), Marine redevient humaine (4) ; à la fin, la Ballade est complète
epi, shots = [], {5: 'f02b_mouette', 6: 'f02c_zelda_chante', 4: 'f02d_marine_humaine'}
for _ in range(700):
    g.w(10)
    if not epi or epi[-1] != g.m[EPILOGUE]:
        epi.append(g.m[EPILOGUE])
        if epi[-1] in shots:
            g.w(120)
            g.shot(os.path.join(OUT, shots[epi[-1]] + '.png'))
    if len(epi) >= 3 and g.m[EPILOGUE] == 0:     # (la Ballade complète : balladeFin @complete)
        break
epi = [e for e in epi if e != 7]     # (7 : la mouette redevient Marine, un instant)
check(epi[:3] == [5, 6, 4], 'le duo : la mouette, puis Zelda, puis Marine humaine (%s)' % epi)
bank, harp = Game.symbol('musBalladeHarpeChannel4')
reads = g.m[0xffe2 + 8] | g.m[0xffe2 + 9] << 8
check(g.m[0xffda + 4] == bank and harp <= reads < harp + 0x40, 'le duo fini, la harpe seule (music/harpe.txt)')
check(len(objects(0x13)) == 1 and not [s for s in range(0xd0, 0xe0) if g.m[obj(s, 0)] and g.m[obj(s, 1)] == 0xe7],
      'Marine est humaine (la mouette a disparu)')
check(g.m[0xc6bf] & 0x80, "la Ballade est complète : le huitième couplet est dans l'inventaire (wEssencesObtained bit 7 ; déjà là depuis Dark Link)")
g.w(60)
g.shot(os.path.join(OUT, 'f02e_complete.png'))
follow({}, lambda: g.where()[0] != 5)
g.wait_until(lambda: g.where() == (1, 0xaa), 900)
g.settled()
g.w(60)
check(g.where() == (1, 0xaa), 'fondu : la plage du réveil (1:aa)')

# L'épilogue et le générique
g.w(120)
check(len(objects(0x13)) == 1, 'Marine, humaine, le matin')
check(g.wait_text(200), 'l\'épilogue : « Cette nuit-là... »')
g.shot(os.path.join(OUT, 'f03_epilogue.png'))
# Le générique qui défile (CUTSCENE_BALLADE_GENERIQUE, comme dans Link's Awakening : pas de boîte de
# texte) ; d'abord on lit l'épilogue
seen = follow({0x07: 'f04_marine', 0x08: 'f04b_ile'}, lambda: g.m[CUTSCENE] == 0x23, 60)
check(0x07 in seen and 0x08 in seen, "l'épilogue : Marine (%s)" % [hex(i) for i in seen])
check(0x7a not in seen, "pendant l'épilogue, Marine ne parle pas de l'auberge (TX_5b7a)")
check(g.m[CUTSCENE] == 0x23, 'le générique commence (CUTSCENE_BALLADE_GENERIQUE)')
check(flag(FLAG_FIN), 'le jeu est fini : GLOBALFLAG_BALLADE_FIN')
g.w(200)
check(g.m[MUSIC] == 0x1d, 'la musique de fin (MUS_BALLADE_GENERIQUE)')
g.w(900)
scy = g.m[SCY]
g.w(300)
check(g.m[SCY] != scy and not g.m[0xcba0], 'il défile tout seul, sans boîte de texte (SCY %d -> %d)' % (scy, g.m[SCY]))
g.shot(os.path.join(OUT, 'f05_generique.png'))
for k in range(3):
    g.w(1100)
    g.shot(os.path.join(OUT, 'f05%s_generique.png' % 'bcd'[k]))
for _ in range(60):                  # (le texte est long)
    if g.m[CUTSCENE_STATE] >= 3:
        break
    g.w(100)
end = re.search(r'CREDITS_SCROLL_END_%s (\d+)' % ('EN' if english else 'FR'),
                open(os.path.join(ROOT, 'oracles-disasm/code/ages/balladeCreditsData.s'), encoding='utf-8').read())
scroll = g.m[0xcbb7] * 256 + g.m[0xcbb6]
check(scroll == int(end.group(1)), 'le texte a défilé jusqu\'au bout (%d)' % scroll)
# La dernière image (tools/make_image_fin.py) : Marine se penche, un bisou, FIN, sa signature
check(g.wait_until(lambda: g.m[CUTSCENE_STATE] == 5, 600), 'la dernière image')
sprites = lambda: sum(1 for i in range(40) if 0 < g.m[0xfe00 + 4 * i] < 160)
for t, name in ((60, 'droite'), (400, 'penchee'), (585, 'bisou'), (840, 'signature')):
    g.wait_until(lambda: g.m[0xcbb3] + 256 * g.m[0xcbb4] >= t, 900)
    g.shot(os.path.join(OUT, 'f05_image_%s.png' % name))
    check(20 <= sprites() <= 40, '  %s : %d sprites' % (name, sprites()))
g.w(120)
check(g.m[CUTSCENE_STATE] == 5, "elle reste tant qu'on ne touche à rien")
g.press('a', 10)
g.wait_until(lambda: g.m[CUTSCENE] != 0x23, 900)
g.settled()
g.w(60)
check(g.where() == (1, 0xaa) and g.m[CUTSCENE] != 0x23, 'retour sur la plage (1:aa)')
g.shot(os.path.join(OUT, 'f05e_retour.png'))
check(len(objects(0x13)) == 0 and g.m[EPILOGUE] == 0, 'Marine est partie vers son île')

# L'île de Marine : le Bateau-Rondin des Échos (1:70) y va
g.warp(1, 0x70, 0x44)
g.settled()
g.w(60)
g.text_through()
g.stand(6, 4)
g.face('right')
g.press('a', 20)
check(g.travel_menu(9) == 9, 'le menu de voyage : neuf îles, après la fin')
g.w(30)
g.settled()
g.w(60)
check(g.where() == (1, 0x6b), "le Bateau-Rondin : « Mouette », l'île de Marine (1:6b)")
g.shot(os.path.join(OUT, 'f06_ponton.png'))
g.warp(1, 0x5b, 0x45)
g.settled()
g.w(60)
check(len(objects(0x15)) == 1, 'le téléphone (Zelda)')
g.stand(4, 3)
g.face('down')
g.press('a', 30)
check(g.wait_text(60), '« Appeler Zelda ? »')
g.shot(os.path.join(OUT, 'f07_telephone.png'))
# « Oui » (la première option) ; ça sonne ; Zelda parle ; « je peux venir ? » : « Oui » ; son bateau arrive par la
# gauche, elle saute sur la plage, va à sa place ($58, $78), dit bonjour ; le bateau reste amarré ($70, $10)
place = lambda s: (g.m[obj(s, 0x0b)], g.m[obj(s, 0x0d)])
texts, boat, sailing = set(), [], False
for _ in range(1500):
    if g.m[0xcba0]:
        texts.add(g.text)
        g.press('a', 8)
    else:
        g.w(4)
    boat, zelda = objects(0x39), objects(0x24)
    if boat and zelda and not sailing and 0x04 < place(boat[0])[1] < 0x0e:
        sailing = True
        g.shot(os.path.join(OUT, 'f07b_bateau.png'))
    if zelda and 0x5cef in texts and not g.m[0xcba0] and not g.m[obj(zelda[0], 0x03)]:
        break
g.w(30)
check(flag(0x66), "Zelda invitée sur l'île (GLOBALFLAG_BALLADE_ZELDA)")
check(sailing and len(objects(0x39)) == 1 and place(objects(0x39)[0]) == (0x70, 0x10), 'son bateau arrive et reste amarré')
check(len(objects(0x24)) == 1 and place(objects(0x24)[0]) == (0x58, 0x78), 'Zelda débarque et va à sa place')
check(0x5cef in texts, 'elle dit bonjour (TX_5cef)')
check(g.m[MUSIC] == 0x44, "l'appel fini : la musique de l'île (la Ballade ; %02x)" % g.m[MUSIC])
x = g.m[0xd00d]
g.hold('right', 12)
check(g.m[0xd00d] > x and not g.m[DISABLED], 'Link a de nouveau la main')
g.shot(os.path.join(OUT, 'f07c_zelda_ile.png'))
g.warp(1, 0x5b, 0x45)
g.settled()
g.w(60)
check(not objects(0x24) and len(objects(0x39)) == 1, 'en revenant : le bateau amarré, Zelda est ailleurs')
g.stand(4, 3)
g.face('down')
g.press('a', 30)
g.choose(0, 2)
g.wait_until(lambda: g.text == 0x5c14, 200)
check(g.text == 0x5c14, 'au téléphone : elle est dans le hamac (%04x)' % g.text)
g.w(30)
g.text_through()
g.warp(1, 0x5c, 0x34)
g.settled()
g.w(60)
check(len(objects(0x3e)) == 1 and not objects(0x24), 'Zelda dans son hamac, à côté du terrain de volley (1:5c)')
g.shot(os.path.join(OUT, 'f07d_hamac.png'))

# La maison : à gauche la porte de Marine, à droite celle de Tarkin
for col, room, who in ((4, 0x2a, 'Marine'), (7, 0x2b, 'Tarkin')):
    g.warp(1, 0x5b, 0x45)
    g.settled()
    g.stand(4, col)
    for _ in range(6):
        g.hold('up', 8)
        if g.where()[0] == 3:
            break
    g.settled()
    g.w(40)
    g.text_through()
    check(g.where() == (3, room), 'la porte de %s (3:%02x)' % (who, room))
    g.shot(os.path.join(OUT, 'f08_%s.png' % who.lower()))

# Le volley : Marine (1:5c)
g.warp(1, 0x5c, 0x67)
g.settled()
g.w(60)
check(len(objects(0x14)) == 1, 'Marine, sur la plage du volley')
g.stand(3, 7)
g.face('up')
g.press('a', 30)
check(g.wait_text(60), 'Marine : « On fait quoi ? »')
g.w(40)
g.text_through()        # « Volley »
g.w(30)
g.text_through()        # les règles
g.wait_until(lambda: g.m[VOLLEY_STATE] == 4, 300)
check(g.where() == (3, 0x2c), "l'écran du volley (3:2c)")
check(g.m[VOLLEY_STATE] == 4, 'la partie commence')
check(len(objects(0x17)) == 1 and len(objects(0x18)) == 1, 'le ballon, Marine sur le terrain')
g.shot(os.path.join(OUT, 'f09_volley.png'))
# (la partie elle-même : tools/test_volley.py)
# Les habitants ont compris : la veuve Marée (1:74, y $28 x $68)
g.warp(1, 0x74, 0x44)
g.settled()
g.m[VOLLEY_STATE] = 0                    # (on quitte le match en plein milieu : le jeu, lui, le finit toujours)
g.w(60)
g.text_through()
g.stand(3, 6)
g.face('up')
g.press('a', 30)
check(g.wait_text(60), 'la veuve Marée parle')
g.w(40)
check(g.text == 0x5b21, 'après la fin : son texte change (TX_5b21 ; %04x)' % g.text)
g.shot(os.path.join(OUT, 'f11_maree.png'))
g.text_through()
print('\nTout est bon.' if not errors else '\n%d problème(s)' % len(errors))
