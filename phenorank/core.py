from __future__ import annotations

import math


DEMO = {
    "ontology": {
        "HP:0000001": [],
        "HP:0000118": ["HP:0000001"],
        "HP:0000707": ["HP:0000118"],
        "HP:0001250": ["HP:0000707"],
        "HP:0001249": ["HP:0000707"],
        "HP:0001263": ["HP:0001249"],
        "HP:0000252": ["HP:0000707"],
        "HP:0001507": ["HP:0000118"],
        "HP:0004322": ["HP:0001507"],
        "HP:0001510": ["HP:0001507"],
        "HP:0001627": ["HP:0000118"],
        "HP:0001644": ["HP:0001627"],
    },
    "patient": {
        "observed": ["HP:0001250", "HP:0001249", "HP:0000252"],
        "excluded": ["HP:0001627"],
    },
    "diseases": [
        {"id": "MONDO:001", "label": "Neurodevelopmental alpha", "phenotypes": ["HP:0001250", "HP:0001249", "HP:0000252"]},
        {"id": "MONDO:002", "label": "Cardiomyopathy beta", "phenotypes": ["HP:0001644", "HP:0004322"]},
        {"id": "MONDO:003", "label": "Growth-epilepsy gamma", "phenotypes": ["HP:0001250", "HP:0004322"]},
        {"id": "MONDO:004", "label": "Microcephaly-developmental delta", "phenotypes": ["HP:0000252", "HP:0001263"]},
        {"id": "MONDO:005", "label": "Isolated epilepsy epsilon", "phenotypes": ["HP:0001250"]},
    ],
}


def _ancestors(term: str, ontology: dict[str, list[str]], cache: dict[str, set[str]]) -> set[str]:
    if term in cache:
        return cache[term]
    if term not in ontology:
        raise ValueError(f"unknown ontology term: {term}")
    result = {term}
    for parent in ontology[term]:
        result.update(_ancestors(parent, ontology, cache))
    cache[term] = result
    return result


def _information_content(diseases: list[dict], ontology: dict[str, list[str]], cache: dict[str, set[str]]) -> dict[str, float]:
    total = len(diseases)
    counts = {term: 0 for term in ontology}
    for disease in diseases:
        covered = set()
        for term in disease["phenotypes"]:
            covered.update(_ancestors(term, ontology, cache))
        for term in covered:
            counts[term] += 1
    return {term: -math.log(count / total) if count else math.log(total + 1) for term, count in counts.items()}


def _resnik(left: str, right: str, ontology: dict[str, list[str]], cache: dict[str, set[str]], ic: dict[str, float]) -> float:
    common = _ancestors(left, ontology, cache) & _ancestors(right, ontology, cache)
    return max((ic[term] for term in common), default=0.0)


def _rank(observed: list[str], excluded: list[str], diseases: list[dict], ontology: dict[str, list[str]]) -> list[dict]:
    cache: dict[str, set[str]] = {}
    ic = _information_content(diseases, ontology, cache)
    max_ic = max(ic.values()) or 1.0
    ranked = []
    for disease in diseases:
        phenotype_terms = disease["phenotypes"]
        if phenotype_terms and observed:
            forward = [max(_resnik(term, candidate, ontology, cache, ic) for candidate in phenotype_terms) for term in observed]
            reverse = [max(_resnik(term, candidate, ontology, cache, ic) for term in observed) for candidate in phenotype_terms]
            semantic = ((sum(forward) / len(forward)) + (sum(reverse) / len(reverse))) / (2 * max_ic)
        else:
            # Semantic similarity is undefined without both observed terms and
            # disease annotations (the latter can be empty for incomplete data,
            # the former during leave-one-out on a single observed phenotype);
            # score it 0 instead of raising on the empty max()/mean.
            semantic = 0.0
        observed_set = set(observed)
        disease_set = set(phenotype_terms)
        union = observed_set | disease_set
        exact_overlap = len(observed_set & disease_set) / len(union) if union else 0.0
        # A patient-excluded term T only contradicts a disease's predicted
        # phenotype P when T is an ancestor-or-self of P (the disease
        # specifically predicts something within the excluded category).
        # The reverse -- P is an ancestor-or-self of T -- would flag any
        # disease that merely predicts a BROADER category as "contradicted"
        # just because the patient's specific excluded finding happens to
        # fall somewhere under that umbrella, even though the disease never
        # claimed that specific finding and could manifest via a different
        # specific phenotype under the same general term.
        contradictions = sum(any(term in _ancestors(candidate, ontology, cache) for candidate in phenotype_terms) for term in excluded)
        score = max(0.0, 0.65 * semantic + 0.35 * exact_overlap - 0.25 * contradictions)
        ranked.append({"id": disease["id"], "label": disease["label"], "score": round(score, 4), "exact_overlap": round(exact_overlap, 4), "contradictions": contradictions})
    return sorted(ranked, key=lambda item: (-item["score"], item["id"]))


def analyze(payload: dict) -> dict:
    ontology = {str(term): list(parents) for term, parents in payload["ontology"].items()}
    diseases = list(payload["diseases"])
    observed = list(payload["patient"]["observed"])
    excluded = list(payload["patient"].get("excluded", []))
    if not observed:
        raise ValueError("patient.observed must contain at least one HPO term")
    ranked = _rank(observed, excluded, diseases, ontology)
    winner = ranked[0]
    leave_one_out = []
    for removed in observed:
        reduced = [term for term in observed if term != removed]
        reranked = _rank(reduced, excluded, diseases, ontology)
        winner_rank = next(index + 1 for index, item in enumerate(reranked) if item["id"] == winner["id"])
        leave_one_out.append({"removed": removed, "winner_rank": winner_rank, "top_disease": reranked[0]["id"]})
    stable_top1 = sum(item["winner_rank"] == 1 for item in leave_one_out)
    margin = winner["score"] - ranked[1]["score"] if len(ranked) > 1 else winner["score"]
    return {
        "observed_phenotypes": len(observed),
        "excluded_phenotypes": len(excluded),
        "candidate_diseases": len(diseases),
        "top_disease": winner,
        "top2_margin": round(margin, 4),
        "leave_one_out_top1": f"{stable_top1}/{len(leave_one_out)}",
        "robust_top1": stable_top1 == len(leave_one_out),
        "ranking": ranked,
        "leave_one_out": leave_one_out,
        "scope": "Phenotype semantic ranking for research triage; not diagnosis or a substitute for variant, pedigree, and clinical review.",
    }
