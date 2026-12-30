"""Test de la bouderie de Marine (code/ages/balladeBoude.s) : Brasia donne son vinaigre alors que Link a la Master Sword.

- avant la fin (mouette) et après (humaine, qui suit Link) : elle prend la bouteille, tape trois fois Link, à qui il ne
  reste qu'un demi-cœur, et s'en va ; Link a de nouveau la main ;
- tant qu'elle boude : Select, le bateau et l'Arbre-Passage le renvoient la chercher ; ni bisou, ni Marine qui parle ;
  c'est gardé quand on quitte et recharge ;
- sur la plage noire de l'est (1:3b), elle tourne le dos ; A : elle pardonne, tous les cœurs reviennent, elle est de
  nouveau là (dans la tunique, ou derrière Link) et n'est plus sur la plage ; le bateau repart ;
- après la fin, sans Marine : Link se dit qu'il l'a échappé belle, il garde la bouteille.

Usage : python tools/test_boude.py DOSSIER_CAPTURES [mouette|humaine|seul] [langue]   (ROM=chemin pour une autre ROM)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_sauver as ts
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, TEXT_ACTIVE, TREASURES, Game, sheet

OUT = sys.argv[1]
PARTS = [p for p in sys.argv[2:] if len(p) > 2] or ['mouette', 'humaine', 'seul']
LANG = next((p for p in sys.argv[2:] if len(p) == 2), 'fr')
os.makedirs(OUT, exist_ok=True)
SWORD, BRACELET, VINEGAR = 0x05, 0x16, 0x10
FIN, BOTTLE, SULK = 0x5d, 0x7c, 0x7d
SWORD_LEVEL, FOLLOW, DISABLED, MENU_OFF = 0xc6b2, 0xc4bf, 0xcc8a, 0xcc02
VILLAGE, BEACH, PIER = (0x2a, 0x42), (0x3b, 0x45), 0x38
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + part + ' : ' + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe(), 'texte %04x' % g.text)
        g.shot(os.path.join(OUT, 'rate_%s_%02d.png' % (part, len(errors))))


def shoot(label):
    path = os.path.join(OUT, '%s_%02d.png' % (part, len(shots)))
    g.shot(path)
    shots.append((path, label))


def flag(n, on=None):
    a = GLOBAL_FLAGS + n // 8
    if on is not None:
        g.m[a] = g.m[a] | 1 << n % 8 if on else g.m[a] & ~(1 << n % 8) & 0xff
    return bool(g.m[a] & 1 << n % 8)


def objects(ident, subid):
    return [h * 256 + 0x40 for h in range(0xd0, 0xe0) if g.m[1, h * 256 + 0x40] and g.m[1, h * 256 + 0x41] == ident and g.m[1, h * 256 + 0x42] == subid]


def give(item, on=True):
    a = TREASURES + item // 8
    g.m[a] = g.m[a] | 1 << item % 8 if on else g.m[a] & ~(1 << item % 8) & 0xff


def watch(limit, every=0):
    """Le temps passe, les textes se lisent ; rend les textes vus, les vies vues."""
    seen, lives, t = [], [g.m[HEALTH]], 0
    for f in range(limit):
        g.w(1)
        if g.m[HEALTH] != lives[-1]:
            lives.append(g.m[HEALTH])
            shoot('un coup : %d' % lives[-1])
        if g.m[TEXT_ACTIVE]:
            if g.text not in seen:
                seen.append(g.text)
                t = 0
            t += 1
            if t % 110 == 100:
                shoot('%04x' % g.text)
            if t % 110 == 109:
                g.pb.button('a', 3)
        else:
            t = 0
            if every and f % every == 0:
                shoot('')
            if seen and not g.m[DISABLED] and not g.m[MENU_OFF]:
                g.w(20)
                if not g.m[TEXT_ACTIVE] and not g.m[DISABLED]:
                    break
    return seen, lives


def talk(row, col, facing='up'):
    g.stand(row, col)
    g.hold(facing, 8)
    g.press('a', 20)
    return g.wait_text(60)


def select():
    g.text_through()
    g.text = 0
    g.hold('select', 40)
    g.wait_text(120)
    seen = g.text
    g.w(120)
    return seen


def walks():
    y, x = g.link()
    g.hold('left', 14)
    return g.link() != (y, x)


def play(human, follow):
    global g
    g = Game(lang=LANG)
    g.level(4, 'Ville', LANG)
    for _ in range(5):
        g.text_through()
        g.w(20)
    give(BRACELET)
    give(SWORD)
    give(VINEGAR, False)
    g.m[SWORD_LEVEL] = 3
    g.m[INV_A], g.m[INV_B] = SWORD, 0
    flag(BOTTLE, False)
    flag(FIN, human)
    g.m[MAX_HEALTH] = g.m[HEALTH] = 32
    g.m[FOLLOW] = follow
    g.warp(1, *VILLAGE)
    g.settled()
    g.w(60)
    g.text_through()
    if follow:
        check(len(objects(0xeb, 0x19)) == 1, 'elle suit Link')
    check(talk(4, 2) and g.text == 0x5307, 'Brasia voit la Master Sword (TX_5307)')
    seen, lives = watch(3000, 12)
    if human and not follow:
        check(seen[-1] == 0x5309 and g.has(VINEGAR) and lives == [32] and not flag(SULK), 'sans Marine : « Oups » (%s), il garde la bouteille' % ' '.join('%04x' % t for t in seen))
        check(walks(), 'il marche')
        i = next(i for i in range(18) if g.m[INV_B + i] == VINEGAR)
        g.m[INV_B + i], g.m[INV_B] = g.m[INV_B], VINEGAR
        g.press('b', 20)
        check(g.wait_text(60) and g.text == 0x5ccd and not g.has(VINEGAR), 'il la boit : la salade (%04x)' % g.text)
        g.text_through()
        check(talk(4, 2) and g.text == 0x5a83, 'Brasia n\'en donne plus')
        return g.stop()
    check(seen[-3:] == [0x5308, 0x530a, 0x530b], 'elle le gronde, le tape, s\'en va : ' + ' '.join('%04x' % t for t in seen))
    check(lives == [32, 16, 8, 2], 'trois coups, un demi-cœur : %s' % lives)
    check(not g.has(VINEGAR) and flag(BOTTLE) and flag(SULK) and g.m[FOLLOW] == 0, 'elle a pris la bouteille, elle boude')
    check(not objects(0xe7, 0x0f) and not objects(0xeb, 0x44) and not objects(0xeb, 0x19) and walks(), 'elle est partie, Link marche')
    check(select() == 0x530c, 'Select : il faut la retrouver (TX_530c)')
    shoot('Select')
    g.text_through()
    check(talk(4, 2) and g.text == 0x5a83, 'Brasia est retournée à ses vagues')
    g.text_through()
    # Quinze secondes sans rien faire : pas de bisou ; ni phrase spontanée
    g.text = 0
    g.w(1500)
    check(g.m[HEALTH] == 2 and g.text == 0, 'pas de bisou, elle ne dit rien (%04x)' % g.text)
    # Quitter, recharger (sorti de l'auberge : le point de retour du menu de test est ce menu)
    ts.enter(g, (1, 0x9a, 0x45))
    ts.control(g)
    ts.quit_game(g, 2)
    check(ts.boot(g) and flag(SULK), 'rechargé : elle boude encore')
    g.settled()
    g.text_through()
    # Le bateau, l'Arbre-Passage
    g.warp(1, PIER, 0x35)
    g.settled()
    g.text_through()
    boat = objects(0xed, 0x00)
    check(bool(boat), 'le bateau est là')
    for dy, facing in ((-16, 'down'), (16, 'up')):
        g.text = 0
        g.m[0xd00b], g.m[0xd00d] = g.m[boat[0] + 0x0b] + dy, g.m[boat[0] + 0x0d]
        g.w(4)
        g.face(facing)
        g.press('a', 30)
        if g.text:
            break
    g.w(120)
    check(g.text == 0x530c and not g.m[0xcbcb], 'le bateau : pas sans elle (%04x)' % g.text)
    shoot('le bateau')
    g.text_through()
    check(walks(), 'Link a la main')
    # La plage
    g.warp(1, *BEACH)
    g.settled()
    g.w(40)
    where = objects(0xeb, 0x45) if human else objects(0xe7, 0x10)
    check(len(where) == 1, 'elle est sur la plage')
    shoot('elle boude')
    her = where[0]
    hy, hx = g.m[her + 0x0b], g.m[her + 0x0d]
    looks = []
    for dy, dx, facing in ((0, -18, 'right'), (0, 18, 'left'), (18, 0, 'up'), (-18, 0, 'down')):
        g.m[0xd00b], g.m[0xd00d] = hy + dy, hx + dx
        g.w(12)
        looks.append(g.m[her + 0x34])
        shoot('le dos tourné')
    check(looks[:2] == [1, 0] and (not human or looks[2:] == [3, 2]), 'le dos à Link : %s' % looks)
    g.m[HEALTH] = 2
    g.m[0xd00b], g.m[0xd00d] = hy, hx - 14
    g.w(4)
    g.face('right')
    g.press('a', 12)
    seen, lives = watch(1500, 20)
    g.w(60)
    check(seen == [0x530d, 0x530e], 'ils se réconcilient : ' + ' '.join('%04x' % t for t in seen))
    check(g.m[HEALTH] == g.m[MAX_HEALTH], 'tous ses cœurs (%d)' % g.m[HEALTH])
    check(not flag(SULK) and not objects(0xe7, 0x10) and not objects(0xeb, 0x45), 'elle ne boude plus')
    check(len(objects(0xeb, 0x19)) == g.m[FOLLOW] == follow, 'elle suit Link' if follow else 'elle est dans la tunique')
    shoot('de nouveau là')
    check(walks(), 'Link marche')
    check(select() not in (0, 0x530c), 'Select : elle reparle (%04x)' % g.text)
    g.text_through()
    g.warp(1, *VILLAGE)
    g.settled()
    g.warp(1, *BEACH)
    g.settled()
    g.w(40)
    check(not objects(0xe7, 0x10) and not objects(0xeb, 0x45), 'elle n\'est plus sur la plage')
    g.warp(1, PIER, 0x35)
    g.settled()
    g.text_through()
    boat = objects(0xed, 0x00)
    g.m[0xd00b], g.m[0xd00d] = g.m[boat[0] + 0x0b] + dy, g.m[boat[0] + 0x0d]
    g.w(4)
    g.face(facing)
    g.press('a', 60)
    check(g.text != 0x530c and g.m[0xcbcb], 'le bateau repart (menu $%02x)' % g.m[0xcbcb])
    g.stop()


for part in PARTS:
    play(part != 'mouette', part == 'humaine')
sheet(shots, os.path.join(OUT, 'planche_%s_%s.png' % (PARTS[0], LANG)))
print('%d raté(s)' % len(errors) if errors else 'Tout est bon')
sys.exit(1 if errors else 0)
