"""Test du tuto du contre parfait (code/ages/balladeLecon.s) : Bulle (3:24), la salle d'entraînement (3:2e).

- Link remonte de la 3e profondeur (GLOBALFLAG_BALLADE_CONTRE_PRET) : « Regarde bien ! », un fondu, la salle, Link et
  un Lynel face à face ;
- la démonstration : Link frappe trop tôt (un coup d'épée ordinaire), puis au bon moment : l'image se fige
  (« MAINTENANT ! », le bouton A au-dessus de Link), l'épée sort toute seule, le vrai contre part : le Lynel est
  battu, Link est passé de l'autre côté ;
- à toi : trop tôt, trop tard (aucun cœur perdu), au bout de trois essais le jeu montre encore le moment et attend
  A ; réussi : retour devant Bulle, « Tu as appris le contre parfait ! » ;
- arrêter (B, Select, Start) à tout moment : le contre est appris quand même, aucun menu ne s'ouvre ;
- refaire : l'épée, dans la vitrine de Bulle (« On s'entraîne ? ») ; elle, elle ne demande plus que « On replonge ? » :
  Oui plonge, le quart de cœur encore signalé ;
- ses objets, son anneau, ses cœurs et son point de retour reviennent ; sauvegarder et quitter après ; éteindre
  au milieu ne laisse rien ;
- Bulle et son tuto d'abord, Marine ensuite (balladeBubulle.s) ; Marine qui suit Link attend au club.

Usage : python tools/test_tuto_contre.py DOSSIER_CAPTURES [premier|objets|refaire|sauver|marine ...]   (ROM=chemin)
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from debug_menu import GLOBAL_FLAGS, HEALTH, INV_A, INV_B, MAX_HEALTH, ROOM_FLAGS, TEXT_ACTIVE, Game, sheet

OUT = sys.argv[1]
PARTS = sys.argv[2:] or ['premier', 'objets', 'refaire', 'sauver', 'marine']
os.makedirs(OUT, exist_ok=True)
CLUB, ROOM = (3, 0x24), (3, 0x2e)
LEARNED, READY, SYNCOPE = 0x61, 0x62, 0x65
SWORD_LEVEL, RING = 0xc6b2, 0xc6cb
RESPAWN, DISABLED, MENU_OFF, OPENED = 0xc62b, 0xcc8a, 0xcc02, 0xcbcb
LOADOUT, NO_SCROLL, SIMULATED = 0xc5ba, 0xcc91, 0xcbc3
ITEM_SWORD = 5
END, RATE, LEGEND = 0x5d, 0x71, 0x73             # l'après-jeu ; remonté à bout de souffle ; avec la Master Sword
QUEST, LATER, LATER_TEXT = 0x70, 0x79, 0x5cf3    # il cherche la Master Sword ; « Passe me voir plus tard ! »
FOLLOW = Game.symbol('wBalladeMarineFollow')[1]
EARLY, DEMO, TRY, GUIDED = range(4)                 # la manche
TEXT, PLACE, WAIT, CHARGE, FREEZE, AFTER = range(2, 8)    # l'étape
errors, shots = [], []


def check(ok, what):
    print(('ok   ' if ok else 'RATÉ ') + what, flush=True)
    if not ok:
        errors.append(what)
        print('     ', g.describe())
        g.shot(os.path.join(OUT, 'rate_%02d.png' % len(errors)))


def shoot(label):
    path = os.path.join(OUT, '%s_%02d.png' % (PARTS[0], len(shots)))
    g.shot(path)
    shots.append((path, label))


def flag(n, on):
    a = GLOBAL_FLAGS + n // 8
    g.m[a] = g.m[a] | 1 << n % 8 if on else g.m[a] & ~(1 << n % 8) & 0xff


def master():
    """L'objet de la salle : (manche, étape), ou None"""
    for h in range(0xd2, 0xe0):
        if g.m[1, h * 256 + 0x41] == 0xeb and g.m[1, h * 256 + 0x42] == 0x3a:
            return g.m[1, h * 256 + 0x70], g.m[1, h * 256 + 0x44]


