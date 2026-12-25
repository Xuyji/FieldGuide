"""Correct misspelled element names, and decline questions the collection cannot answer."""
import re
from string import ascii_lowercase

from baselines import FACTS
from build import build

NAMES = {e['name'].lower() for e in FACTS}
VOCABULARY = {w.lower() for e in FACTS for w in re.findall(r'[A-Za-z]+', build(e)['text'])}
# Words that ask for one of the four facts in every entry. Any other wording is declined.
PROPERTY_WORDS = set('''number protons position order count counted z
    symbol abbreviation abbreviate abbreviated letter letters code write shorten stand stands
    period row rows line
    phase state solid liquid gas gaseous form conditions'''.split())


def misspellings(name):
    """Neighboring letters swapped. Longer names also with one letter missing, wrong or added."""
    found = {name[:i]+name[i+1]+name[i]+name[i+2:] for i in range(len(name)-1)}
    if len(name) >= 6:  # in short names these are often real words, such as cold for gold
        for i in range(len(name)+1):
            found |= {name[:i]+name[i+1:]}
            found |= {name[:i]+c+name[j:] for c in ascii_lowercase for j in (i, i+1)}
    return found


# shortcut: one mistake per name, use a general edit distance if two become common
TYPOS = {}
for _name in sorted(NAMES):
    for _typo in misspellings(_name)-VOCABULARY:
        TYPOS[_typo] = None if _typo in TYPOS else _name  # None: could be two elements


def correct(question):
    return re.sub(r'[A-Za-z]+', lambda m: TYPOS.get(m[0].lower()) or m[0], question)


def answerable(question, element):
    """True if the question identifies the element and asks for something its entry contains."""
    words = re.findall(r'[A-Za-z]+|[0-9]+', question)
    lower = {w.lower() for w in words}
    if element['name'].lower() in lower:
        return bool(PROPERTY_WORDS & lower)
    symbols = words[1:]  # In and As can start a sentence
    if not {'symbol', 'element'} & lower:
        symbols = [w for w in symbols if w != 'I']  # the pronoun, not iodine
    return str(element['number']) in words or element['symbol'] in symbols


if __name__ == '__main__':
    iron, iodine = FACTS[25], FACTS[52]
    assert correct('Is Tugnsten or godl a solid?') == 'Is tungsten or gold a solid?'
    assert correct('A cold lead pipe in the sink') == 'A cold lead pipe in the sink'
    assert answerable('What is the symbol for iron?', iron)
    assert answerable('Which element has 26 protons?', iron)
    assert not answerable('What is the melting point of iron?', iron)
    assert not answerable('What is the symbol for vibranium?', iron)
    assert not answerable('How do I reset my password?', iodine)
    assert answerable('Which element has the symbol I?', iodine)
    print('All checks passed.')
