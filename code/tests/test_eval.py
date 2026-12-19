import numpy as np
import pytest

from mhs.eval import (
    Record,
    cluster_bootstrap,
    dice,
    false_alarm_rate,
    group_holdout,
    iou,
    latex_table,
    missed_defect_rate,
    pareto_front,
    visibility_holdout,
)


def make_records():
    records = []
    for site in ("A", "B", "C", "D"):
        for sensor in ("rgb", "sonar"):
            for k in range(5):
                records.append(
                    Record(
                        record_id=f"{site}-{sensor}-{k}",
                        site=site,
                        sensor=sensor,
                        visibility=0.2 + 0.1 * k,
                    )
                )
    return records


def test_group_holdout_never_splits_a_group():
    records = make_records()
    train, test = group_holdout(records, "site", seed=1)
    train_sites = {records[i].site for i in train}
    test_sites = {records[i].site for i in test}
    assert not (train_sites & test_sites)
    assert len(train) + len(test) == len(records)


def test_group_holdout_is_deterministic():
    records = make_records()
    a = group_holdout(records, "sensor", seed=7)
    b = group_holdout(records, "sensor", seed=7)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_group_holdout_needs_two_groups():
    records = [Record("x", "A", "rgb", 1.0), Record("y", "A", "rgb", 1.0)]
    with pytest.raises(ValueError):
        group_holdout(records, "site")


def test_visibility_holdout_splits_on_the_covariate():
    records = make_records()
    train, test = visibility_holdout(records, threshold=0.4)
    assert all(records[i].visibility > 0.4 for i in train)
    assert all(records[i].visibility <= 0.4 for i in test)


def test_iou_and_dice_extremes():
    m = np.zeros((4, 4), dtype=bool)
    m[1:3, 1:3] = True
    assert iou(m, m) == 1.0
    assert dice(m, m) == 1.0
    assert iou(m, np.zeros_like(m)) == 0.0


def test_missed_defect_rate_counts_defects_not_pixels():
    target = np.zeros((10, 10), dtype=bool)
    target[2:4, 2:4] = True
    found = target.copy()
    lost = np.zeros_like(target)
    assert missed_defect_rate([found, found], [target, target]) == 0.0
    assert missed_defect_rate([found, lost], [target, target]) == 0.5


def test_single_pixel_prediction_cannot_pass_min_overlap():
    target = np.zeros((10, 10), dtype=bool)
    target[0:5, 0:5] = True
    speck = np.zeros_like(target)
    speck[0, 0] = True
    assert missed_defect_rate([speck], [target], min_overlap=0.1) == 1.0


def test_false_alarm_rate_measures_area_share():
    target = np.zeros((4, 4), dtype=bool)
    target[0, 0] = True
    pred = np.zeros_like(target)
    pred[0, 0] = True
    pred[1, 1] = True
    assert false_alarm_rate([pred], [target]) == 0.5


def test_pareto_front_drops_dominated_points():
    risk = [0.05, 0.06, 0.04]
    coverage = [0.5, 0.6, 0.4]
    effort = [0.5, 0.4, 0.6]
    front = pareto_front(risk, coverage, effort)
    assert 1 in front, "the point with best coverage and least effort must survive"
    assert len(front) <= 3


def test_cluster_bootstrap_interval_brackets_the_mean():
    rng = np.random.default_rng(3)
    values, clusters = [], []
    for site in range(8):
        for _ in range(20):
            values.append(rng.normal(0.2 + 0.02 * site, 0.05))
            clusters.append(f"site-{site}")
    point, low, high = cluster_bootstrap(values, clusters, n_resamples=500, seed=1)
    assert low < point < high


def test_cluster_bootstrap_refuses_two_clusters():
    point, low, high = cluster_bootstrap([0.1, 0.2], ["a", "b"])
    assert np.isnan(low) and np.isnan(high)


def test_latex_table_escapes_and_refuses_ragged_rows():
    out = latex_table(["method", "rate"], [["ours_1", "0.05"]], "A caption", "t1")
    assert r"\_1" in out and r"\toprule" in out and r"\end{table}" in out
    with pytest.raises(ValueError):
        latex_table(["a", "b"], [["only one"]], "c", "t2")
