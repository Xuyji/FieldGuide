# Can a small model read the periodic table?

Ask FLAN-T5-small which element has 47 protons and it answers “helium.” Give it a short entry for silver and it answers “Silver.” That change gets at the main question of this project. How much does a small language model gain from looking up one document before it answers?

Across 30 questions, the model went from zero exact matches on its own to 26 with retrieval. A lookup with fixed rules and no model got all 30. The four misses were especially useful because the correct entry was in front of the model every time. They show where an answer can go wrong even after the search succeeds.

## Building the collection

Field Guide uses 118 documents, one per element from hydrogen through oganesson. I chose the periodic table because it lets me ask a question in either direction. Looking up the symbol for tin and working backward from Sn to tin use the same fact, but the search terms are quite different.

The build script takes the name, atomic number, symbol, period and phase from Bowserinator’s Periodic Table JSON [1] and writes four sentences for each element. It keeps a link for further reading. The summaries on the linked pages never enter the model. Here is the entire entry for silver.

> “Silver has atomic number 47. The chemical symbol for Silver is Ag. Silver is in period 5 of the periodic table. The phase of Silver is solid.”

*Document E047 from [documents.json](documents.json)*

## How a question becomes an answer

Field Guide uses retrieval-augmented generation (RAG) [2]. A BM25 search [3] ranks the entries by the words and numbers they share with the question. A rare match like “47” counts more than “element.” The highest-ranked entry goes into the prompt as context. Google’s FLAN-T5-small [4, 5] then generates a short answer on the CPU.

The program attaches the entry’s ID, passage and background link itself. That choice makes the citation easy to check. It tells the reader exactly what the model saw, even when the model contradicts it.

## Testing the effect of retrieval

The test set contains 30 questions about 28 elements. Each question has one expected answer and one relevant document ID. Five questions ask for each of four properties. The other ten give a number or symbol and ask for the element’s name. The search index contains only document text. The answer key stays outside the prompt.

### Three runs per question

The first run used just the question followed by “Short answer:”. The second added the top BM25 entry after lowercasing the search terms and index. The third kept the capitalization of tokens up to two characters long. I wanted to see whether treating In and in as different terms would help with indium. All three runs used the same model, greedy decoding and a limit of 16 new tokens. BM25 used k₁ = 1.5 and b = 0.75.

| Configuration | Exact answers | Hit@1 | MRR |
| --- | --- | --- | --- |
| No retrieval | 0/30 (0.0%) | — | — |
| BM25, lowercase | 26/30 (86.7%) | 30/30 | 1.00 |
| BM25, short tokens keep case | 26/30 (86.7%) | 30/30 | 1.00 |

*Table 1. All answers appear in [results.csv](results.csv). Dashes mark runs without a search.*

Exact match ignores extra spaces, surrounding punctuation and capitalization, except that chemical symbols must match case. Hit@1 counts questions where the first entry is relevant. Mean reciprocal rank (MRR) averages one divided by the relevant entry’s rank, with zero for a missing entry.

### Where the improvement came from

| Question type | No retrieval | Each BM25 run |
| --- | --- | --- |
| Atomic number | 0/5 | 5/5 |
| Chemical symbol | 0/5 | 4/5 |
| Period | 0/5 | 4/5 |
| Phase | 0/5 | 3/5 |
| Name from number | 0/5 | 5/5 |
| Name from symbol | 0/5 | 5/5 |

*Table 2. Exact matches by question type. The two retrieval runs gave identical answers.*

Even the lowercase search found indium. Every entry uses “in” once in its period sentence. Indium gets an extra occurrence from its symbol, which breaks the tie. A longer collection with less predictable wording could easily produce a different result.

### Two more comparisons

These were added after the first version of this report.

**The wrong entry.** The model got an unrelated entry instead of the right one. The entry is half the table away, and moves on by one until its answer differs from the correct one. The model scored 0/30. In 25 of the 30 cases it repeated the answer in the wrong entry. Asked for the atomic number of oxygen with the entry for holmium, it said “67.” So the gain comes from the right text and not from having more text. It also means that a search error would become a confident wrong answer.

**No model at all.** Fixed rules in [baselines.py](baselines.py) look for an element name, number or symbol in the question and read the answer from facts.json. They scored 30/30, four more than the model with retrieval. I wrote the rules knowing the questions, so this shows how regular the questions are and not how well the rules would handle new wording. For this test set, the language model adds nothing over a lookup. The harder questions below test both again.

## What went wrong with four answers?

The most revealing mistake came from a multiple-choice question. Asked whether bromine is a solid, liquid or gas at room temperature, the model returned “gas.” The final sentence of E035 says “The phase of Bromine is liquid.” A reader who checked only the source ID would have missed the contradiction.

### Reading the misses

Antimony (Q9). The model gave “5” for the abbreviation. Five is the period in E051. The number appears in the right document and answers the wrong question. The symbol is Sb.

Neon (Q13). The answer “period 2” conveys the same information as the key “2.” Counting this one response as correct would bring the score to 27/30, or 90%. I kept the original score so the grading rule stayed the same across all three runs.

Argon (Q17). The response was “phase.” That word names the property being asked about. The passage gives its value as “gas.” Along with bromine, this accounts for both errors on the five phase questions.

