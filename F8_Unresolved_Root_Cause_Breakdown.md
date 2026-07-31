# F8 Unresolved Back-References — Root Cause Breakdown

**Type:** Verification only, no code modified. Method: for each of the 120 unresolved
back-references from the prior verification run, walked the same backward chain the real
`_nearest_previous_index`/`resolve_back_references` logic uses (same code, unmodified, imported
directly), but traced every hop on the raw pre-resolution text to find where and why each chain
actually terminates. Full per-index trace: `f8_root_cause_details.json`. Full raw context (all
block lines at every hop) for the sampled examples below: `f8_root_cause_examples.json`.

## Breakdown

| Category | Count | Share |
|---|---|---|
| **Footer/watermark topic leakage — sole demonstrable blocker.** The immediately preceding question has a real, usable explanation one hop away, but a leaked footer/watermark fragment corrupted its (or the current question's) topic field, so the resolver's same-heading guard incorrectly refuses to cross what it thinks is a heading change. | 84 | 70.0% |
| **Same topic leakage, but compounding with a genuine dead end.** The chain hits the same false-heading-boundary bug, but even without it, the physically preceding entry doesn't have real content either (it's itself unresolved) — so the leakage is present but isn't provably the *only* thing standing between this question and a real explanation. | 26 | 21.7% |
| **Parser segmentation fragment (Failure Mode F2).** The "previous question" the resolver walked back to isn't a real, distinct question at all — it's a stray fragment (an internal statement line from a "Consider the following statements" question mis-split into its own zero-option block) with no explanation to inherit. | 10 | 8.3% |
| OCR issue | 0 | 0% |
| Genuine missing explanation (real source gap, no bug) | 0 | 0% |
| Unknown / unclassifiable | 0 | 0% |

**Two things worth being direct about:**

First, "OCR issue" is 0% and stays 0% — this source PDF has a genuine embedded text layer (confirmed
in the original document analysis, not scanned), so nothing in this pipeline does or needs OCR;
that category from your example list doesn't apply here structurally, not just empirically.

