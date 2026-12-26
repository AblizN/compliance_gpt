# Engineering notes

## PDF text extraction: noise observations

pypdf keeps the line breaks from the printed page, so sentences break wherever the column wrapped. Pages also start in the middle of a sentence. Page 20 opens with "protection essentially equivalent…", which is the end of a recital from page 19.
Some layout junk comes through as text too: a stray "I" above "(Legislative acts)" on page 1, and a double space after recital numbers like "(105)  Apart from".

## Chunk quality (800 chars / 100 overlap)

- Mid-word cuts: fixed-size splitting does not care about words or sentences. Page 1 chunk 0 ends with "...Committee of the Region" and page 2 chunk 0 ends with "(5)  T". The overlap saves the text, but every chunk starts and ends with a fragment.
- Article split from its heading: I chunk page by page, so an article that runs over a page break loses its number. Page 44 chunk 0 has Article 17(1)(b)–(f) but the words "Article 17" are not in it, so a search for that article may miss it.
- Footer and footnote noise: the footer "4.5.2016 L 119/N Official Journal of the European Union EN" is in N of 543 chunks. Some chunks are almost nothing but footnotes (page 1 chunk 3, and page 6 chunk 7, which is the shortest at 109 chars). They get embedded like real content.

## Embeddings: first look (text-embedding-3-small)

I embedded three sentences and compared them with my own cosine similarity function (1536 dims each).

- "A DPIA is required for high-risk processing" vs "Impact assessments are mandatory before risky data use": 0.57, with almost no shared words.
- Either one vs "The pizza in Naples is excellent": 0.07 and 0.01.

So it compares meaning, not words. The model has seen "DPIA" and "impact assessment" in the same kind of text, so it puts them close together. A question worded differently from the regulation should still find the right chunk.

## Search: first look (top-5 by cosine, text-embedding-3-small)

I ran five questions through search.py. Two results surprised me.

- The acronym costs a quarter of the score. "What is a DPIA?" finds the right chunk (page 53, Article 35) at 0.476. "What is a data protection impact assessment?" finds the same chunk at 0.735. Same chunk, same rank, very different score. The regulation never uses the word "DPIA", so the question and the chunk share no words. The model knows the acronym, so the ranking is still right, but the score drops. A fixed score threshold would have thrown away a correct hit. My guess: expand short acronyms before embedding, like "DPIA (data protection impact assessment)".

- Recitals rank above the article they explain. For "What are the lawful bases for processing?" all five hits are recitals from pages 8 and 9. Article 6 on page 36, which is the actual list, is not there. Recitals are full sentences that read like an answer to a question. Article 6 is a short list. Cosine similarity likes the sentences more. But for a cited answer the article is the real source, so similarity alone does not pick the right chunk. My guess: put article numbers in the chunk metadata so search can prefer article text, or at least label it.

One more thing from the output: the mid-word cuts from the chunk quality section now show up in the top results ("ice of the data protection officer", "Rectif ication"). I have to fix the chunker.

## Answer prompt: what each rule prevents

prompts/answer.txt has five rules. Each one is there to stop one kind of bad answer.

- Answer only from the context: without it the model fills gaps from memory, and that can be outdated, from another regulation, or made up.
- Cite every claim with [n]: without it I cannot check the answer. With it, every sentence points to a passage with a regulation and page, so I can look it up.
- Reply exactly "Not in my sources." when no passage is relevant: without it the model guesses when retrieval is weak. The fixed text also makes a refusal easy to detect in code and in evals. If the passages cover only part of the question, the model should answer that part. My first version of this rule was stricter and the model refused questions it could mostly answer.
- Be concise: long answers repeat the context and hide the one sentence that matters. Extra text is also where unsupported claims get in.
- Do not give legal advice: the model should say what the regulation says, not tell someone what to do in their own case. That is a job for a lawyer.

## First grounded answers (gpt-4o-mini, k=5, temperature 0)

answer.py retrieves five chunks, numbers them, fills prompts/answer.txt and makes one chat call. These are the answers from the demo run.

