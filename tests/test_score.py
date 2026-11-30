
from datetime import date, timedelta

from outreach.score import ScoreConfig, price_fit_factor, recency_factor, score

CFG = ScoreConfig(as_of=date(2026, 11, 20), price_band=(300_000, 400_000))
RECENT = date(2026, 11, 1)


def test_more_closings_rank_higher():
    assert score(5, RECENT, 5, 350_000, CFG) > score(2, RECENT, 5, 350_000, CFG)


def test_recency_half_life():
    assert recency_factor(CFG.as_of - timedelta(days=180), CFG) == 0.5


def test_closer_and_in_band_rank_higher():
    assert score(3, RECENT, 2, 350_000, CFG) > score(3, RECENT, 30, 350_000, CFG)
    assert price_fit_factor(350_000, CFG) == 1.0 > price_fit_factor(450_000, CFG) > price_fit_factor(600_000, CFG)


def test_zero_closings_scores_zero():
    assert score(0, RECENT, 1, 350_000, CFG) == 0 and score(None, None, None, None, CFG) == 0
