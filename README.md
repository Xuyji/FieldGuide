# Field Guide
A small retrieval-augmented question answering system for the periodic table.

[![Audit](https://github.com/Xuyji/FieldGuide/actions/workflows/audit.yml/badge.svg)](https://github.com/Xuyji/FieldGuide/actions/workflows/audit.yml)

## Results

A small language model (FLAN-T5-small) answered 30 questions with and without a search for the right entry. Two comparisons show what the search and the model each add. An answer counts only if it matches exactly.

| Setup | Correct answers |
|---|---|
| Model alone | 0 of 30 |
| Model with an unrelated entry | 0 of 30 |
| Model with search, lowercase | **26 of 30** |
| Model with search, short tokens keep case | **26 of 30** |
| Fixed lookup rules, no model | **30 of 30** |

For example, asked "What element has 47 protons?", the model alone says "helium". With the entry for silver in front of it, it says "Silver".

- **Simple rules beat the model.** For questions this regular, a language model is not needed. I wrote the rules knowing the questions, and new wording breaks them, as shown below.
- **The right entry matters, not just more text.** With an unrelated entry the model got nothing right, and 25 times it repeated that entry's answer. It mostly trusts whatever it is given.
- All four misses with search happened with the right entry in the prompt, so the search was not the problem. For bromine the model said "gas" although the entry says liquid. One miss is only a matter of form: "period 2" instead of "2".
- Both searches found the right entry first every time and gave the same answers. These questions are too easy for the search to show a difference.
- This is a small test with short, uniform entries.

### Harder questions

I wrote 80 more questions and committed them before running anything. The model, the search and the rules stayed the same.

| Question type | Model with search | Fixed rules |
|---|---|---|
| New wording | 14 of 30 | 16 of 30 |
| Misspelled element name | 1 of 20 | 0 of 20 |
| No answer in the data, so it should decline | 1 of 30 | **28 of 30** |

- **New wording hurts both.** The search still found the right entry for 28 of 30, but the model often misread it.
- **One typo breaks the search.** It matches whole words, so "oxgyen" finds the entry for hydrogen.
- **The model almost never declines.** Asked "Is lead poisonous?", it says "no". Nothing in the program tells it that it may decline. The rules usually fail by staying silent, which is safer.

The table shows the lowercase search. The other search scored the same, except for one more misspelled question.

### Two fixes, tested on fresh questions

The program now corrects misspelled element names, and declines when a question names no known element or asks for something the entries do not contain. I designed both fixes on the questions above, froze the code, then wrote 90 new questions and ran them once.

| Question type | Before | With both fixes | Fixed rules, no model |
|---|---|---|---|
| New wording | **11 of 30** | 8 of 30 | 21 of 30 |
| Misspelled, random typos | 2 of 30 | **26 of 30** | 0 of 30 |
| Should decline | 0 of 30 | **26 of 30** | 27 of 30 |
| All | 13 of 90 | **60 of 90** | 48 of 90 |

- **Declining has a price.** It refused 7 fair questions with new wording, and 3 of those were answered correctly before.
- **The language model is now the weakest part.** Given the same spelling correction, the fixed rules get 76 of 90. I calculated that afterwards.
- **The model cannot judge what it knows.** Asked whether a question could be answered from the entry, it said no every time, so a word list decides instead.

[REPORT.md](REPORT.md) explains the method, the misses and the limits. All answers are in [results.csv](results.csv), [hard_results.csv](hard_results.csv) and [fresh_results.csv](fresh_results.csv). Report.docx is the first version of the report, without the comparisons, the later questions and the fixes.

## Run the project

Clone or download the repository, then open a terminal in its folder. Python 3.12 on a CPU was used for testing. In Windows PowerShell run

    python audit.py
    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe guide.py "Which element has the symbol Sn?"
    .\.venv\Scripts\python.exe guide.py --evaluate

On macOS or Linux use python3 and .venv/bin/python. The first model run downloads Google's FLAN-T5-small checkpoint from Hugging Face (about 308 MB for weights). No paid key is needed. For a local copy set GUIDE_MODEL to the checkpoint directory, including tokenizer files, before running. Example in PowerShell

    $env:GUIDE_MODEL = "C:\models\flan-t5-small"

The tested environment used Python 3.12.1, PyTorch 2.15.0+cpu, Transformers 4.48.3, Tokenizers 0.21.4, huggingface-hub 0.36.2 and safetensors 0.8.0. The torch range allows other CPU builds. Numerical differences can affect decoding. Model weights SHA-256 was 495fa51e204676f1a857a9fc13c4c89f3f5ba9f480b898cebca02add25e6d749.

## Read the output

The four answers use the same generator. Closed runs without context. Lower uses BM25 after lowercasing. Case keeps short tokens case sensitive. Fixed is lower with the spelling correction and the option to decline. Each retrieval answer shows the local source ID, text and an optional background link. The evaluation adds wrong, which gives the model an unrelated entry, and lookup, which answers with the rules in baselines.py and no model. Only the local passage goes into the model. Check the passage before trusting the answer. Limit questions to one element and one of the four properties. An unrelated question can still match common words.

The evaluation command overwrites all three result files. Run git diff to compare with the saved run. Run python audit.py to check saved scores and source texts using only the standard library. GitHub runs it on every push. An empty gold_rank means no ranked gold passage or no retrieval. questions.csv contains the single relevant document ID and expected answer for each question. In hard_questions.csv and fresh_questions.csv both are empty when the collection has no answer. The evaluator never sends those labels to the model. It uses them to score answers and to pick the unrelated entries.

## Collection and provenance

facts.json contains selected factual fields from Bowserinator's Periodic Table JSON, records 1 through 118. The upstream JSON had SHA-256 e34d5ea4c20c3fd5c51cef52360d1527e4fbdcaebc141f3b74f4dabd3d910638. No article summaries or images were used. That data is licensed under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), so facts.json and documents.json, which are adapted from it, are shared under the same license. Source links are inherited from the data. The phase field follows the dataset, including predictions for some heavy elements. It is not a complete scientific reference.

https://github.com/Bowserinator/Periodic-Table-JSON
https://raw.githubusercontent.com/Bowserinator/Periodic-Table-JSON/master/PeriodicTableJSON.json

Run python build.py to regenerate documents.json from the included snapshot. To extend this experiment, add fresh questions and judgments before running evaluation. Use a separate test set if tuning prompts. See [the report](REPORT.md) for scoring rules, limitations and references. Model card and license (Apache 2.0)

https://huggingface.co/google/flan-t5-small
