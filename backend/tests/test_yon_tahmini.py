import numpy as np
import pandas as pd
import pytest

from scripts import yon_tahmini as yt


def _prices(n=900, seed=1):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    index = pd.bdate_range("2017-01-02", periods=n)
    return pd.DataFrame({"Open": np.r_[100, close[:-1]], "Close": close}, index=index)


def test_features_do_not_see_the_future():
    df = _prices()
    full = yt.build_rows(df, 252)
    cut = yt.build_rows(df.iloc[:700], 252)
    merged = cut.merge(full, on="tarih", suffixes=("", "_tam"))
    assert len(merged) == len(cut) > 0
    for column in yt.FEATURES:
        assert merged[column].to_numpy() == pytest.approx(merged[column + "_tam"].to_numpy())


def test_decision_days_do_not_overlap_and_label_is_forward():
    df = _prices()
    rows = yt.build_rows(df, 252)
    positions = df.index.get_indexer(rows["tarih"])
    assert set(np.diff(positions)) == {yt.HORIZON}
    i = positions[0]
    assert rows["ileri_getiri"].iloc[0] == pytest.approx(df["Close"].iloc[i + 5] / df["Close"].iloc[i] - 1)
    assert rows["bitis"].iloc[0] == df.index[i + 6]


def test_learned_model_trains_only_on_finished_labels(monkeypatch):
    rows = yt.build_rows(_prices(), 252)
    seen = []

    class Fake:
        def fit(self, x, y):
            seen.append(x.index)
            return self

        def predict(self, x):
            return np.ones(len(x))

    monkeypatch.setattr(yt, "make_model", lambda name: Fake())
    start = pd.Timestamp("2019-01-01")
    pred = yt.predict("lojistik", rows, start)
    assert pred.all() and len(seen) >= 2
    assert rows.loc[seen[0], "bitis"].max() < start


def test_costs_apply_on_every_position_change():
    net = yt.net_returns(np.array([1, 0, 1]), np.array([0.10, 0.50, 0.0]), 0.01)
    assert net == pytest.approx([0.99 * 1.10 - 1, -0.01, 0.99 * 0.99 - 1])


def test_always_up_has_no_edge_and_cannot_pass():
    rows = yt.build_rows(_prices(), 252).assign(varlik="A")
    result = yt.measure(rows, pd.Series(True, index=rows.index), blocks=12)
    assert result["hep_yukariya_fark_puan"][0] == 0
    assert result["dengeli_isabet_pct"][0] == pytest.approx(50)
    assert result["al_tut_net_fark_puan"][0] == pytest.approx(0)
    assert not yt.passed(result)


def test_development_stage_never_sees_locked_rows(monkeypatch):
    rows = yt.build_rows(_prices(2600), 252).assign(varlik="A")
    seen = []
    monkeypatch.setattr(yt, "measure", lambda r, p, b: seen.append(r) or {})
    yt.run_stage(rows, "gelistirme", ("donus",))
    assert seen[0]["bitis"].max() < yt.LOCK_START


def test_selection_prefers_accuracy_then_net_difference():
    r = lambda acc, diff: {"dengeli_isabet_pct": [acc], "al_tut_net_fark_puan": [diff]}
    assert yt.select({"a": r(52.0, -9), "b": r(51.0, 5)}) == "a"
    assert yt.select({"a": r(52.0, -9), "b": r(51.9, 5)}) == "b"


def test_locked_test_runs_only_once(tmp_path):
    (tmp_path / "yon_tahmini_kilitli.json").write_text("{}")
    assert yt.main(["kilitli", "--out", str(tmp_path)]) == 1
