"""Audit the bundled data and scores without downloading or loading the model."""
import json
import csv
from baselines import FIELDS, lookup, wrong_entry
from build import ROOT, build

facts = json.loads((ROOT/'facts.json').read_text())
docs = json.loads((ROOT/'documents.json').read_text())
assert [build(e) for e in facts] == docs
assert [e['number'] for e in facts] == list(range(1,119))

def audit(questions, results, modes):
    with (ROOT/questions).open(encoding='utf8') as f:
        qs = list(csv.DictReader(f))
    with (ROOT/results).open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(modes)*len(qs)
    copied = 0
    for i,q in enumerate(qs):
        field = FIELDS.get(q['kind'],q['kind'])
        if q['answer']:
            assert str(facts[int(q['gold'][1:])-1][field]).lower()==q['answer'].lower()
        else:
            assert q['kind']=='none' and not q['gold']
        group = rows[len(modes)*i:len(modes)*(i+1)]
        assert [r['mode'] for r in group]==modes
        for r in group:
            assert all(r[k]==v for k,v in q.items()) and int(r['qid'])==i+1
            pred = ' '.join(r['prediction'].split()).strip(' .,!?:;')
            correct = pred==q['answer'] if field=='symbol' else pred.lower()==q['answer'].lower()
            if not q['answer']:  # only declining is right
                correct = r['prediction'] in ('','No matching document.')
            assert int(r['exact'])==correct
            if r['mode']=='closed':
                assert not (r['source'] or r['passage'] or r['gold_rank'])
            elif r['source']:
                assert r['passage']==docs[int(r['source'][1:])-1]['text']
                assert (r['gold_rank']=='1')==(r['source']==q['gold'])
            if r['mode']=='wrong':
                wrong = wrong_entry(q['gold'],q['kind'])
                assert r['source']==docs[wrong]['id']!=q['gold']
                copied += pred.lower()==str(facts[wrong][field]).lower()
            if r['mode']=='lookup':
                assert (r['prediction'],r['source'])==lookup(q['question'])
    for j in range(len(modes)):
        subset = rows[j::len(modes)]
        for t in dict.fromkeys(r.get('type') for r in subset):
            part = [int(r['exact']) for r in subset if r.get('type')==t]
            print(t or '',subset[0]['mode'],sum(part),'of',len(part),'correct')
    if copied:
        print('wrong repeated the answer of the wrong entry',copied,'times')
    return len(rows)


n = audit('questions.csv','results.csv',['closed','lower','case','wrong','lookup'])
print('\nHarder questions')
n += audit('hard_questions.csv','hard_results.csv',['closed','lower','case','lookup'])
print('Checked',len(docs),'documents and',n,'predictions.')
