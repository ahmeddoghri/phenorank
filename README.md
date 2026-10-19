# phenorank

[![tests](https://github.com/ahmeddoghri/phenorank/actions/workflows/tests.yml/badge.svg)](https://github.com/ahmeddoghri/phenorank/actions/workflows/tests.yml) [![case study](https://img.shields.io/badge/case%20study-adoghri.com-e0703e)](https://adoghri.com/project-56.html)

**HPO semantic disease ranking with stability analysis.**

Prioritize rare-disease candidates with information-content similarity, excluded findings, and leave-one-phenotype-out stability.

![phenorank cover](demo/cover.png)

![phenorank workbench](demo/dashboard.png)

## What ships

- HPO directed-acyclic-graph traversal and information-content calculation
- Bidirectional best-match semantic similarity with excluded-feature penalties
- Leave-one-phenotype-out stability audit for the winning candidate
- CLI, JSON API, responsive browser workbench, Docker, tests

## Run it end to end

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -e .
phenorank demo
phenorank serve
```

Open <http://127.0.0.1:8090>. Analyze JSON with `phenorank analyze input.json`.

## Demo result

Three observed HPO terms and one excluded feature rank five candidate diseases. The intended neurodevelopmental profile ranks first and remains first after each observed phenotype is removed in turn.

## Current basis

- [PhenoSS phenotype semantic similarity](https://pmc.ncbi.nlm.nih.gov/articles/PMC13001384/)
- [2025 Exomiser and Genomiser prioritization recommendations](https://link.springer.com/article/10.1186/s13073-025-01546-1)

## Update: fixed a false-positive contradiction eliminating valid candidates

The excluded-phenotype contradiction check flagged a disease if *either*
the excluded term was an ancestor of the disease's predicted phenotype,
*or* the disease's predicted phenotype was an ancestor of the excluded
term. Only the first direction is a genuine contradiction — the disease
specifically predicts something within the excluded category. The second
direction wrongly zeroed out any disease that merely predicted a
*broader* category than the patient's specific excluded finding, even
though the disease never claimed that specific finding and could
manifest through a different, unexcluded phenotype under the same
general term.

Verified directly: a disease annotated only with the broad "abnormality
of the nervous system" term got `contradictions: 1` and a forced `score:
0.0` simply because the patient's excluded, more specific "seizure"
finding happens to fall somewhere under that umbrella — a false
disqualification of a candidate the disease's own annotation never ruled
out. For a research-triage ranker, silently eliminating a legitimate
candidate for this reason undermines the tool's entire purpose.

Fixed by keeping only the correct direction: an excluded term contradicts
a disease when it is an ancestor-or-self of the disease's predicted
phenotype (the disease specifically predicts something the patient has
been ruled out for). The demo's own designed contradiction case (a
disease specifically predicting a cardiac subtype the patient excludes at
a more general level) is caught exactly the same way as before.
`tests/test_contradiction_direction.py` covers both directions; all
pre-existing tests and the published demo output are unaffected.

## How often does it actually get the right disease?

The demo ranks one patient correctly, which is an anecdote. `python -m
phenorank.simulate` draws patients from each disease's own annotations and
adds the noise a real clinic produces: dropped findings, findings recorded
at a parent term, and unrelated findings.

| patients | top-1 accuracy | chance |
| --- | ---: | ---: |
| clean (every phenotype, exact terms) | **1.000** | 0.200 |
| realistic (25% dropped, 25% imprecise, 1 unrelated) | **0.485** | 0.200 |
| harsh (40% dropped, 50% imprecise, 2 unrelated) | 0.175 | 0.200 |

Two honest readings. The ranker is well clear of chance on realistic
patients and collapses to chance under heavy noise, which is a real limit of
scoring 5 diseases over a 12-term ontology rather than something to tune
away.

And **`top2_margin` is not a confidence signal.** Phenotypes drawn at
random, where there is no right answer at all, produce a mean margin of
0.149, slightly *larger* than the 0.133 real patients average under
realistic noise. The demo's 0.2554 margin says the top candidate won by that
much; it does not say the ranking is trustworthy. Read `leave_one_out_top1`
for stability instead, and read the per-candidate scores.

## Scope

This is a transparent research-triage ranker. It is not diagnosis and does not replace variant evidence, inheritance, prevalence, pedigree, or clinical review.

## Test

```bash
python -m unittest discover -s tests -v
```

MIT licensed.
