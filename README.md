# phenorank

**HPO semantic disease ranking with stability analysis.**

Prioritize rare-disease candidates with information-content similarity, excluded findings, and leave-one-phenotype-out stability.

![phenorank cover](demo/cover.png)

![phenorank workbench](demo/dashboard.png)

## What ships

- HPO directed-acyclic-graph traversal and information-content calculation
- Bidirectional best-match semantic similarity with excluded-feature penalties
- Leave-one-phenotype-out stability audit for the winning candidate
- CLI, JSON API, responsive browser workbench, Docker, tests, and CI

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

## Scope

This is a transparent research-triage ranker. It is not diagnosis and does not replace variant evidence, inheritance, prevalence, pedigree, or clinical review.

## Test

```bash
python -m unittest discover -s tests -v
```

MIT licensed.
