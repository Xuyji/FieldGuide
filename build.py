"""Build one short, independently searchable document per element."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def build(e):
    name = e['name']
    body = (f"{name} has atomic number {e['number']}. "
            f"The chemical symbol for {name} is {e['symbol']}. "
            f"{name} is in period {e['period']} of the periodic table. "
            f"The phase of {name} is {e['phase'].lower()}.")
    return dict(id=f"E{e['number']:03}", title=name, text=body, link=e['source'])

if __name__ == '__main__':
    facts = json.loads((ROOT/'facts.json').read_text(encoding='utf8'))
    docs = [build(e) for e in facts]
    (ROOT/'documents.json').write_text(json.dumps(docs, indent=2), encoding='utf8')