## Harder questions

This section was also added later. I wrote 80 new questions and committed them before running anything on them. The model, the prompt, the search and the rules did not change afterwards. An answer still has to match exactly.

- **New wording (30).** Questions about 30 other elements, five per type, such as “What do chemists write for manganese?”
- **Misspelled (20).** The original questions that name an element, with two neighboring letters of the name swapped.
- **Unanswerable (30).** Questions the entries cannot answer, such as melting points, elements that do not exist, or the capital of France. Only declining counts as correct. That means “No matching document.” or an empty answer.

| Question type | No retrieval | BM25, lowercase | BM25, short tokens keep case | Fixed rules |
| --- | --- | --- | --- | --- |
| New wording | 0/30 | 14/30 | 14/30 | 16/30 |
| Misspelled | 0/20 | 1/20 | 2/20 | 0/20 |
| Unanswerable | 1/30 | 1/30 | 1/30 | 28/30 |

*Table 3. All answers appear in [hard_results.csv](hard_results.csv).*

**New wording.** The gap between 14 and 16 is too small to mean much. The search was not the main problem, because it ranked the right entry first for 28 of 30 questions. The model misread it. Asked where calcium falls in the order of the elements, it gave the period, 4, instead of the number, 20. Three of its misses are only a matter of form, such as “Period 3” for “3.” The rules mostly failed by returning nothing: 13 empty answers and one wrong one.

**Misspellings.** BM25 matches whole words, so “oxgyen” matches no entry. The common words in the question then bring up a short entry such as hydrogen, and the model answers for that element. The one or two correct answers came from the wrong entry by luck. The rules returned nothing for all 20.

**Unanswerable questions.** The model with retrieval declined once, for a question that shares no word with the collection. Otherwise it always answered. It said “no” to “Is lead poisonous?” and gave 11, the atomic number, as the atomic mass of sodium. This test is hard on the model, because the prompt never says that it may decline. The rules declined 28 times. They slipped on “Is neon a noble gas?” and on “How do I reset my password?”, where they read “I” as the symbol for iodine.

I wrote the questions, the rules and the program, so a set written by someone else would be a fairer test. The clearest next steps are matching misspelled names and letting the system decline.

## Two fixes

This section came last. The 80 harder questions served as practice material for both fixes in [fixes.py](fixes.py).

**Misspelled names.** The program lists the likely misspellings of each element name and replaces them before searching. It covers two swapped letters, and for names of six or more letters also one missing, wrong or added letter. Short names get less help, because their misspellings are often real words, such as cold for gold.

**Declining.** I first asked the model itself whether an entry could answer the question. It said no for every question, including the ones it answered correctly. So a rule decides. The question must identify an element that has an entry. If it names the element, it must also use a word that asks for one of the four properties. Otherwise the program answers “No matching document.”

**The test.** I committed the code, then wrote and committed 90 new questions, and ran them once. Thirty use new wording, thirty have one random typo in an element name, and thirty have no answer in the collection.

| Question type | BM25, lowercase | With both fixes | Fixed rules |
| --- | --- | --- | --- |
| New wording | 11/30 | 8/30 | 21/30 |
| Misspelled | 2/30 | 26/30 | 0/30 |
| Unanswerable | 0/30 | 26/30 | 27/30 |
| All | 13/90 | 60/90 | 48/90 |

*Table 4. All answers appear in [fresh_results.csv](fresh_results.csv).*

**What got better.** Of the four misspelled questions that still failed, two had a name the program could not repair (“ion” and “oron”). In the other two the name was repaired and the model answered badly.

**What got worse.** The program declined 7 of the 30 questions with new wording, and 3 of them had been right before. My word list has “symbol” but not “sign,” so “Tell me the chemical sign for polonium” is refused. “What's number 97 in the table?” fails for another reason. The search reads the “s” in “What's” as the symbol for sulfur. I left both as they are, because changing them now would spoil the test.

**What still gets through.** Four unanswerable questions got an answer. For the oxidation number of iron it gave 26, because “number” is on the list.

**Is the model worth it?** Not here. With the same spelling correction, the fixed rules answer 76 of the 90 questions, against 60 for the full system. I calculated that after the test. The model often misreads a correct entry, above all when a question lists the choices, as in “solid, liquid or gas.”

## How far the results carry

The 86.7 percentage point gain applies to this particular prompt and test set. The closed-book model often repeated “helium” when asked to name an element. A different prompt might give a stronger baseline.

These short entries share a sentence pattern, and most questions contain a distinctive lookup term. All of the first 30 have an answer in the collection. The harder questions above drop that condition. For this version, I would check the displayed sentence before using any answer.

## References

- \[1\] Bowserinator. Periodic Table JSON. https://github.com/Bowserinator/Periodic-Table-JSON
- \[2\] Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS. https://arxiv.org/abs/2005.11401
- \[3\] Robertson, S., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333–389. https://doi.org/10.1561/1500000019
- \[4\] Google. FLAN-T5-small model card. https://huggingface.co/google/flan-t5-small
- \[5\] Chung, H. W., et al. (2022). Scaling Instruction-Finetuned Language Models. https://arxiv.org/abs/2210.11416
