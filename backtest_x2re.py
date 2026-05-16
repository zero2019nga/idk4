"""
Offline x.2re backtest helper.

This file is NOT used by the Discord bot at runtime.
It is here so you can later paste/export history and test whether x.2re
beats random for specific mine/safespot settings.
"""

import math
from x2re_engine.x2re_model import pick_spread

def random_survival_probability(total_tiles=25, mines=5, safes=7):
    if safes > total_tiles - mines:
        return 0.0
    return math.comb(total_tiles - mines, safes) / math.comb(total_tiles, safes)

def survived(predicted_safe, actual_bombs):
    return not bool(set(predicted_safe) & set(actual_bombs))

def summarize(results, mines=5, safes=7):
    tested = len(results)
    wins = sum(1 for x in results if x)
    baseline = random_survival_probability(25, mines, safes)
    return {
        "tested": tested,
        "survived": wins,
        "model_rate": round((wins / tested) * 100, 2) if tested else 0,
        "random_baseline": round(baseline * 100, 2),
        "edge": round(((wins / tested) - baseline) * 100, 2) if tested else 0,
    }
