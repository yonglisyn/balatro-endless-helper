#!/usr/bin/env python3
"""
Generate a markdown report for a specific Balatro ante.

The script expects:
  - 93T2486W_analysis.json (ante data)
  - rare_jokers.json (list of rare jokers)
  - joker_icons/<rarity>/index.json files that map joker names to icon paths

Usage:
  python generate_ante_report.py --ante 11 --output ante_report.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

DATA_PATH = Path("93T2486W_analysis.json")
RARE_PATH = Path("rare_jokers.json")
POWER_PATH = Path("power_jokers.json")
ICON_INDEX_PATHS = [
    Path("joker_icons/rare/index.json"),
    Path("joker_icons/uncommon/index.json"),
    Path("joker_icons/misc/index.json"),
]


def load_json(path: Path) -> Dict:
    return json.loads(path.read_text())


def load_icon_indexes() -> Dict[str, str]:
    icons: Dict[str, str] = {}
    for idx_path in ICON_INDEX_PATHS:
        if idx_path.exists():
            icons.update(load_json(idx_path))
    return icons


def icon_html(name: str, icon_map: Dict[str, str]) -> str:
    path = icon_map.get(name)
    if not path:
        return "_icon not found_"
    return f'<img src="./{path}" alt="{name}" width="64">'


def mini_queue_index(shop_index: int) -> int:
    return (shop_index - 1) // 3 + 1


def format_table(rows: List[Dict], icon_map: Dict[str, str]) -> str:
    if not rows:
        return "_None found._\n"

    header = "| Joker | Shop Index | Mini-Queue Index | Icon |\n| --- | --- | --- | --- |\n"
    body_lines = []
    for row in rows:
        icon_cell = icon_html(row["Joker"], icon_map)
        body_lines.append(
            f'| {row["Joker"]} | {row["Index"]} | {row["MiniQueueIndex"]} | {icon_cell} |'
        )
    return header + "\n".join(body_lines) + "\n"


def gather_entries(
    ante_data: Dict,
    rare_jokers: List[str],
    power_jokers: List[str],
    icon_map: Dict[str, str],
) -> Dict[str, List[Dict]]:
    rare_set = set(rare_jokers)
    power_set = set(power_jokers)
    entries = {
        "negative": [],
        "rare": [],
        "power": [],
    }

    for entry in ante_data.get("ShopQueue", []):
        idx = entry["Index"]
        row = {
            "Joker": entry["Joker"],
            "Index": idx,
            "MiniQueueIndex": mini_queue_index(idx),
        }
        if entry.get("Tag") == "Negative":
            entries["negative"].append(row.copy())
        if entry["Joker"] in rare_set:
            entries["rare"].append(row.copy())
        if entry["Joker"] in power_set:
            entries["power"].append(row.copy())
    return entries


def build_report(
    ante_number: int,
    ante_data: Dict,
    rare_jokers: List[str],
    power_jokers: List[str],
    icons: Dict[str, str],
) -> str:
    entries = gather_entries(ante_data, rare_jokers, power_jokers, icons)
    lines = [f"## Ante {ante_number} Shop Highlights\n"]

    lines.append("### Negative-Tagged Jokers\n")
    lines.append(format_table(entries["negative"], icons))

    lines.append("### Rare Jokers\n")
    lines.append(format_table(entries["rare"], icons))

    lines.append("### Power Jokers\n")
    lines.append(format_table(entries["power"], icons))

    power_present = {row['Joker'] for row in entries["power"]}
    missing_power = [name for name in power_jokers if name not in power_present]
    if missing_power:
        lines.append(
            f"_Missing power jokers for this ante: {', '.join(missing_power)}._\n"
        )

    lines.append("_Mini-queue index uses `(shop index − 1) // 3 + 1`._\n")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an ante markdown report.")
    parser.add_argument("--ante", type=int, required=True, help="Ante number to report on")
    parser.add_argument(
        "--data",
        type=Path,
        default=DATA_PATH,
        help="Path to the analysis JSON file",
    )
    parser.add_argument(
        "--rare",
        type=Path,
        default=RARE_PATH,
        help="Path to the rare jokers JSON file",
    )
    parser.add_argument(
        "--power",
        type=Path,
        default=POWER_PATH,
        help="Path to the power jokers JSON file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("ante_report.md"),
        help="Output markdown path",
    )
    args = parser.parse_args()

    analysis = load_json(args.data)
    rare_jokers = load_json(args.rare)["rare_jokers"]
    power_jokers = load_json(args.power)["power_jokers"]
    icons = load_icon_indexes()

    ante_data = next(
        (ante for ante in analysis if ante["AnteNumber"] == args.ante),
        None,
    )
    if not ante_data:
        raise SystemExit(f"Ante {args.ante} not found in {args.data}")

    report = build_report(args.ante, ante_data, rare_jokers, power_jokers, icons)
    args.output.write_text(report)
    print(f"Wrote report for Ante {args.ante} to {args.output}")


if __name__ == "__main__":
    main()
