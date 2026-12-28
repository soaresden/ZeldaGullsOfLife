"""Vérifie les textes du jeu (story/textes.yaml en français, story/textes.en.yaml en anglais) :

- chaque ligne tient dans la boîte (16 caractères dans l'inventaire, 20 ailleurs : les lettres y sont
  resserrées et les lignes recoupées par oracles-disasm/tools/build/tightText.py) ;
- les deux langues ont exactement les mêmes textes dans notre groupe ($5a) ;
- pas de caractère absent de la police du jeu.

Usage : python tools/check_text.py
"""
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMANDS = re.compile(r'\\(stop|opt|col|pos|sfx|wait|speed|slow|heartpiece|jump|cmd\w*|n\b)(\([^)]*\))?')
# Lettres accentuées de la police du jeu (version US). Les autres (ô...) ne s'affichent pas :
# écrire sans l'accent (« coté »).
FONT_EXTRA = set('ÀÂÄÆÇÈÉÊËÎÏÑÖŒÙÛÜàâäæçèéêëîïñöœùûü')
FILES = ('textes.yaml', 'textes.en.yaml')


def ours(doc):
    return {e['name'] for g in doc['groups'] if g['group'] in (0x5a, 0x5b) for e in g['data']}


def main():
    bad = 0
    docs = {}
    for name in FILES:
        doc = docs[name] = yaml.safe_load(open(os.path.join(ROOT, 'story', name), encoding='utf-8'))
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
                    # Un texte appelé (\call : nos petits nombres, 2 chiffres) ; \num1, \num2 : 3 chiffres
                    visible = re.sub(r'\\call\([^)]*\)', 'NN', visible)
                    visible = visible.replace('\\num1', 'NNN').replace('\\num2', 'NNN')
                    # Seuls les textes de l'inventaire (objets, anneaux) ont encore des lettres de 8
                    # pixels ; ailleurs, tightText.py mesure la vraie largeur et arrête la compilation
                    if len(visible) > (16 if group['group'] in (0x09, 0x30) else 20):
                        print('%s %s : %d caractères : %s' % (name, entry['name'], len(visible), line))
                        bad += 1
                    odd = {c for c in visible if ord(c) > 126 and c not in FONT_EXTRA}
                    if odd:
                        print('%s %s : pas dans la police : %s' % (name, entry['name'], ''.join(odd)))
                        bad += 1
    fr, en = (ours(docs[n]) for n in FILES)
    for n in sorted(fr ^ en):
        print('%s : seulement en %s' % (n, 'français' if n in fr else 'anglais'))
        bad += 1
    print('ok' if not bad else '%d problème(s)' % bad)
    sys.exit(1 if bad else 0)


main()
