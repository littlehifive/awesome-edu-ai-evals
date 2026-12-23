"""OpenAI spend: prices, a committed ledger, and a guard that stops a run before it passes the cap.

Every script that calls OpenAI records each run here (costs.csv, committed), from the token counts
the API returns. Before a run, guard() compares the spend so far plus the run's projected cost with
the cap and exits if it would pass it, unless the run is given --allow-over.

Prices are dollars per million tokens, from https://developers.openai.com/api/docs/pricing
(checked 2026-12-22). Flex and Batch cost the same; reasoning tokens bill as output.

Usage:
    uv run scripts/costs.py            # spend so far, by stage and model
"""

from __future__ import annotations

import csv
import sys
from datetime import date

from common import ROOT

LEDGER = ROOT / "costs.csv"
CAP = 85.0  # dollars; the budget is about $80 and a little over is acceptable

# (input, cached input, output) per million tokens
PRICES = {
    "gpt-6-luna": {"flex": (0.05, 0.005, 0.25), "batch": (0.05, 0.005, 0.25), "default": (0.10, 0.01, 0.50)},
    "gpt-6.1-terra": {"flex": (0.50, 0.025, 2.50), "batch": (0.50, 0.025, 2.50), "default": (1.00, 0.05, 5.00)},
    "gpt-6.1-sol": {"flex": (1.00, 0.05, 5.00), "batch": (1.00, 0.05, 5.00), "default": (2.00, 0.10, 10.00)},
    "text-embedding-3-small": {"default": (0.02, 0.02, 0.0), "batch": (0.01, 0.01, 0.0)},
}
FIELDS = ["date", "stage", "model", "tier", "requests", "input_tokens", "cached_tokens", "output_tokens",
          "usd", "note"]


def price(model: str, tier: str) -> tuple[float, float, float]:
    tiers = PRICES[model]
    return tiers.get(tier) or tiers["default"]


def usd(model: str, tier: str, input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
    p_in, p_cached, p_out = price(model, tier)
    return ((input_tokens - cached_tokens) * p_in + cached_tokens * p_cached + output_tokens * p_out) / 1e6


def rows() -> list[dict]:
    if not LEDGER.exists():
        return []
    with LEDGER.open() as f:
        return list(csv.DictReader(f))


def spent() -> float:
    return sum(float(r["usd"]) for r in rows())


def record(stage: str, model: str, tier: str, requests: int, input_tokens: int, cached_tokens: int,
           output_tokens: int, note: str = "") -> float:
    """Append one run to the ledger and return its cost."""
    cost = usd(model, tier, input_tokens, cached_tokens, output_tokens)
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"date": date.today().isoformat(), "stage": stage, "model": model, "tier": tier,
                    "requests": requests, "input_tokens": input_tokens, "cached_tokens": cached_tokens,
                    "output_tokens": output_tokens, "usd": f"{cost:.4f}", "note": note})
    return cost


class Meter:
    """Totals a run's usage from API responses; write it with .save()."""

    def __init__(self, stage: str, model: str, tier: str, note: str = ""):
        self.stage, self.model, self.tier, self.note = stage, model, tier, note
        self.requests = self.input = self.cached = self.output = 0
        self.tiers: dict[str, int] = {}

    def add(self, usage, served_tier: str | None = None) -> None:
        """usage: an API usage object or dict with prompt_tokens, completion_tokens and
        prompt_tokens_details.cached_tokens. served_tier: the response's service_tier, so a request
        the API served at another tier is billed at that tier's price."""
        get = (lambda o, k: o.get(k) if isinstance(o, dict) else getattr(o, k, None))
        details = get(usage, "prompt_tokens_details") or {}
        self.requests += 1
        self.input += get(usage, "prompt_tokens") or 0
        self.cached += get(details, "cached_tokens") or 0
        self.output += get(usage, "completion_tokens") or 0
        if served_tier:
            self.tiers[served_tier] = self.tiers.get(served_tier, 0) + 1

    def cost(self) -> float:
        return usd(self.model, self.billed_tier(), self.input, self.cached, self.output)

    def billed_tier(self) -> str:
        # If any request came back at the default tier, bill the whole run at default: an
        # overestimate, never an underestimate.
        if self.tiers.get("default") or self.tiers.get("auto"):
            return "default"
        return self.tier

    def save(self) -> float:
        if not self.requests:
            return 0.0
        note = self.note
        if self.tiers and set(self.tiers) != {self.tier}:
            note = (note + " " if note else "") + "served tiers " + ", ".join(
                f"{k}={v}" for k, v in sorted(self.tiers.items()))
        cost = record(self.stage, self.model, self.billed_tier(), self.requests, self.input, self.cached,
                      self.output, note)
        print(f"cost: ${cost:.2f} for {self.requests} requests "
              f"(in={self.input:,}, cached={self.cached:,}, out={self.output:,}); "
              f"total spent ${spent():.2f} of ${CAP:.0f}", file=sys.stderr)
        return cost


def estimate_tokens(text: str) -> int:
    """A rough count: about four characters per token for English, rounded up."""
    return len(text) // 4 + 1


def guard(stage: str, model: str, tier: str, requests: int, input_tokens: int, output_tokens: int,
          cached_share: float = 0.0, allow_over: bool = False) -> float:
    """Print the projected cost of a run and exit if spend so far plus the projection passes CAP.

    cached_share: the expected share of input tokens billed at the cached rate (the fixed prompt).
    """
    cached = int(input_tokens * cached_share)
    projected = usd(model, tier, input_tokens, cached, output_tokens)
    so_far = spent()
    print(f"projected: ${projected:.2f} for {requests:,} requests to {model} ({tier}); "
          f"spent so far ${so_far:.2f}; cap ${CAP:.0f}", file=sys.stderr)
    if so_far + projected > CAP and not allow_over:
        sys.exit(f"stopping: this run would bring spend to about ${so_far + projected:.2f}, over the "
                 f"${CAP:.0f} cap. Pass --allow-over to run it anyway.")
    return projected


def main() -> None:
    by = {}
    for r in rows():
        key = (r["stage"], r["model"])
        by[key] = by.get(key, 0.0) + float(r["usd"])
    for (stage, model), cost in sorted(by.items()):
        print(f"{stage:<24} {model:<24} ${cost:8.2f}")
    print(f"{'total':<49} ${spent():8.2f} of ${CAP:.0f}")


if __name__ == "__main__":
    main()
