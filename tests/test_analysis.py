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
    assert abs(float(h["share_never_worked"]) - 0.285) < 0.001
    assert int(float(h["value_unworked_likely"])) == 7_277_982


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