Second, the first two rows are really **one bug wearing two faces**: I checked, and every single
one of the 26 "compounding" cases *also* shows the exact same topic-noise signature as the 84
"sole blocker" cases — I only split them because in 84 cases I can prove the leakage is the sole
thing blocking a real, available explanation, while in the other 26 the chain would have failed
anyway even without it. Combined, **91.7% of all 120 unresolved cases (110/120) trace to the same
one root cause**: a `HEADER_PATTERNS` gap that lets two specific noise shapes survive into the
topic field — the tail of "...JOIN @APNAPDFS" (the regex requires the line to *start* with "Join
@Apnapdfs", so a wrapped continuation like "OIN @APNAPDFS" isn't caught), and a footer fragment
shaped like `"<page-number>) General Studies"` (the page-number rule only matches a bare `"(47)"`,
not that same number glued to "General Studies" on one line). Only the remaining 8.3% (10 cases)
are a genuinely separate issue (over-segmentation, F2).

## Three real examples per category

### Footer/watermark topic leakage — sole blocker (70.0%)

**1. Jahangir / "English Khan" (index 305 → 304)**
Current question, topic corrupted to `"47) General Studies"`:
```
Whom of the following Englishmen did Jahangir
honour with the title 'English Khan'?
(a) Hawkins (b) Sir Thomas Roe
(c) Edward Terry (d) None of the above
40th B.P.S.C. (Pre) 1995
Ans. (a)
See the explanation of the above question.
```
Immediately preceding question, real topic `"Jahangir"`, with a real explanation directly
answering the question above (itself showing live watermark-fragment corruption — "Hawkin**psd th
f e** s title of... 'English Khan' and arranged his marri**Aage p**"):
```
During the time of which Mughal Emperor did Sir
Thomas Roe come to India?
(a) Babur (b) Akbar
(c) Jahangir (d) Shah Jahan
(e) None of the above/ More than one of the above
67th B.P.S.C. (Pre) 2022
Ans. (c)
William Hawkins (1608-1611 A.D.) was the first English
ambassador sent by the East India Company to Jahangir's
court... He conferred on Hawkinpsd th f e s title of
'English Khan' and arranged his marriAagep with an Armenian
woman. Sir Thomas Roe was the first ambassador sent by
King James I, who came to Jahangir's court.
```
`"47) General Studies" != "Jahangir"` → blocked, even though this is unmistakably the right source.

**2. Sati Pratha / William Bentinck (index 381 → 380)**
Current topic corrupted to `"59) General Studies"`; previous topic `"William Bentinck?"` — real
Bentinck explanation is right there but the mismatched topic string blocks it:
```
Who declared 'Sati Pratha' illegal?
(a) Warren Hastings (b) William Bentinck
(c) Cornwallis (d) Curzon
(e) None of the above/More than one of the above
63rd B.P.S.C. (Pre) 2017
Ans. (b)
See the explanation of the above question.
```
→ previous (topic `"William Bentinck?"`): "Lord William Bentinck became the Governor-General in
1828. In 1829, he declared Sati a crime and abolished it..."

**3. "Prophet of New India" (index 511 → 510)**
Current topic corrupted to `"OIN @APNAPDFS"`; previous topic is a real heading about Surendranath
Banerjee/social reform, with a direct, on-topic real explanation about Raja Ram Mohan Roy:
```
Who is called the 'Prophet of New India'?
(a) Raja Ram Mohan Roy
(b) Dayanand Saraswati
(c) Dadabhai Naoroji
...
Ans. (a)
See the explanation of the above question.
```
→ previous: "Raja Ram Mohan Roy is called the 'Father of the Indian Renaissance,' the 'Prophet of
Indian Nationalism'... the 'Prophet of New India'..." — the explanation literally contains the
exact phrase the current question is asking about.

### Footer/watermark topic leakage — compounding with a dead end further back (21.7%)

**1. Vikramashila Education Center (index 215 → 214)**
Both this question and its immediate predecessor have topic `"OIN @APNAPDFS"` vs. the real
previous-previous topic `"Vikramshila University in Bihar :"` — but the immediate predecessor
(index 214) is *itself* an unresolved back-reference, so even a topic fix here wouldn't fully
close the chain without also fixing the earlier link:
```
The founder of Vikramashila Education Center is -
(a) Devpal (b) Dharmpal
(c) Nayanpal (d) Narendra Pal
43rd B.P.S.C. (Pre) 1999
Ans. (b)
See the explanation of the above question.
```

**2. Indian National Congress founding (index 551 → 550)**
Current topic `"OIN @APNAPDFS"` vs. previous's real topic `"Madras Mahajan Sabha M.
Veeraraghavachariar Indian National Congress"` — the chain breaks here, and three more questions
(552, 553, 554 — "Who was the founder of the INC," "founder was a civil servant," "first INC
conference location") all cascade from this exact same break, each correctly matching topic
`"OIN @APNAPDFS"` with the one before it, but never reconnecting to the real, topic-matching
explanation that sits just past the corrupted boundary.
```
The Indian National Congress was founded by-
(a) A. O. Hume (b) Mahatma Gandhi
(c) Sachidananda Sinha (d) None of these
44th B.P.S.C. (Pre) 2000
Ans. (a)
See the explanation of the above question.
```

**3. Arya Samaj founding (index 523 → 522)**
Current topic `"OIN @APNAPDFS"` vs. previous real topic `"78) General Studies"` (itself *also* a
footer-leak artifact, just a different one) — two different noise strings on either side of the
same boundary, guaranteeing a mismatch regardless of which one "should" have been the real topic:
```
Arya Samaj was founded by Swami Dayanand -
(a) In 1820 AD (b) In 1828 AD
(c) In 1830 AD (d) In 1875 AD
B.P.S.C. (CDPO) (Pre) 2005
Ans. (d)
See the explanation of the above question.
```
(Question 524, "Who established the 'Arya Samaj'?", cascades from this same break.)

### Parser segmentation fragment — Failure Mode F2 (8.3%)

**1. "Lack of support from all sections of society" (index 433 → 432)**
The resolver's immediate predecessor (index 432) is not a real question — it's a two-line orphan
fragment with zero options, almost certainly one statement line from a "Consider the following
statements" question that got mis-split into its own block:
```
432 (0 options): "The rebels did not have a unified programme and
                  ideology"
433: There was a lack of support from all t d he f ssections
     of society a p n p Select the correct answer usin@g tAhe codes given below. n
     (a) Only 1 and 2 oi J  (b) Only 2 and 3
     (c) All of the above  (d) None of the above
     69th B.P.S.C. (Pre) 2023
     Ans. (c)
     See the explanation of the above question.
```
(This example also shows heavy watermark-fragment corruption in the question stem itself — a
separate, F1-related symptom worth noting even though it isn't the reason resolution failed here.)

**2. "Purpose of the resolution" / Swaraj (index 653 → 652)**
```
652 (0 options): "Congress passed the 'Swaraj' resolution in the year"
653: The purpose of the resolution was-
     (a) right to make a constitution for themselves but it was not done
     (b) to secure self-rule
     ...
     Ans. (*)
     See the explanation of the above question.
```
Index 652 is a single orphaned stem line with no options and no explanation — again, almost
certainly a fragment of a larger statement-based question, not a real standalone question. (Also
note this row's parsed `question_number` is `1905` — clearly corrupted/non-numeric-looking for a
local counter, a separate, already-documented numbering-reliability issue.)

**3. UN Secretary-General (index 1480 → 1479, and 1481 cascading from the same break)**
```
1479 (0 options): "At present, António Guterres is the Secretary-General
                    of the United Nations."
1480: Who is the Secretary-General of the United nations?
      (a) Kofi Annan (b) U Thant (c) Kurt Waldheim (d) None of the above
      47th B.P.S.C. (Pre) 2005
      Ans. (a)
      See the explanation of the above question.
1481: [identical question text to 1480, same options, same answer, same back-reference]
```
Index 1479 is a standalone factual sentence (likely a stray editorial note, not a question at
all) with zero options, so there's nothing for 1480 to inherit; 1481 then cascades from 1480's
failure. Separately worth flagging: 1480 and 1481 are word-for-word duplicate questions — a
distinct data-quality issue (also visible in `question_number: 2006` on the fragment at 1479,
another corrupted-looking local number).

No code was modified to produce this breakdown.
