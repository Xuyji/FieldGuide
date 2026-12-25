"""Audit the bundled data and scores without downloading or loading the model."""
import json
import csv
from build import ROOT, build

facts = json.loads((ROOT/'facts.json').read_text())
docs = json.loads((ROOT/'documents.json').read_text())
assert [build(e) for e in facts] == docs
assert [e['number'] for e in facts] == list(range(1,119))
with (ROOT/'questions.csv').open() as f:
    qs = list(csv.DictReader(f))
with (ROOT/'results.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 3*len(qs)
fields = dict(by_symbol='name',by_number='name')
for i,q in enumerate(qs):
    idx = int(q['gold'][1:])-1
    field = fields.get(q['kind'],q['kind'])
    assert str(facts[idx][field]).lower()==q['answer'].lower()
    group = rows[3*i:3*i+3]
    assert [r['mode'] for r in group]==['closed','lower','case']
    for r in group:
        assert all(r[k]==v for k,v in q.items()) and int(r['qid'])==i+1
        pred = ' '.join(r['prediction'].split()).strip(' .,!?:;')
        correct = pred==q['answer'] if field=='symbol' else pred.lower()==q['answer'].lower()
        assert int(r['exact'])==correct
        if r['mode']=='closed':
            assert not (r['source'] or r['passage'] or r['gold_rank'])
        elif r['source']:
            assert r['passage']==docs[int(r['source'][1:])-1]['text']
            assert (r['gold_rank']=='1')==(r['source']==q['gold'])
for j in range(3):
    subset = rows[j::3]
    print(subset[0]['mode'],sum(int(r['exact']) for r in subset),'of',len(qs),'exact')
print('Checked',len(docs),'documents and',len(rows),'predictions.')
