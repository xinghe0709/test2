import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CapacityRule:
    canonical_name: str
    aliases: tuple[str, ...]


CAPACITY_RULES: tuple[CapacityRule, ...] = (
    CapacityRule("max point load", ("max point load",)),
    CapacityRule("max axle load", ("max axle load",)),
    CapacityRule("max uniform distributor load", ("max uniform distributor load",)),
    CapacityRule("max displacement size", ("max displacement size",)),
)


def _normalize_metric(line_lower: str) -> str | None:
    if "kpa" in line_lower or "kilopascal" in line_lower:
        return "kPa"
    if "kn" in line_lower or "kilonewton" in line_lower:
        return "kN"
    if "tonne" in line_lower or re.search(r"\bt\b", line_lower):
        return "t"
    return None


def _extract_number(raw_line: str) -> float | None:
    match = re.search(r"(-?\d+(?:\.\d+)?)", raw_line)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def _detect_capacity(line: str) -> tuple[str, str, float] | None:
    lower = line.lower()
    for rule in CAPACITY_RULES:
        if any(alias in lower for alias in rule.aliases):
            metric = _normalize_metric(lower)
            value = _extract_number(line)
            if metric is None or value is None:
                return None
            return (rule.canonical_name, metric, value)
    return None


def parse_design_criteria_to_assets(
    design_criteria_text: str,
    *,
    fallback_asset_name: str = "Extracted Asset",
) -> dict:
    """
    Parse LLM design criteria text into a stable JSON structure.
    """
    text = (design_criteria_text or "").strip()
    if not text:
        return {
            "locationName": None,
            "assets": [],
            "warnings": ["No design criteria text provided"],
        }

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    location_name: str | None = None
    assets: list[dict] = []
    warnings: list[str] = []

    current_asset: dict | None = None
    seen_caps: dict[str, dict] = {}

    def flush_current_asset():
        nonlocal current_asset, seen_caps
        if current_asset is None:
            return
        current_asset["loadCapacities"] = list(seen_caps.values())
        assets.append(current_asset)
        current_asset = None
        seen_caps = {}

    for line in lines:
        loc_match = re.match(r"^location\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
        if loc_match:
            location_name = loc_match.group(1).strip()
            continue

        asset_match = re.match(r"^asset(?:\s*name)?\s*[:\-]\s*(.+)$", line, re.IGNORECASE)
        if asset_match:
            flush_current_asset()
            current_asset = {"name": asset_match.group(1).strip(), "loadCapacities": []}
            continue

        cap = _detect_capacity(line)
        if cap:
            if current_asset is None:
                current_asset = {"name": fallback_asset_name, "loadCapacities": []}
            cap_name, metric, max_load = cap
            seen_caps[cap_name] = {
                "name": cap_name,
                "metric": metric,
                "maxLoad": max_load,
                "details": None,
            }

    flush_current_asset()

    if not assets:
        warnings.append("No assets/capacities could be parsed from criteria text")

    return {
        "locationName": location_name,
        "assets": assets,
        "warnings": warnings,
    }