What is a DPIA?

A Data Protection Impact Assessment (DPIA) is a process required to evaluate the origin, nature, particularity, and severity of risks associated with the processing of personal data. It is particularly necessary in cases such as systematic and extensive evaluations based on automated processing, large-scale processing of special categories of data, or systematic monitoring of publicly accessible areas [1][2]. The outcome of the DPIA should inform the appropriate measures to ensure compliance with data protection regulations, and if a DPIA indicates a high risk that cannot be mitigated, a consultation with the supervisory authority is required prior to processing [2][3].

What is the right to erasure?

The right to erasure, also known as the 'right to be forgotten,' allows a data subject to obtain the erasure of personal data concerning them without undue delay. This right applies when the personal data is no longer necessary for the purposes for which it was collected, when the data subject has withdrawn consent, or when the processing does not comply with the GDPR [1][3]. Additionally, if the controller has made the personal data public, they are obliged to inform other controllers processing that data to erase any links or copies [2][4].

What are the lawful bases for processing?

The lawful bases for processing include:

1. Compliance with a legal obligation to which the controller is subject.
2. Processing necessary for the performance of a task carried out in the public interest or in the exercise of official authority.
3. Further processing for archiving purposes in the public interest, scientific or historical research purposes, or statistical purposes, which should be considered compatible lawful processing operations [1][2].
4. Processing based on the vital interest of another natural person, which should occur only when no other legal basis is manifestly applicable [3].
5. Legitimate interests of the controller, provided that these do not override the fundamental rights and freedoms of the data subject [3][5].

What does Chinese law say about DPIAs? (out of scope)

Not in my sources.

What I learned from these runs:

- A worked example in the prompt can block its own topic. My first prompt had an example about a DPIA. With it, the model answered "Not in my sources." to every DPIA question, at k = 5, 6, 8 and 10, even when the right passage was in the context. Making the refusal rule softer was not enough. It only worked after I also replaced the example with one about the data protection officer. Questions about the data protection officer still get answered, so the new example does not block its own topic. I do not know why the two examples behave differently.
- The answer is only as good as the retrieval. The lawful bases answer is wrong in a quiet way: consent and contract are missing, point 3 is not a lawful basis, and points 1 and 2 have no citation. This is the recital problem from the search notes. Article 6 is not in the top five, so the model builds a list from recitals. The answer still reads well, which is the dangerous part.
- For "What is a DPIA?" the chunk with Article 35(1) is ranked 6th, just outside k=5. The answer comes from the chunks next to it.
- I checked about ten questions by hand. That is not an eval. The prompt is tuned on a few examples and needs a proper question set before I trust it.

## Citations: the answer as a record

answer() now returns a dict instead of a string: the answer text, the sources, the model and k. The sources are the retrieved passages in rank order, so [n] in the answer is sources[n-1]. print_result() prints the answer and then the numbered sources.

One rendered result, for "What is the right to erasure?":

The right to erasure, also known as the 'right to be forgotten,' allows a data subject to obtain the erasure of personal data concerning them without undue delay. This right applies when the personal data is no longer necessary for the purposes for which it was collected, when the data subject has withdrawn consent, or when the processing does not comply with the GDPR [1][3]. Additionally, if the controller has made the personal data public, they are obliged to inform other controllers processing that data to erase any links or copies [2][4].

- [1] gdpr p.43  ll not adversely affect the rights and freedoms of others. Section 3 Rectif ication and erasure Article 16 Right to rectification The data subject shall have the right to obtain from the controller wi
- [2] gdpr p.13  purposes in the public interest, scientific or historical research purposes or statistical purposes, or for the establishment, exercise or defence of legal claims. (66) To strengthen the right to be f
- [3] gdpr p.12  rticular, a data subject should have the right to have his or her personal data erased and no longer processed where the personal data are no longer necessary in relation to the purposes for which the
- [4] gdpr p.44  rmation society services referred to in Article 8(1). 2. Where the controller has made the personal data public and is obliged pursuant to paragraph 1 to erase the personal data, the controller, takin
- [5] gdpr p.12  before the information is delivered, the data subject specify the information or processing activities to which the request relates. (64) The controller should use all reasonable measures to verify th