def lynel():
    """Où est le Lynel (x), ou None"""
    for e in g.enemies():
        if g.m[1, e + 1] == 0x0d:
            return g.m[1, e + 0x0d]


def until(what, limit=900, read=True):
    """Attend what() ; lit les textes de Bulle en chemin (A)"""
    t = 0
    for _ in range(limit):
        if what():
            return True
        g.w(1)
        if read and g.m[TEXT_ACTIVE] == 1:
            t += 1
            if t % 45 == 44:
                g.pb.button('a', 3)
        else:
            t = 0
    return False


def kept():
    """Ce que le tuto ne doit pas changer"""
    return {'B': g.m[INV_B], 'A': g.m[INV_A], 'anneau': g.m[RING],
            'retour': bytes(g.m[RESPAWN:RESPAWN + 6]).hex()}


def free():
    """Rien ne reste du tuto"""
    return not (g.m[DISABLED] or g.m[MENU_OFF] or g.m[LOADOUT] or g.m[NO_SCROLL] or g.m[SIMULATED])


def arrive(state=None):
    """Bulle emmène Link dans la salle ; ce qu'il avait en partant"""
    flag(LEARNED, 0)
    flag(READY, 1)
    g.warp(*CLUB, 0x53)
    before = kept()
    check(g.wait_text(200) and g.text & 0xff == 0x34, 'Bulle : « Regarde bien ! »')
    check(until(lambda: g.where() == ROOM), "un fondu, la salle d'entraînement (3:2e)")
    return before


def press_at(distance):
    """Une charge du Lynel ; A à cette distance de Link (None : jamais). Rend le texte de Bulle"""
    until(lambda: master() == (TRY, CHARGE))
    for _ in range(200):
        x = lynel()
        if x is None or master()[1] != CHARGE:
            break
        if distance and x - g.link()[1] == distance:
            g.pb.button('a', 2)
            distance = None
        g.w(1)
    until(lambda: g.m[TEXT_ACTIVE] == 1, 200)
    g.w(4)
    return g.text & 0xff


def back(first):
    """Le retour au club"""
    check(until(lambda: g.where() == CLUB), 'retour au club')
    if first:
        check(g.wait_text(200) and g.text & 0xff == 0x4a, 'Bulle : « Tu as appris le contre parfait ! »')
        g.w(40)
        shoot('« Tu as appris le contre parfait ! »')
        g.text_through()
    g.settled()
    g.w(60)
    check(not g.m[TEXT_ACTIVE] and free(), 'Link est libre, plus rien du tuto')
    check(g.global_flag(LEARNED), 'le contre parfait est appris')


g = Game()
g.level(4, 'Ville')
for _ in range(6):
    g.text_through()
    g.w(20)
start = io.BytesIO()
g.pb.save_state(start)


def fresh():
    start.seek(0)
    g.pb.load_state(start)


