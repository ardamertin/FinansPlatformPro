"""VaR iyileştirme araştırma betiği — ağsız (sentetik seriler)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from scripts import var_dogruluk as vd
from scripts import var_iyilestirme as vi


def make_df(n: int = 1600, seed: int = 1, vol: float = 0.015) -> pd.DataFrame:
    idx = pd.date_range(end="2026-12-10", periods=n, freq="B")
    r = np.random.default_rng(seed).normal(0, vol, n)
    return pd.DataFrame({"Close": 100 * np.exp(np.cumsum(r))}, index=idx)


def fake_score(violations95: int, violations99: int, loss: float, total: float = 0.0, n: int = 200) -> dict:
    def level(x, expected):
        return {"violations": x, "observations": n, "expected_violation_pct": expected, "quantile_loss": loss}

    return {"levels": {"95": level(violations95, 5.0), "99": level(violations99, 1.0)}, "score": total}


def test_ewma_varyansi_mevcut_tabanla_ayni():
    close = make_df(400)["Close"].to_numpy()
    sd = np.sqrt(vi.ewma_variances(np.diff(np.log(close)), 0.94)[-1] * 30)
    assert vd.ewma_var(close, 30)[95] == pytest.approx(1 - np.exp(-1.6448536270 * sd), rel=1e-6)


def test_student_t_kalin_kuyrugu_bulur_ve_derece_sinirlidir():
    rng = np.random.default_rng(0)
    df, scale = vi.fit_student_t(0.01 * rng.standard_t(4, 4000))
    assert 3 < df < 5.5 and scale == pytest.approx(0.01, rel=0.1)
    assert vi.fit_student_t(0.01 * rng.standard_t(1.2, 2000))[0] == 2.5


@pytest.mark.parametrize("name", list(vi.CANDIDATES))
def test_adaylar_tekrarlanabilir_ve_yuzde99_daha_buyuk(name):
    df = make_df(500)
    first = vi.candidate_var(df, name, 0.0005, 30, 1000)
    assert first == vi.candidate_var(df, name, 0.0005, 30, 1000)
    assert 0 < first[95] < first[99] < 1


def test_sifir_suruklenme_urun_suruklenmesini_yok_sayar():
    df = make_df(500)
    assert vi.candidate_var(df, "ewma94_sifir", 0.01, 30, 500) == vi.candidate_var(df, "ewma94_sifir", 0.0, 30, 500)
    assert vi.candidate_var(df, "ewma94_urun", 0.01, 30, 500)[95] < vi.candidate_var(df, "ewma94_urun", 0.0, 30, 500)[95]


def test_gelistirme_verisi_kilitli_donemi_icermez_ve_adaylar_gelecegi_gormez():
    frames = {"A": make_df(), "B": make_df(1500, seed=2)}
    dev = vi.development_frames(frames)
    first_locked = min(d.index[vi.lock_start(d)] for d in frames.values())
    records = vi.evaluate_frames(dev, vi.development_start, ["fhs94_sifir"], 200)
    assert all(d.index[-1] < first_locked for d in dev.values())
    assert all(r["end"].max() < first_locked for r in records.values())
    changed = dev["A"].copy()
    day = records["A"]["date"].iloc[0]
    changed.loc[changed.index > day, "Close"] *= 0.5
    again = vi.evaluate_frames({"A": changed}, vi.development_start, ["fhs94_sifir"], 200)["A"]
    assert again["fhs94_sifir_95"].iloc[0] == records["A"]["fhs94_sifir_95"].iloc[0]


def test_kantil_kaybi_bilinen_deger():
    rec = pd.DataFrame({"ret": [-0.2, 0.0], "x_95": [0.1, 0.1], "scale": [1.0, 0.5]})
    assert vi.quantile_loss(rec, "x", 95) == pytest.approx([0.95 * 0.1, 0.05 * 0.1 / 0.5])


def test_secim_kurali():
    scores = {"model": fake_score(20, 5, 0.10, 30), "ewma94_urun": fake_score(10, 2, 0.11, 0.1),
              "fhs94_urun": fake_score(11, 2, 0.09, 2.0), "fhs97_urun": fake_score(12, 2, 0.08, 2.9),
              "student_t_urun": fake_score(12, 2, 0.05, 9.0)}
    assert vi.select(scores) == "fhs97_urun"  # en iyi skor kayıptan elenir; fark < 1 ise kaybı küçük olan
    assert vi.select({"model": fake_score(20, 5, 0.1), "ewma94_urun": fake_score(10, 2, 0.2)}) is None


def test_iyilesme_uc_kosulu_birden_ister():
    current = fake_score(20, 5, 0.10)
    assert vi.improvement(current, fake_score(10, 2, 0.09))["improved"]
    assert not vi.improvement(current, fake_score(19, 5, 0.09))["improved"]  # 0,5 puan yetmez
    assert not vi.improvement(current, fake_score(10, 7, 0.09))["improved"]
    assert not vi.improvement(current, fake_score(10, 2, 0.11))["improved"]


def test_kilitli_test_yalnizca_bir_kez(tmp_path, monkeypatch):
    frames = {"A": make_df()}
    monkeypatch.setattr(vi, "_load", lambda out: (frames, {"A": "ABD"}))
    with pytest.raises(FileNotFoundError):
        vi.phase_locked(tmp_path)  # önce geliştirme aşaması
    (tmp_path / "gelistirme.json").write_text(json.dumps({"selected": "ewma94_sifir"}), encoding="utf-8")
    vi.phase_locked(tmp_path)
    rep = json.loads((tmp_path / "kilitli.json").read_text(encoding="utf-8"))
    assert set(rep["scores"]) == {*vd.METHODS, "ewma94_sifir"} and isinstance(rep["improved"], bool)
    with pytest.raises(SystemExit):
        vi.phase_locked(tmp_path)


def test_paralel_calisma_sonucu_degistirmez():
    frames = {"A": make_df(900), "B": make_df(900, seed=2)}
    one = vi.evaluate_frames(frames, vi.development_start, ["student_t_sifir"], 100)
    two = vi.evaluate_frames(frames, vi.development_start, ["student_t_sifir"], 100, workers=2)
    for symbol in frames:
        pd.testing.assert_frame_equal(one[symbol], two[symbol])


def test_urundeki_var_kilitli_testte_olculen_yontemle_ayni():
    from backend.services import ai_engine

    df = make_df(500)
    risk = ai_engine.forecast(df, horizon=30, simulations=1000, seed=vd.MODEL_SEED)["risk"]
    assert risk["var_95_pct"] == pytest.approx(100 * vi.candidate_var(df, "fhs97_sifir", 0.0, 30, 1000)[95], abs=1e-4)
