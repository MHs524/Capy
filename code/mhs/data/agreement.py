"""Annotator agreement for the three label tiers.

The thesis reports agreement per stratum rather than pooled, because pooling hides
the disagreement that matters: the borderline region whose label decides whether a
system looks calibrated. Two statistics are provided.

Cohen's kappa is the familiar pairwise measure and is reported where exactly two
annotators labelled a stratum. Krippendorff's alpha is used for the headline number
because it tolerates missing labels, more than two annotators, and strata of unequal
size -- all of which the tiered protocol produces.

Both are implemented for nominal categories only. Ordinal alpha would weight
"damage versus uninformative" as a smaller disagreement than "damage versus no
damage", which is defensible in principle and would flatter the results, so it is
left out rather than quietly chosen.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

import numpy as np


def cohens_kappa(first: Sequence[str], second: Sequence[str]) -> float:
    """Cohen's kappa for two annotators over the same units, in the same order."""
    a = list(first)
    b = list(second)
    if len(a) != len(b):
        raise ValueError("both annotators must label the same number of units")
    n = len(a)
    if n == 0:
        raise ValueError("no units to compare")

    labels = sorted(set(a) | set(b))
    index = {lab: i for i, lab in enumerate(labels)}
    counts = np.zeros((len(labels), len(labels)), dtype=float)
    for x, y in zip(a, b):
        counts[index[x], index[y]] += 1.0

    observed = np.trace(counts) / n
    expected = float(np.dot(counts.sum(axis=1), counts.sum(axis=0))) / (n * n)
    if expected == 1.0:
        return 1.0
    return float((observed - expected) / (1.0 - expected))


def krippendorff_alpha(units: Iterable[Mapping[str, str]]) -> float:
    """Nominal Krippendorff's alpha over units of the form {annotator: label}.

    Units labelled by fewer than two annotators carry no pairable information and
    are skipped, which is the standard treatment and is also what makes the
    statistic usable when the second annotator sees only a stratified sample.
    """
    coincidence: Dict[Tuple[str, str], float] = defaultdict(float)
    marginals: Counter = Counter()
    total = 0.0

    for unit in units:
        labels = [lab for lab in unit.values() if lab is not None]
        m = len(labels)
        if m < 2:
            continue
        counts = Counter(labels)
        total += m
        for c, n_c in counts.items():
            marginals[c] += n_c
            coincidence[(c, c)] += n_c * (n_c - 1) / (m - 1)
            for k, n_k in counts.items():
                if k != c:
                    coincidence[(c, k)] += n_c * n_k / (m - 1)

    if total < 2:
        return float("nan")

    observed_disagreement = sum(
        v for (c, k), v in coincidence.items() if c != k
    ) / total
    expected_disagreement = sum(
        marginals[c] * marginals[k]
        for c in marginals
        for k in marginals
        if c != k
    ) / (total * (total - 1))

    if expected_disagreement == 0.0:
        return 1.0
    return float(1.0 - observed_disagreement / expected_disagreement)


def agreement_by_stratum(
    rows: Iterable[Tuple[str, str, str]], order: Sequence[str] = ()
) -> List[Dict[str, object]]:
    """Agreement per stratum from (stratum, unit_id, label) rows.

    Returns one record per stratum with the number of units, the number of
    annotators seen, and alpha. Extra annotators are not a problem for alpha, which
    is the reason it is the headline statistic.
    """
    by_stratum: Dict[str, Dict[str, Dict[str, str]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for stratum, unit_id, label in rows:
        by_stratum[stratum][unit_id][f"annotator_{len(by_stratum[stratum][unit_id])}"] = label

    names = list(order) + [s for s in sorted(by_stratum) if s not in set(order)]
    out: List[Dict[str, object]] = []
    for name in names:
        if name not in by_stratum:
            continue
        units = list(by_stratum[name].values())
        annotators = max((len(u) for u in units), default=0)
        out.append(
            {
                "stratum": name,
                "units": len(units),
                "annotators": annotators,
                "alpha": krippendorff_alpha(units),
            }
        )
    return out