def part_first():
    """La première fois : la démonstration, trop tôt, trop tard, l'image figée, réussi"""
    before = arrive()
    until(lambda: g.m[TEXT_ACTIVE])
    check(g.m[INV_A] == ITEM_SWORD and g.m[INV_B] == 0, "l'épée est sur A, rien sur B")
    check(g.link() == (0x38, 0x28) and lynel() == 0x88, 'Link et un Lynel face à face')
    g.w(40)
    shoot('Bulle présente le Lynel')
    life = g.m[HEALTH]
    # trop tôt
    check(until(lambda: master() == (EARLY, AFTER)), 'la démonstration, trop tôt : Link frappe tout seul')
    shoot("Trop tôt : un coup d'épée ordinaire")
    check(lynel() is not None, 'le Lynel est toujours là')
    until(lambda: g.m[TEXT_ACTIVE])
    g.w(4)
    check(g.text & 0xff == 0xfa, 'Bulle : « Trop tôt ! »')
    # au bon moment
    check(until(lambda: master() == (DEMO, FREEZE) and g.m[TEXT_ACTIVE] == 0x80), "l'image se fige : « MAINTENANT ! »")
    x, n = lynel(), 0
    while master()[1] == FREEZE and n < 200:
        g.w(1)
        n += 1
        if n == 20:
            shoot("« MAINTENANT ! », le bouton A")
            check(g.pb.screen.image.convert('RGB').getpixel((0x28, 0x38 + 16 - 0x18 - 4)) != (0, 0, 0), 'le bouton A au-dessus de Link')
    check(60 <= n <= 130, "figée %.1f s, puis Link sort l'épée tout seul" % (n / 60))
    boom = 0
    while lynel() is not None and boom < 60:
        g.w(1)
        boom += 1
    check(boom < 10 and g.link()[1] > x, "BOUM : le Lynel est battu, Link est passé de l'autre côté (x %02x, %d images)" % (g.link()[1], boom))
    g.w(6)
    shoot('BOUM !')
    until(lambda: g.m[TEXT_ACTIVE])
    g.w(40)
    check(g.text & 0xff == 0xfc, 'Bulle : « À toi ! »')
    shoot('« À toi ! »')
    # à toi
    check(press_at(0x24) == 0xfa, 'trop tôt (le Lynel à $24) : Bulle le dit')
    check(press_at(None) == 0xfd, 'pas du tout : « Trop tard ! »')
    shoot('Trop tard')
    check(g.m[HEALTH] == life, 'aucun cœur perdu')
    check(press_at(None) == 0xfd, 'un troisième raté')
    check(until(lambda: master() == (GUIDED, FREEZE) and g.m[TEXT_ACTIVE] == 0x80), "au bout de trois, l'image se fige")
    g.w(150)
    check(master() == (GUIDED, FREEZE), 'elle attend A')
    g.pb.button('a', 3)
    check(until(lambda: lynel() is None, 30), 'A : BOUM')
    until(lambda: g.m[TEXT_ACTIVE])
    g.w(4)
    check(g.text & 0xff == 0xfc, 'Bulle : « À toi ! »')
    check(press_at(0x10) == 0xfe, 'tout seul, au bon moment : « Tu as tout compris ! »')
    g.w(40)
    shoot('Réussi')
    back(True)
    check(kept() == before, 'ses objets, son anneau, son point de retour : comme avant %s' % (kept(),))


def part_items():
    """Des objets sans épée, un anneau qui transforme Link, l'épée à rayons ; arrêter à chaque moment, par chaque bouton"""
    moments = (('b', lambda: master() == (EARLY, CHARGE)), ('select', lambda: master() == (DEMO, FREEZE) and g.m[TEXT_ACTIVE] == 0x80),
               ('start', lambda: master() == (TRY, WAIT)), ('select', lambda: master() == (TRY, CHARGE) and lynel() < 0x50),
               ('start', lambda: master() == (TRY, CHARGE) and lynel() < 0x50), ('b', lambda: master() == (TRY, PLACE)))
    for n, (button, moment) in enumerate(moments):
        fresh()
        g.m[INV_B], g.m[INV_A] = 0x11, 0x16
        g.m[RING] = (0xff, 0x2a)[n % 2]          # (rien, ou l'anneau d'Octorok)
        g.m[SWORD_LEVEL] = 1 + n % 2
        g.m[HEALTH] = g.m[MAX_HEALTH] - (n % 2) * 5
        g.w(10)
        check((g.m[1, 0xd001] != 0) == (n % 2 == 1), 'au village : %s' % ('Link en Octorok' if n % 2 else 'Link'))
        before = arrive()
        check(until(moment, 2500), 'le moment %d' % (n + 1))
        check(g.m[1, 0xd001] == 0, "Link n'est pas transformé")
        g.pb.button(button, 4)
        g.w(3)
        back(True)
        check(g.m[OPENED] == 0, 'arrêté avec %s : aucun menu' % button)
        check(kept() == before, "ses objets, son anneau, son point de retour : comme avant %s" % (kept(),))


def ask(want):
    """Parler à Bulle ; choisir la réponse want ; rend les textes"""
    g.stand(5, 3)
    g.face('up')
    g.press('a', 20)
    index = g.text & 0xff
    g.wait_until(lambda: g.options_shown() == 2, 200)
    g.w(60)
    check(index == 0xe6 and g.options_shown() == 2, 'Bulle : « On replonge ? » Oui, Non')
    if want:
        shoot('« On replonge ? » Oui, Non')
    g.choose(want, 2)
    g.w(30)


