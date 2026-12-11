"""Load explicit USD-per-1,000-token prices from YAML or JSON."""
from __future__ import annotations

from math import isfinite
from pathlib import Path

import yaml

DEFAULT_PRICING_PATH = Path(__file__).with_name("pricing.yaml")


def load_pricing(path: str | Path = DEFAULT_PRICING_PATH) -> dict[str, tuple[float, float]]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):
        return {}
    models = data.get("models") if isinstance(data, dict) else None
    if not isinstance(models, dict):
        return {}

    prices = {}
    for model, entry in models.items():
        if not isinstance(model, str) or not isinstance(entry, dict):
            continue
        rates = (entry.get("input_price_per_1k"), entry.get("output_price_per_1k"))
        try:
            if all(type(rate) in (float, int) and isfinite(rate) and rate > 0 for rate in rates):
                prices[model] = (float(rates[0]), float(rates[1]))
        except OverflowError:
            continue
    return prices