Citation check on the three in-scope demo questions, k=5:

- What is a DPIA? cites [1] and [2].
- What is the right to erasure? cites [1], [2], [3] and [4].
- What are the lawful bases for processing? cites [1], [2], [3] and [5].

Every cited number has a source. The out-of-scope question returns "Not in my sources." with no citations, but it still comes back with five sources.

What this check does not show:

- It only proves the number is in range. It does not prove the passage supports the claim.
- The snippet is the first 200 characters of the chunk, and the cited text can come later. Source [1] above starts with Article 16 on rectification, and the erasure text is further down the same chunk.
- The check only matches the form [2]. A citation written as [1, 2] would not be counted.

## Guardrail: refusing on a weak best match

answer() now looks at the best retrieval score before it calls the chat model. The collection uses cosine distance, and the results come back closest first, so the top similarity is 1 minus the first distance. If it is below config.SIMILARITY_THRESHOLD, answer() returns "Not in my sources." with no sources and refused set to True. The chat model is not called, so a refusal costs one embedding call and nothing else.

Top similarity for eight questions, k=5:

In scope:

- When must a data breach be reported? 0.655
- What are the lawful bases for processing? 0.626
- What is the right to erasure? 0.597
- What is the GDPR fine cap? 0.521
- What is a DPIA? 0.476

Out of scope:

- What does Chinese law say about DPIAs? 0.399
- What is the corporate tax rate in Ireland? 0.298
- Where is the best pizza in Rome? 0.117

How I picked the threshold:

- I started at 0.35. The Chinese law question scored 0.399, so it passed the check and reached the chat model.
- The lowest in-scope score is 0.476 and the highest out-of-scope score is 0.399. I set the threshold to 0.44, the middle of that gap.
- With 0.44, all five in-scope questions are answered and all three out-of-scope questions are refused before the chat call.

A second check after the chat call: if the model itself replies "Not in my sources.", answer() returns the same refusal with no sources. This covers questions that score above the threshold but that the passages do not answer. It also fixes the case from the citations notes, where a refusal still came back with five sources.

What this does not show:

- The gap is narrow. "What is a DPIA?" is only 0.036 above the threshold, so an in-scope question with different wording could be refused.
- The score measures how close the topic is, not whether the passage answers the question. The Chinese law question scores 0.399 because it mentions DPIAs.
- Eight questions is not an eval. The threshold needs a larger question set before I trust it.

## LangChain loader and splitter

ingest_lc.py builds the same GDPR collection with PyPDFLoader and RecursiveCharacterTextSplitter (800/100) into a separate collection, regulations_lc. It made 527 chunks against my 543, and its boundaries are better: it never cuts a word in half and ends on punctuation far more often (25% of chunks vs 4%), but it still cuts sentences because the PDF has few paragraph breaks.

Page 5 chunk 1 shows it: mine starts mid-word with "cts in one or more Member States..." (the tail of "subjects"), LangChain's starts on a whole word with "processor's or an intermediary's website...".

Retrieval barely changed. Both return mostly the same pages in the top 5 with top scores within 0.04, except "What is a DPIA?" drops to 0.440, right on the guardrail threshold. That needs a look later.

## LangChain chain

rag_chain.py rebuilds answer.py as an LCEL chain: retriever, ChatPromptTemplate from prompts/answer.txt, ChatOpenAI at temperature 0 and StrOutputParser. ask.py now calls it, and answer.py moved to legacy/.

It reads the original regulations collection, not regulations_lc, because "What is a DPIA?" scores 0.440 there, right on the 0.44 threshold.

The retriever returns documents without scores, so answer() makes two lookups:

- similarity_search_with_relevance_scores runs first. If the top score is below the threshold, it refuses before any chat call. Its scores also fill the score field in the sources, matched by chunk id.
- The chain runs second. RunnableParallel keeps the retrieved docs next to the answer, so the sources come from the same passages the model saw.

