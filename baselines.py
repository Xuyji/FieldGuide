"""Two comparisons for the evaluation. Neither one needs the language model to be loaded."""
import json
import re

from build import ROOT

FACTS = json.loads((ROOT/'facts.json').read_text(encoding='utf8'))
FIELDS = dict(by_symbol='name', by_number='name')  # the other question kinds are field names
KEYWORDS = dict(symbol={'symbol', 'abbreviated'}, phase={'phase', 'state', 'solid', 'liquid', 'gas'},
                period={'period', 'row'}, number={'number', 'protons'})


def lookup(question):
    """Answer from facts.json with fixed rules. Returns (answer, document ID), or two empty strings."""
    words = re.findall(r'[A-Za-z]+|[0-9]+', question)
    lower = {w.lower() for w in words}
    for e in FACTS:
        if e['name'].lower() in lower:
            field = next((f for f,k in KEYWORDS.items() if k & lower), None)
            return (str(e[field]), f"E{e['number']:03}") if field else ('', '')
    for e in FACTS:
        # The first word is skipped because In and As can start a sentence.
        if str(e['number']) in words or e['symbol'] in words[1:]:
            return e['name'], f"E{e['number']:03}"
    return '', ''


def wrong_entry(gold, kind):
    """Index of an unrelated entry: half the table away, then the next one with a different answer."""
    i, field = int(gold[1:])-1, FIELDS.get(kind, kind)
    return next(j for j in ((i+59+n) % len(FACTS) for n in range(len(FACTS)))
                if FACTS[j][field] != FACTS[i][field])