def showcase(want):
    """La vitrine à l'épée ; want : la réponse à « On s'entraîne ? »"""
    g.stand(4, 2)
    g.face('up')
    g.press('a', 20)
    g.wait_until(lambda: g.options_shown() == 2, 200)
    g.w(60)
    check(g.text == 0x5cff and g.options_shown() == 2, "la vitrine à l'épée : « On s'entraîne ? » (%04x)" % g.text)
    if want == 0:
        shoot("La vitrine à l'épée")
    g.choose(want, 2)
    g.w(30)


def part_again():
    """La vitrine à l'épée : rien avant 3 m ; puis le tuto ; et Bulle : Oui, Non"""
    g.warp(*CLUB, 0x53)
    g.w(60)
    g.text_through()
    g.stand(4, 2)
    g.face('up')
    g.press('a', 40)
    check(g.text == 0x5bff and g.m[TEXT_ACTIVE], "la vitrine à l'épée, avant 3 m : « Plonge à 3 m ! » (%04x)" % g.text)
    g.w(60)
    shoot("La vitrine à l'épée, avant 3 m")
    g.text_through()
    g.w(30)
    check(g.where() == CLUB and not g.m[DISABLED], 'Link reste au club')
    flag(LEARNED, 1)
    flag(READY, 1)
    flag(0x5a, 1)           # la planche de surf
    g.m[0xc6bf] |= 0x04
    g.warp(*CLUB, 0x53)
    g.w(60)
    before = kept()
    showcase(1)
    check(g.where() == CLUB and not g.m[DISABLED] and not g.m[TEXT_ACTIVE], 'Non : rien')
    showcase(0)
    check(until(lambda: g.where() == ROOM), 'Oui : la salle')
    g.m[SWORD_LEVEL] = 3    # (ses rayons partent, le cœur plein)
    check(until(lambda: master() == (TRY, WAIT), 2500), 'avec la Master Sword, la démonstration va au bout')
    check(press_at(0x10) == 0xfe, 'le contre avec la Master Sword')
    back(False)
    check(kept() == before, 'ses objets, son point de retour : comme avant')
    ask(1)
    check(g.text & 0xff == 0xe3 and g.where() == CLUB, 'Non : « Quand tu veux ! »')
    g.text_through()
    g.m[SWORD_LEVEL] = 1
    g.m[ROOM_FLAGS[5] + 0xd2] = 0
    ask(0)
    if g.where() == CLUB and g.m[TEXT_ACTIVE]:
        check(g.text & 0xff == 0xe5, 'Oui, le quart de cœur de 3 m encore là : Marine le signale (TX_5be5)')
        for _ in range(40):
            if g.options_shown():
                break
            g.press('a', 10)
        g.choose(0, 2)
    check(until(lambda: g.where() == (5, 0xd0), 300), 'Oui : la Fosse')


def part_save():
    """Sauvegarder et quitter après ; éteindre au milieu"""
    from test_sauver import boot, control, quit_game
    g.m[INV_B], g.m[INV_A] = 0x11, 0x16
    before = arrive()
    until(lambda: master() == (TRY, CHARGE), 2500)
    check(g.m[LOADOUT] == 2, 'ses objets gardés de côté (wBalladeLoadout)')
    g.pb.button('b', 4)
    back(True)
    quit_game(g, 2)
    boot(g)
    check(control(g), 'sauvegarder et quitter, revenir : on joue')
    check(kept() == before and free(), 'comme avant %s' % (kept(),))
    # éteindre au milieu (A, B, Start et Select : le jeu redémarre), rouvrir le fichier
    flag(READY, 1)
    arrive()
    until(lambda: master() == (TRY, CHARGE), 2500)
    for k in ('a', 'b', 'start', 'select'):
        g.pb.button_press(k)
    g.w(3)
    for k in ('a', 'b', 'start', 'select'):
        g.pb.button_release(k)
    g.w(60)
    check(g.where() != ROOM and master() is None, 'redémarré au milieu du tuto')
    boot(g)
    check(control(g), 'le fichier rouvre : on joue')
    check(kept() == before and free(), 'comme à la sauvegarde %s' % (kept(),))


