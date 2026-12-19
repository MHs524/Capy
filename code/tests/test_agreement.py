import math

import numpy as np
import pytest

from mhs.data import agreement_by_stratum, cohens_kappa, krippendorff_alpha


def test_kappa_perfect_agreement():
    labels = ["damage", "none", "uninformative", "none"]
    assert cohens_kappa(labels, labels) == 1.0


def test_kappa_known_two_by_two_table():
    # counts: [[20, 5], [10, 15]] -> po = 0.7, pe = 0.5, kappa = 0.4
    first = ["a"] * 25 + ["b"] * 25
    second = ["a"] * 20 + ["b"] * 5 + ["a"] * 10 + ["b"] * 15
    assert cohens_kappa(first, second) == pytest.approx(0.4)


def test_kappa_anti_agreement_is_negative():
    first = ["a", "a", "b", "b"]
    second = ["b", "b", "a", "a"]
    assert cohens_kappa(first, second) < 0


def test_alpha_perfect_agreement():
    units = [{"x": "damage", "y": "damage"}, {"x": "none", "y": "none"}]
    assert krippendorff_alpha(units) == pytest.approx(1.0)


def test_alpha_hand_computed_case():
    # four units, two coders; coincidence matrix [[4,1],[1,2]] gives alpha = 8/15
    units = [
        {"a": "A", "b": "A"},
        {"a": "A", "b": "A"},
        {"a": "B", "b": "B"},
        {"a": "A", "b": "B"},
    ]
    assert krippendorff_alpha(units) == pytest.approx(8.0 / 15.0, abs=1e-9)


def test_alpha_skips_units_with_one_label():
    units = [{"a": "A", "b": "A"}, {"a": "B"}]
    assert krippendorff_alpha(units) == pytest.approx(1.0)


def test_alpha_handles_three_annotators():
    units = [
        {"a": "A", "b": "A", "c": "A"},
        {"a": "B", "b": "B", "c": "A"},
    ]
    alpha = krippendorff_alpha(units)
    assert 0.0 < alpha < 1.0


def test_alpha_needs_pairable_units():
    assert math.isnan(krippendorff_alpha([{"a": "A"}]))


def test_agreement_by_stratum_reports_each_stratum():
    rows = [
        ("clear water", "u1", "damage"),
        ("clear water", "u1", "damage"),
        ("clear water", "u2", "none"),
        ("clear water", "u2", "none"),
        ("turbid", "u3", "damage"),
        ("turbid", "u3", "uninformative"),
    ]
    out = agreement_by_stratum(rows, order=["clear water", "turbid"])
    assert [r["stratum"] for r in out] == ["clear water", "turbid"]
    assert out[0]["alpha"] == pytest.approx(1.0)
    assert out[1]["units"] == 1
