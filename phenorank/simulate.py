"""Does the ranker actually find the disease a patient was drawn from?

The demo shows one patient ranked correctly. That is an anecdote. This
simulates patients from each disease's own annotations, with two kinds of
realistic noise, and measures top-1 accuracy:

* dropout:   the clinic did not record every phenotype the disease predicts
* imprecise: a finding recorded at a parent term instead of the exact one
* noise:     an unrelated phenotype that has nothing to do with the disease

It also runs a control where the phenotypes are drawn at random. There is no
right answer there, so the useful property is that the winner's margin
collapses: a confident-looking score on noise would make every other number
this tool prints untrustworthy.

    python -m phenorank.simulate
"""
from __future__ import annotations

import json
import random
import statistics
from typing import Any

from .core import DEMO, analyze


def _parents(ontology: dict[str, list[str]], term: str) -> list[str]:
    return [p for p in ontology.get(term, []) if p not in ("HP:0000001", "HP:0000118")]


def _patient_from(disease: dict[str, Any], ontology: dict[str, list[str]], rng: random.Random,
                  dropout: float, imprecise: float, noise: int) -> list[str]:
    observed = []
    for term in disease["phenotypes"]:
        if rng.random() < dropout:
            continue
        parents = _parents(ontology, term)
        observed.append(rng.choice(parents) if parents and rng.random() < imprecise else term)
    pool = [t for t in ontology if t not in ("HP:0000001", "HP:0000118") and t not in disease["phenotypes"]]
    observed += rng.sample(pool, min(noise, len(pool)))
    return observed or list(disease["phenotypes"][:1])


def run(trials: int = 200, dropout: float = 0.25, imprecise: float = 0.25, noise: int = 1,
        seed: int = 0, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or DEMO
    ontology = payload["ontology"]
    diseases = payload["diseases"]
    rng = random.Random(seed)

    hits, margins = 0, []
    for index in range(trials):
        truth = diseases[index % len(diseases)]
        observed = _patient_from(truth, ontology, rng, dropout, imprecise, noise)
        report = analyze({**payload, "patient": {"observed": observed, "excluded": []}})
        hits += report["top_disease"]["id"] == truth["id"]
        margins.append(report["top2_margin"])

    control_margins = []
    pool = [t for t in ontology if t not in ("HP:0000001", "HP:0000118")]
    for _ in range(trials):
        observed = rng.sample(pool, 3)
        report = analyze({**payload, "patient": {"observed": observed, "excluded": []}})
        control_margins.append(report["top2_margin"])

    return {
        "trials": trials,
        "dropout": dropout,
        "imprecise": imprecise,
        "noise_terms": noise,
        "top1_accuracy": round(hits / trials, 3),
        "chance_accuracy": round(1 / len(diseases), 3),
        "mean_margin_real_patients": round(statistics.mean(margins), 4),
        "mean_margin_random_phenotypes": round(statistics.mean(control_margins), 4),
    }


def main() -> None:
    print(json.dumps({
        "clean": run(dropout=0.0, imprecise=0.0, noise=0),
        "realistic": run(),
        "harsh": run(dropout=0.4, imprecise=0.5, noise=2, seed=7),
    }, indent=2))


if __name__ == "__main__":
    main()
