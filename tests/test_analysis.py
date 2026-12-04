"""Run: python -m pytest tests"""
from pathlib import Path
import subprocess
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import generate_data


def test_speed_factor_falls_with_time():
    f = generate_data.speed_factor(pd.Series([0.5, 3, 12, 48, 200]).to_numpy())
    assert list(f) == sorted(f, reverse=True) and f[0] == 1.0


def test_pipeline_reproduces_headline_numbers():
    subprocess.run([sys.executable, "src/generate_data.py"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run([sys.executable, "src/run_analysis.py"], cwd=ROOT, check=True, capture_output=True)
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    assert int(h["leads"]) == 24_000
    assert abs(float(h["share_never_worked"]) - 0.279) < 0.001
    assert int(float(h["value_unworked_likely"])) == 7_766_435
    assert int(float(h["value_adjusted_likely"])) == 5_631_170


def test_adjusted_range_holds_the_planted_value():
    """The data plants what untouched leads were really worth; the corrected range must contain it,
    and the first-order estimate must sit above it (reps skip weaker leads)."""
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    low, high = float(h["value_adjusted_low"]), float(h["value_adjusted_high"])
    planted = float(h["planted_value"])
    assert low <= planted <= high
    assert float(h["value_type_only"]) > high


def test_capacity_plans_rank_as_reported():
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    assert float(h["plan_add_low"]) > float(h["plan_rerank_high"])
    assert float(h["plan_stretch_low"]) < 0 < float(h["plan_rerank_low"])
    assert h["top_swing"] == "Untouched leads against similar worked ones"


def test_value_cases_are_ordered():
    v = pd.read_csv(ROOT / "results" / "value_of_unworked.csv")
    assert (v.value_low <= v.value_likely).all() and (v.value_likely <= v.value_high).all()


def test_faster_follow_up_converts_more():
    s = pd.read_csv(ROOT / "results" / "conversion_by_speed.csv")
    assert s.opportunity_rate.is_monotonic_decreasing


def test_every_team_gets_a_review_with_next_steps():
    subprocess.run([sys.executable, "src/make_reviews.py"], cwd=ROOT, check=True, capture_output=True)
    pages = [p for p in (ROOT / "reviews").glob("*.md") if p.name != "README.md"]
    assert len(pages) == 7
    assert all("## Next steps" in p.read_text() and "1. **" in p.read_text() for p in pages)


def test_real_data_lead_score_sorts_new_leads():
    import pandas as pd
    from pathlib import Path
    t = pd.read_csv(Path(__file__).resolve().parents[1] / "real_data" / "results" / "lead_quality_tiers.csv")
    assert t.win_rate.is_monotonic_decreasing
    assert abs(t.share_of_wins.sum() - 1) < 0.01
    assert t.win_rate.iloc[0] > 3 * t.win_rate.iloc[-1]
