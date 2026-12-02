#!/usr/bin/env python3
"""Ring-level consistency ledger.

A reproducible, IQ-style consistency model: it reconciles reported scores,
a ring-to-level progression rule, an opponent-control simulation, a Nash
best-response check, and a Samuelson supply-demand check. It is not a
clinical test and it does not diagnose anyone.

The defaults are illustrative. Replace them with your own inputs.

Example:
  python3 tools/ring_level_ledger.py --scores 110 120 130 --base 120 \
      --points-per-level 8 --rings 3 --target 128 --out ./ledger_example

Output: ledger.json and a short printed verdict.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

DEFAULT_SCORES = [110.0, 120.0, 130.0]
DEFAULT_BASE = 120.0
DEFAULT_POINTS_PER_LEVEL = 8.0
DEFAULT_RINGS = 3.0
DEFAULT_CASES = [3.0, 4.0, 7.0, 10.0]
DEFAULT_TARGET = 128.0
DEFAULT_NO_SAMUELSON = [150.0, 160.0]
DEFAULT_RELIABILITY = 0.90
PRIOR_MEAN, PRIOR_SD = 100.0, 15.0


def round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def sem(reliability: float) -> float:
    return 15.0 * math.sqrt(1.0 - reliability)


def measured_line(scores: list[float], reliability: float) -> dict:
    n = len(scores)
    mean = statistics.mean(scores)
    median = statistics.median(scores)
    primary_sem = sem(reliability)
    se_mean = primary_sem / math.sqrt(n)
    precision = 1.0 / PRIOR_SD**2 + n / primary_sem**2
    posterior_mean = (PRIOR_MEAN / PRIOR_SD**2 + sum(scores) / primary_sem**2) / precision
    posterior_sd = math.sqrt(1.0 / precision)
    return {
        "scores": scores,
        "n": n,
        "mean": round(mean, 2),
        "median": median,
        "sem": round(primary_sem, 2),
        "se_mean": round(se_mean, 2),
        "ci95_mean": [round(mean - 1.96 * se_mean, 2), round(mean + 1.96 * se_mean, 2)],
        "bayesian_posterior": {
            "mean": round(posterior_mean, 2),
            "sd": round(posterior_sd, 2),
            "ci95": [
                round(posterior_mean - 1.96 * posterior_sd, 2),
                round(posterior_mean + 1.96 * posterior_sd, 2),
            ],
        },
    }


def conversion_cases(base: float, p_v: float, rings: float, cases: list[float]) -> dict:
    out = {}
    for x in cases:
        score = base + p_v * rings / x
        key = str(int(x)) if float(x).is_integer() else str(x)
        out[key] = {
            "X": x,
            "P_h": round(p_v / x, 3),
            "score": round(score, 2),
            "rounded": round_half_up(score),
        }
    return out


def opponent_simulation(
    base: float,
    p_v: float,
    rings: float,
    opponent_x: float,
    counter_x: float,
    ceiling: float,
) -> dict:
    opponent_price = p_v / opponent_x
    counter_price = p_v / counter_x
    opponent_score = base + rings * opponent_price
    counter_score = base + rings * counter_price
    opponent_effective = min(opponent_score, ceiling)
    return {
        "opponent_X": opponent_x,
        "opponent_score": round(opponent_score, 2),
        "opponent_effective_score": round(opponent_effective, 2),
        "counter_X": counter_x,
        "counter_score": round(counter_score, 2),
        "counter_rounded": round_half_up(counter_score),
        "ceiling": ceiling,
        "buffer_above_ceiling": round(counter_score - ceiling, 2),
        "recovery_points": round(counter_score - opponent_effective, 2),
        "exchange_rate_points_per_ring": round(counter_price - opponent_price, 3),
    }


def nash_commitment(
    base: float,
    p_v: float,
    rings: float,
    x: float,
    target: float,
    opponent_x: float,
    counter_x: float,
) -> dict:
    opponent_score = base + rings * p_v / opponent_x
    counter_score = base + rings * p_v / counter_x
    levels = math.floor((rings + 1e-9) / x)
    rings_after = rings - levels * x
    rings_to_next = (x - (rings % x)) % x
    current_total = base + p_v * (levels + rings_after / x)
    next_total = base + p_v * (levels + (1 if rings_to_next > 0 else 0))
    return {
        "short_run": {
            "opponent_X": opponent_x,
            "opponent_score": round(opponent_score, 2),
            "counter_X": counter_x,
            "counter_score": round(counter_score, 2),
            "counter_rounded": round_half_up(counter_score),
            "pure_nash_at_target": opponent_x == counter_x,
            "reading": (
                "Matching-pennies cycle: the opponent's best response to the "
                "counter is to raise X, and the owner's best response is to "
                "lower it. A stable target needs a binding rule the opponent "
                "cannot reset."
            ),
        },
        "commitment": {
            "levels_available": levels,
            "rings_after_levels": round(rings_after, 3),
            "rings_to_next_level": round(rings_to_next, 3),
            "current_total_score": round(current_total, 2),
            "next_level_total_score": round(next_total, 2),
            "gain_over_target": round(next_total - target, 2),
            "gain_over_opponent_control": round(next_total - opponent_score, 2),
            "reading": (
                "Complete levels first. The remaining rings stay exposed to "
                "the opponent's exchange rate."
            ),
        },
    }


def samuelson_equilibrium(
    base: float,
    p_v: float,
    rings: float,
    low: float,
    high: float,
    x: float,
) -> dict:
    price = p_v / x
    required = [(low - base) / price, (high - base) / price]
    clearing = base + rings * price
    return {
        "price_points_per_ring": round(price, 3),
        "supply_rings": rings,
        "required_rings": [round(required[0], 2), round(required[1], 2)],
        "excess_demand_rings": [round(required[0] - rings, 2), round(required[1] - rings, 2)],
        "clearing_score": round(clearing, 2),
        "clearing_score_rounded": round_half_up(clearing),
        "gap_to_range": [round(low - clearing, 2), round(high - clearing, 2)],
        "equilibrium": (
            f"No equilibrium at {low:g}-{high:g} with {rings:g} rings at "
            f"X={x:g}; the market-clearing score is {clearing:.2f}."
        ),
    }


def pv_required(target: float, base: float, x: float, rings: float) -> float:
    return (target - base) * x / rings


def pv_breakdown(
    base: float,
    p_v: float,
    rings: float,
    x: float,
    targets: list[float],
) -> dict:
    return {
        "formula": "score = base + rings * P_v / X; P_h = P_v / X",
        "current_P_v": p_v,
        "current_score": round(base + rings * p_v / x, 2),
        "marginal_points_per_P_v": round(rings / x, 3),
        "P_v_for_targets": {str(t): round(pv_required(t, base, x, rings), 2) for t in targets},
        "reading": (
            "Each +1 P_v adds rings/X points. A target far above the measured "
            "base is a vertical-weight demand, not a measured score."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ring-level consistency ledger (generic defaults).")
    parser.add_argument("--scores", nargs="+", type=float, default=DEFAULT_SCORES)
    parser.add_argument("--base", type=float, default=DEFAULT_BASE)
    parser.add_argument("--points-per-level", type=float, default=DEFAULT_POINTS_PER_LEVEL)
    parser.add_argument("--rings", type=float, default=DEFAULT_RINGS)
    parser.add_argument("--cases", nargs="+", type=float, default=DEFAULT_CASES)
    parser.add_argument("--target", type=float, default=DEFAULT_TARGET)
    parser.add_argument("--no-samuelson", nargs=2, type=float, default=DEFAULT_NO_SAMUELSON)
    parser.add_argument("--reliability", type=float, default=DEFAULT_RELIABILITY)
    parser.add_argument("--band", nargs=2, type=float, default=[110.0, 140.0])
    parser.add_argument("--opponent-x", type=float, default=10.0)
    parser.add_argument("--counter-x", type=float, default=4.0)
    parser.add_argument("--ceiling", type=float, default=125.0)
    parser.add_argument("--out", type=Path, default=Path("ledger_example"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    measured = measured_line(args.scores, args.reliability)
    cases = conversion_cases(args.base, args.points_per_level, args.rings, args.cases)
    sim = opponent_simulation(
        args.base, args.points_per_level, args.rings, args.opponent_x, args.counter_x, args.ceiling
    )
    nash = nash_commitment(
        args.base,
        args.points_per_level,
        args.rings,
        args.counter_x,
        args.target,
        args.opponent_x,
        args.counter_x,
    )
    samuelson = samuelson_equilibrium(
        args.base,
        args.points_per_level,
        args.rings,
        args.no_samuelson[0],
        args.no_samuelson[1],
        args.counter_x,
    )
    pv = pv_breakdown(
        args.base,
        args.points_per_level,
        args.rings,
        args.counter_x,
        [args.target, 140.0, 150.0, 160.0],
    )

    ledger = {
        "model": "ring-level consistency ledger",
        "boundary": "IQ-style consistency model, not a clinical test or diagnosis.",
        "inputs": {
            "scores": args.scores,
            "base": args.base,
            "points_per_level_P_v": args.points_per_level,
            "rings": args.rings,
            "cases_X": args.cases,
            "target": args.target,
            "no_samuelson": args.no_samuelson,
            "reliability": args.reliability,
            "band": args.band,
            "opponent_X": args.opponent_x,
            "counter_X": args.counter_x,
            "ceiling": args.ceiling,
        },
        "measured_line": measured,
        "conversion": {
            "formula": "score = base + P_v * rings / X; P_h = P_v / X; X = P_v / P_h",
            "cases": cases,
            "monopoly_4_to_1": cases.get("4"),
        },
        "opponent_simulation": sim,
        "nash_commitment": nash,
        "samuelson_equilibrium": samuelson,
        "pv_breakdown": pv,
        "verdict": {
            "measured_anchor": measured["median"],
            "conversion_rounded": cases.get("4", {}).get("rounded"),
            "target": args.target,
            "no_samuelson": args.no_samuelson,
            "reading": (
                "The measured line anchors the estimate; the 4:1 ledger converts "
                "rings to levels; the Samuelson check rejects ranges that demand "
                "more rings than are supplied."
            ),
        },
    }
    (args.out / "ledger.json").write_text(json.dumps(ledger, indent=2) + "\n")
    print(json.dumps(ledger["verdict"], indent=2))
    print(f"Wrote {args.out / 'ledger.json'}")


if __name__ == "__main__":
    main()
