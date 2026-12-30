"""Vérifie les textes du jeu, dans les cinq langues (story/textes.en.yaml en anglais, story/textes.yaml en français,
story/langues/<langue>/textes.txt pour les autres ; tools/traduire.py verifier les regarde de plus près) :

- chaque ligne tient dans la boîte (16 caractères dans l'inventaire, 20 ailleurs : les lettres y sont
  resserrées et les lignes recoupées par oracles-disasm/tools/build/tightText.py) ;
- toutes les langues ont exactement les mêmes textes dans nos groupes ($5a à $5c, $53) ;
- pas de caractère absent de la police du jeu.

Usage : python tools/check_text.py
"""
import os
import re
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import langue  # noqa: E402
import traduire  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMANDS = re.compile(r'\\(stop|opt|col|pos|sfx|wait|speed|slow|charsfx|heartpiece|jump|cmd\w*|n\b)(\([^)]*\))?')
FILES = {'en': 'textes.en.yaml', 'fr': 'textes.yaml'}


def ours(doc):
    return {e['name'] for g in doc['groups'] if g['group'] in (0x5a, 0x5b, 0x5c, 0x53) for e in g['data']}


def main():
    bad = 0
    docs = {}
    for name in langue.CODES:
        if name in FILES:
            doc = docs[name] = yaml.safe_load(open(os.path.join(ROOT, 'story', FILES[name]), encoding='utf-8'))
        else:
            doc = docs[name] = traduire.document(name)
        letters = langue.letters()
        for group in doc['groups']:
            for entry in group['data']:
                for line in entry['text'].split('\n'):
                    # Un choix (\opt()) : le curseur prend une case (sinon, en bout de ligne, il
                    # recouvre la première lettre du choix : « Kanalet »)
                    visible = COMMANDS.sub('', line.replace('\\opt()', '>')).replace('\\Link', 'X' * 5)
                    # Les boutons A et B font 2 caractères à l'écran
                    visible = visible.replace('\\abtn', 'AA').replace('\\bbtn', 'BB')
                    # Une icône d'objet (\item) aussi
                    visible = re.sub(r'\\item\([^)]*\)', 'II', visible)
                    # Le cœur (\heart) : un caractère
                    visible = visible.replace('\\heart', '#')
                    # Une flèche aussi
                    visible = re.sub(r'\\(up|down|left|right)\b', '#', visible)
                    # Le cochon (\pig) : deux
                    visible = visible.replace('\\pig', '##')
                    # Un texte appelé (\call : nos petits nombres, 2 chiffres) ; \num1, \num2 : 3 chiffres
                    visible = re.sub(r'\\call\([^)]*\)', 'NN', visible)
                    visible = visible.replace('\\num1', 'NNN').replace('\\num2', 'NNN')
                    # Seuls les textes de l'inventaire (objets, anneaux) ont encore des lettres de 8
                    # pixels ; ailleurs, tightText.py mesure la vraie largeur et arrête la compilation
                    # (les autres langues que le français et l'anglais, et une ligne de choix : plus serrées)
                    tight = name not in FILES or line.count('\\opt()') == 3
                    if len(visible) > (16 if group['group'] in (0x09, 0x30) else 22 if tight else 20):
                        print('%s %s : %d caractères : %s' % (name, entry['name'], len(visible), line))
                        bad += 1
                    odd = {c for c in visible if ord(c) > 126 and c not in letters}
                    if odd:
                        print('%s %s : pas dans la police : %s' % (name, entry['name'], ''.join(odd)))
                        bad += 1
    every = set().union(*map(ours, docs.values()))
    for name, doc in docs.items():
        for n in sorted(every - ours(doc)):
            print('%s : manque en %s' % (n, langue.NAMES[name]))
            bad += 1
    print('ok' if not bad else '%d problème(s)' % bad)
    sys.exit(1 if bad else 0)


main()