The cost is one extra embedding call per question. In return, build_chain() stays a plain retriever-to-answer chain that can be invoked on its own.

Same question, same result: "What is a DPIA?" returns the same five sources (pages 53, 16, 18, 18, 18) and an almost identical answer to the legacy version. The Chinese law question (0.399) and "What is Fish?" (0.154) are refused by the score check, not by the model.

## Three regulations and the regulation filter

The library now holds GDPR, HIPAA (45 CFR Part 164) and the EU AI Act in the one regulations collection, each chunk tagged with regulation metadata: gdpr, hipaa or ai_act. load.py, chunk.py and ingest.py loop over config.REGULATIONS, with the same 800/100 chunking for all three.

| regulation | pages | chunks |
|------------|-------|--------|
| gdpr       | 88    | 543    |
| hipaa      | 64    | 429    |
| ai_act     | 144   | 909    |
| total      | 296   | 1881   |

Rebuilding from the PDFs gives byte-identical JSON files, and a second ingest keeps the count at 1881, so the ids upsert instead of duplicating.

ask.py --regulation gdpr|hipaa|ai_act passes {"regulation": value} to the retriever. The guardrail's score lookup gets the same filter. Without it, the guardrail would score the best match across all three regulations while the chain searched only one, and the sources would lose their scores because the chunk ids would not match.

Question asked in both regulations: "What counts as a breach notification deadline?"

With --regulation hipaa:

```
A breach notification deadline is defined as the requirement for a covered entity or business associate to provide notification without unreasonable delay and in no case later than 60 calendar days after the discovery of a breach of unsecured protected health information [1][3][4].

[1] hipaa p.14  (score 0.639)  have been known, to any person, other than the person committing the breach...
[2] hipaa p.13  (score 0.634)  ater than 60 calendar days after discovery of a breach. (c) Implementation...
[3] hipaa p.12  (score 0.613)  ch, who is a workforce member or agent of the covered entity...
[4] hipaa p.13  (score 0.58)   by telephone or other means, as appropriate... § 164.406 Notification...
[5] hipaa p.14  (score 0.556)  685 Dept. of Health and Human Services § 164.414 by § 164.404(a)...
```

Without a filter:

```
A breach notification deadline is defined as the requirement for a covered entity or business associate to provide notification without unreasonable delay and in no case later than 60 calendar days after the discovery of a breach of unsecured protected health information [1][3][4].

[1] hipaa p.14  (score 0.639)  have been known, to any person, other than the person committing the breach...
[2] hipaa p.13  (score 0.634)  ater than 60 calendar days after discovery of a breach. (c) Implementation...
[3] hipaa p.12  (score 0.613)  ch, who is a workforce member or agent of the covered entity...
[4] hipaa p.13  (score 0.58)   by telephone or other means, as appropriate... § 164.406 Notification...
[5] hipaa p.14  (score 0.556)  685 Dept. of Health and Human Services § 164.414 by § 164.404(a)...
```

With --regulation gdpr:

```
A breach notification deadline is defined as the requirement for the controller to notify the supervisory authority of a personal data breach without undue delay and, where feasible, not later than 72 hours after becoming aware of it. If the notification cannot be made within this timeframe, it must be accompanied by reasons for the delay [2][3].

[1] gdpr p.17  (score 0.517)  would call for prompt communication with data subjects...
[2] gdpr p.17  (score 0.512)  aware that a personal data breach has occurred, the controller should notify...
[3] gdpr p.52  (score 0.498)  isory authority 1. In the case of a personal data breach, the controller shall...
[4] gdpr p.17  (score 0.473)  subject. Such notification may result in an intervention of the supervisory...
[5] gdpr p.17  (score 0.458)  data breach, without undue delay, where that personal data breach is likely...
```

What this shows:

- With the hipaa filter every source is hipaa, and the answer gives the 60-day rule from section 164.404.
- Without a filter the sources could mix regulations, but here they do not. HIPAA's breach sections score 0.56 to 0.64, above GDPR's best at 0.52, so all five places go to HIPAA.
- That is the reason for the filter. Unfiltered, a GDPR user asking about breach deadlines gets HIPAA's 60 days and never sees GDPR's 72 hours (Article 33, p. 52). The gdpr filter brings it back.
- The guardrail still works per regulation: "What is a DPIA?" with --regulation hipaa scores 0.362 and is refused before the chat call.

## Retrieval tuning: k and MMR

tune.py runs five questions at k = 3, 5 and 8, with search_type similarity and mmr (fetch_k=20), and prints the pages each run retrieves. No regulation filter, so chunks from the wrong regulation show up as noise. Each question has one expected page, checked in the PDF.

Cell: hit (Y/N), rank of the expected page, and chunks from another regulation.

| question (expected page)              | sim k=3 | sim k=5 | sim k=8 | mmr k=3       | mmr k=5       | mmr k=8       |
|---------------------------------------|---------|---------|---------|---------------|---------------|---------------|
| DPIA (gdpr p.53)                      | Y r1    | Y r1    | Y r1    | Y r1, 1 other | Y r1, 1 other | Y r1, 1 other |
| Data subject rights (gdpr p.43)       | Y r2    | Y r2    | Y r2    | N             | N             | N             |
| Breach notice deadline (hipaa p.13)   | Y r1    | Y r1    | Y r1    | Y r1, 1 other | Y r1, 1 other | Y r1, 1 other |
| Unsecured PHI (hipaa p.12)            | Y r1    | Y r1    | Y r1    | Y r1          | Y r1          | Y r1          |
| Prohibited AI practices (ai_act p.51) | Y r1    | Y r1    | Y r1    | Y r1          | Y r1          | Y r1          |

What this shows:

- Similarity found the expected page in all 15 runs, always at rank 1 or 2, and never returned another regulation.
- MMR missed the data subject rights page in every run. It dropped p.43 as too close to the p.12 recital it had already picked. The broad question was the one MMR was expected to help.
- MMR pulled in a chunk from another regulation on two questions, even at k=3.
- Larger k under similarity mostly repeats pages already found (k=8 for DPIA adds 17, 53, 53). The one real noise item is the HIPAA table of contents (p.1) at rank 2 for the unsecured PHI question.

Defaults: similarity, k=5. k=3 found every expected page here, but k=5 leaves room for answers spread over several pages, such as the data subject rights in Articles 15 to 22 (pp. 43 to 46). It is also the k the 0.44 guardrail threshold was set with, and with similarity the guardrail scores and the retrieved chunks come from the same search. This is judged by eye on five questions; the golden set and its metrics will test it.

## Golden set

eval/golden.json holds questions with known source pages, so retrieval and answers can be measured instead of judged by eye. It has 20 questions: 10 on GDPR, 5 on HIPAA and 5 on the EU AI Act. 18 are in scope and 2 (q19, q20) should be refused. JSON has no comments, so the conventions are written here:

- Page numbers are 1-based PDF pages, the same as load.py and the page metadata in Chroma. In gdpr.pdf they also match the page number printed by the Official Journal (L 119/33 is page 33), and in ai_act.pdf the printed page (51/144 is page 51). In hipaa.pdf they do not: the CFR prints 684 on page 13.
- expected_pages lists every page that states all or part of the answer, checked in the PDF. Recitals count as well as articles: the 72-hour breach deadline is in Article 33 (p. 52) and in recital 85 (p. 17), and retrieving either one is correct.
- Pages were chosen by reading the PDF, not by looking at what search returns. Otherwise the set would only confirm the retriever's current behaviour.
- reference_answer is one or two factual sentences for grading answers.
- The two refusal questions name a regulation in the library but ask for something its text does not contain. HIPAA penalty amounts are in 45 CFR Part 160, which is not ingested (see SOURCES.md), and the AI Act cannot say who was fined under it. They are harder to refuse than an unrelated question, because the wording is close to real passages and may pass the similarity threshold.
- For refusal questions, in_scope is false, expected_pages is empty and reference_answer is the refusal text.
