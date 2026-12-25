"""Local question answering and paired evaluation. Run python guide.py --help."""
import argparse
import csv
import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from baselines import FACTS, lookup, wrong_entry
from fixes import answerable, correct

ROOT = Path(__file__).resolve().parent
DOCS = json.loads((ROOT/'documents.json').read_text(encoding='utf8'))
MODES = ('closed', 'lower', 'case')
REV = '0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab'


def tokens(text, preserve=False):
    words = re.findall(r'[A-Za-z]+|[0-9]+', text)
    return [w if preserve and len(w) <= 2 else w.lower() for w in words]


class BM25:
    def __init__(self, preserve):
        self.preserve = preserve
        self.counts = [Counter(tokens(d['text'], preserve)) for d in DOCS]
        self.mean = sum(c.total() for c in self.counts) / len(DOCS)
        df = Counter(w for c in self.counts for w in c)
        self.idf = {w: math.log(1 + (len(DOCS)-n+.5)/(n+.5)) for w,n in df.items()}

    def rank(self, question):
        query = tokens(question, self.preserve)

        def score(c):
            norm = 1.5 * (.25 + .75*c.total()/self.mean)
            return sum(self.idf[w]*2.5*c[w]/(c[w]+norm) for w in query if w in c)

        ranked = sorted(zip(map(score,self.counts), range(len(DOCS))), reverse=True,
                        key=lambda pair: pair[0])
        return [DOCS[i] for s,i in ranked if s > 0]


INDEX = {mode: BM25(mode=='case') for mode in MODES[1:]}


class Guide:
    def __init__(self):
        torch.set_num_threads(4)
        path = os.getenv('GUIDE_MODEL')
        opts = {} if path else {'revision': REV}
        self.tokenizer = AutoTokenizer.from_pretrained(path or 'google/flan-t5-small', **opts)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(
            path or 'google/flan-t5-small', use_safetensors=True, **opts).eval()

    def ask(self, question, mode):
        if mode == 'fixed':
            question = correct(question)
            ranked = INDEX['lower'].rank(question)
            if ranked and not answerable(question, FACTS[DOCS.index(ranked[0])]):
                ranked = []
        else:
            ranked = INDEX[mode].rank(question) if mode != 'closed' else []
        if mode != 'closed' and not ranked:
            return 'No matching document.', ranked
        return self.generate(question, ranked[0] if ranked else None), ranked

    @torch.inference_mode()
    def generate(self, question, doc=None):
        context = 'Context: '+doc['text']+'\n' if doc else ''
        prompt = f'{context}Question: {question}\nShort answer:'
        inputs = self.tokenizer(prompt, return_tensors='pt')
        if inputs.input_ids.shape[1] > 512:
            raise ValueError('Please enter a shorter question.')
        ids = self.model.generate(**inputs, max_new_tokens=16, do_sample=False, num_beams=1)
        return self.tokenizer.decode(ids[0], skip_special_tokens=True).strip()


def normalize(s, kind):

    s = ' '.join(s.split()).strip(' .,!?:;')
    return s if kind == 'symbol' else s.lower()


def evaluate(guide, questions, results, modes):
    rows = []
    with (ROOT/questions).open(encoding='utf8') as f:
        for i,item in enumerate(csv.DictReader(f),1):
            for mode in modes:
                if mode == 'wrong':
                    ranked = [DOCS[wrong_entry(item['gold'], item['kind'])]]
                    output = guide.generate(item['question'], ranked[0])
                elif mode == 'lookup':
                    output, source = lookup(item['question'])
                    ranked = [d for d in DOCS if d['id'] == source]
                else:
                    output, ranked = guide.ask(item['question'], mode)
                ids = [d['id'] for d in ranked]
                rank = ids.index(item['gold'])+1 if item['gold'] in ids else 0
                if item['answer']:
                    hit = normalize(output,item['kind']) == normalize(item['answer'],item['kind'])
                else:  # no answer in the collection, so only declining is right
                    hit = output in ('', 'No matching document.')
                rows.append(dict(qid=i, **item, mode=mode, prediction=output, exact=int(hit),
                                 source=ids[0] if ids else '', gold_rank=rank or '',
                                 passage=ranked[0]['text'] if ranked else ''))
    with (ROOT/results).open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    for mode in modes:
        subset = [r for r in rows if r['mode']==mode]
        n = len(subset)
        print(mode, 'EM', sum(r['exact'] for r in subset)/n)
        if mode in INDEX:
            print('Hit@1', sum(r['gold_rank']==1 for r in subset)/n,
                  'MRR', sum(1/r['gold_rank'] for r in subset if r['gold_rank'])/n,
                  'EM with gold source',sum(r['exact'] and r['gold_rank']==1 for r in subset)/n)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question', nargs='?', default='What is the atomic number of tungsten?')
    parser.add_argument('--evaluate', action='store_true', help='Regenerate the result files')
    args = parser.parse_args()
    guide = Guide()
    if args.evaluate:
        evaluate(guide, 'questions.csv', 'results.csv', MODES+('wrong', 'lookup', 'fixed'))
        print('\nHarder questions')
        evaluate(guide, 'hard_questions.csv', 'hard_results.csv', MODES+('lookup', 'fixed'))
        print('\nFresh questions')
        evaluate(guide, 'fresh_questions.csv', 'fresh_results.csv', MODES+('lookup', 'fixed'))
    else:
        for mode in MODES+('fixed',):
            answer, docs = guide.ask(args.question,mode)
            print(f'\n{mode} | {answer}')
            if docs:
                d = docs[0]
                print(f"Context [{d['id']}] {d['title']} (documents.json)\n{d['text']}\n{d['link']}")