def said(limit=2500, look=None):
    """Les textes du club, dans l'ordre, jusqu'à ce que Link soit libre ; une image du texte look"""
    seen, quiet = [], 0
    for _ in range(limit):
        g.w(1)
        if g.m[TEXT_ACTIVE]:
            if g.text not in seen:
                seen.append(g.text)
                if g.text == look:
                    g.w(45)
                    shoot('« Passe me voir plus tard ! »')
            if _ % 30 == 0:
                g.pb.button('a', 3)
        quiet = 0 if g.m[TEXT_ACTIVE] or g.m[DISABLED] or g.m[MENU_OFF] else quiet + 1
        if quiet > 200:
            break
    return seen


def part_marine():
    """Bulle emmène Link au tuto quand il plonge pour le plaisir. S'il cherche la Master Sword, ou s'il la rapporte,
    Marine parle d'abord, et Bulle dit seulement « Passe me voir plus tard » : le tuto commence quand on lui parle.
    Marine qui suit Link attend au club"""
    fresh()
    flag(RATE, 1)
    g.m[SWORD_LEVEL] = 1
    arrive()
    until(lambda: master() == (TRY, WAIT), 2500)
    g.pb.button('b', 4)
    until(lambda: g.where() == CLUB)
    seen = said()
    check(seen[:2] == [0x5b4a, 0x5ce3], 'à bout de souffle : le tuto, puis Marine encourage Link (%s)' % names(seen))
    check(free(), 'Link est libre')
    for what, mark, sword, words in (('il la cherche, à bout de souffle', RATE, 1, [0x5ce3]),
                                     ('il la rapporte', LEGEND, 3, [0x5ce5, 0x5ce6, 0x5ce7])):
        fresh()
        flag(QUEST, 1)
        flag(mark, 1)
        flag(LEARNED, 0)
        flag(READY, 1)
        flag(LATER, 0)
        g.m[SWORD_LEVEL] = sword
        g.warp(*CLUB, 0x53)
        seen = said(look=LATER_TEXT)
        check(seen == words + [LATER_TEXT], '%s : Marine, puis « Passe me voir plus tard ! » (%s)' % (what, names(seen)))
        check(free() and g.where() == CLUB and not g.global_flag(LEARNED), 'Link est libre, au club, sans le tuto')
        g.warp(*CLUB, 0x53)
        check(not said(), 'il revient : Bulle ne le redit pas')
        g.stand(5, 3)
        g.face('up')
        g.press('a', 20)
        check(g.wait_text(200) and g.text == 0x5b34, 'il lui parle : « Regarde bien ! »')
        check(until(lambda: g.where() == ROOM), "la salle d'entraînement")
        until(lambda: master() == (TRY, WAIT), 2500)
        g.pb.button('b', 4)
        back(True)
    fresh()
    flag(END, 1)
    g.m[FOLLOW] = 1
    arrive()
    until(lambda: g.m[TEXT_ACTIVE])
    check(not follower(), "Marine qui suit Link n'est pas dans la salle")
    until(lambda: master() == (TRY, WAIT), 2500)
    g.pb.button('b', 4)
    back(True)
    check(follower() and g.m[FOLLOW] == 1, 'elle est au club, elle suit toujours Link')


def names(texts):
    return ' '.join('%04x' % t for t in texts)


def follower():
    """Marine qui suit Link (INTERAC_BALLADE_CREUSE $19) est-elle là"""
    return any(g.m[1, h * 256 + 0x41] == 0xeb and g.m[1, h * 256 + 0x42] == 0x19 for h in range(0xd2, 0xe0))


for name, part in (('premier', part_first), ('objets', part_items), ('refaire', part_again), ('sauver', part_save),
                   ('marine', part_marine)):
    if name in PARTS:
        print('---', name)
        fresh()
        part()
sheet(shots, os.path.join(OUT, 'tuto_%s.png' % PARTS[0]), 4)
print()
print('Tout est bon.' if not errors else '%d problème(s) : %s' % (len(errors), '; '.join(errors)))
sys.exit(1 if errors else 0)
