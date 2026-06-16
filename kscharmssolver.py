
import json
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple, Set

# =========================================================
# CONFIG
# =========================================================

TALISMAN_SLOTS = [
    "cap",
    "watch",
    "coat",
    "pant",
    "belt",
    "weapon",
]

TALISMANS_PER_SLOT = 3
MAX_LEVEL = 11

# =========================================================
# COSTS / POWER / KVK
# =========================================================

# Upgrade X -> X+1
UPGRADE_DATA = {
    0: {"guide": 5, "design": 5, "power": 205700, "kvk": 625},
    1: {"guide": 40, "design": 15, "power": 288000, "kvk": 1250},
    2: {"guide": 60, "design": 40, "power": 370000, "kvk": 3125},
    3: {"guide": 80, "design": 100, "power": 452000, "kvk": 8750},
    4: {"guide": 100, "design": 200, "power": 576000, "kvk": 11250},
    5: {"guide": 120, "design": 300, "power": 700000, "kvk": 12500},
    6: {"guide": 140, "design": 400, "power": 824000, "kvk": 12500},
    7: {"guide": 200, "design": 400, "power": 948000, "kvk": 13000},
    8: {"guide": 300, "design": 400, "power": 1072000, "kvk": 14000},
    9: {"guide": 420, "design": 420, "power": 1196000, "kvk": 15000},
    10: {"guide": 560, "design": 420, "power": 1320000, "kvk": 16000},
}

# =========================================================
# RESULT OBJECT
# =========================================================

@dataclass
class Result:
    counts: Dict[int, int]
    remaining_guides: int
    remaining_designs: int
    total_power: int
    total_kvk: int
    upgrades_done: int

# =========================================================
# BUILD COUNTS
# =========================================================

def build_level_counts(talismans: Dict[str, List[int]]) -> Dict[int, int]:
    """
    Convert user gear format into:
    {
        level: number_of_talismans
    }
    """

    counter = Counter()

    for slot_levels in talismans.values():
        counter.update(slot_levels)

    return {
        level: counter.get(level, 0)
        for level in range(MAX_LEVEL + 1)
    }

# =========================================================
# STATE KEY
# =========================================================

def make_state_key(
    counts: Dict[int, int],
    guides: int,
    designs: int,
) -> Tuple:

    return (
        tuple(counts[level] for level in range(MAX_LEVEL + 1)),
        guides,
        designs,
    )

# =========================================================
# PARETO FILTER
# =========================================================

def pareto_filter(results):
    """
    Keep only non-dominated results.

    A result is dominated if another result has:
      - >= KVK
      - >= Power

    with at least one strict inequality.
    """

    pareto = []

    for candidate in results:

        dominated = False

        for other in results:

            if other is candidate:
                continue

            better_or_equal_kvk = (
                other.total_kvk >= candidate.total_kvk
            )

            better_or_equal_power = (
                other.total_power >= candidate.total_power
            )

            strictly_better = (
                other.total_kvk > candidate.total_kvk
                or other.total_power > candidate.total_power
            )

            if (
                better_or_equal_kvk
                and better_or_equal_power
                and strictly_better
            ):
                dominated = True
                break

        if not dominated:
            pareto.append(candidate)

    return pareto

# =========================================================
# SEARCH
# =========================================================

def search(
    counts: Dict[int, int],
    guides: int,
    designs: int,
    total_power: int,
    total_kvk: int,
    upgrades_done: int,
    leaves: List[Result],
    visited: Set[Tuple],
):

    state_key = make_state_key(counts, guides, designs)

    # already explored
    if state_key in visited:
        return

    visited.add(state_key)

    possible = False

    # Try all possible upgrades
    for level in range(MAX_LEVEL):

        # no talisman at this level
        if counts[level] <= 0:
            continue

        cost = UPGRADE_DATA[level]

        # not enough resources
        if (
            guides < cost["guide"]
            or designs < cost["design"]
        ):
            continue

        possible = True

        # clone state
        new_counts = counts.copy()

        # move one talisman from level -> level+1
        new_counts[level] -= 1
        new_counts[level + 1] += 1

        search(
            counts=new_counts,
            guides=guides - cost["guide"],
            designs=designs - cost["design"],
            total_power=total_power + cost["power"],
            total_kvk=total_kvk + cost["kvk"],
            upgrades_done=upgrades_done + 1,
            leaves=leaves,
            visited=visited,
        )

    # No more upgrades possible => final leaf
    if not possible:
        leaves.append(
            Result(
                counts=counts.copy(),
                remaining_guides=guides,
                remaining_designs=designs,
                total_power=total_power,
                total_kvk=total_kvk,
                upgrades_done=upgrades_done,
            )
        )

# =========================================================
# DISPLAY
# =========================================================

def display_result(result: Result, index: int):

    print("=" * 80)
    print(f"RESULT #{index}")
    print("=" * 80)

    print("\nTalismans per level:")

    for level in range(MAX_LEVEL + 1):

        count = result.counts[level]

        if count > 0:
            print(f"  Level {level}: {count}")

    print("\nStats:")
    print(f"  Upgrades done     : {result.upgrades_done}")
    print(f"  Total KVK points  : {result.total_kvk*70:,}")
    print(f"  Total Power gain  : {result.total_power:,}")
    print(f"  Remaining Guides  : {result.remaining_guides:,}")
    print(f"  Remaining Designs : {result.remaining_designs:,}")

    print()

# =========================================================
# MAIN
# =========================================================

def main():

    # -----------------------------------------------------
    # LOAD INPUT
    # -----------------------------------------------------

    with open("gear.json", "r") as f:
        gear = json.load(f)

    guides = gear["resources"]["guides"]
    designs = gear["resources"]["designs"]

    counts = build_level_counts(gear["talismans"])

    # -----------------------------------------------------
    # SEARCH
    # -----------------------------------------------------

    leaves = []
    visited = set()

    search(
        counts=counts,
        guides=guides,
        designs=designs,
        total_power=0,
        total_kvk=0,
        upgrades_done=0,
        leaves=leaves,
        visited=visited,
    )

    # -----------------------------------------------------
    # PARETO FILTER
    # -----------------------------------------------------

    leaves = pareto_filter(leaves)

    # -----------------------------------------------------
    # SORT RESULTS
    # -----------------------------------------------------

    leaves.sort(
        key=lambda x: (
            -x.total_kvk,
            -x.total_power
        )
    )

    # -----------------------------------------------------
    # RESULTS
    # -----------------------------------------------------

    print("\n")
    print("=" * 80)
    print(f"FOUND {len(leaves)} FINAL STATES")
    print("=" * 80)
    print("\n")

    MAX_RESULTS = 50

    for i, result in enumerate(leaves[:MAX_RESULTS], start=1):
        display_result(result, i)


# =========================================================
# EXPOSE SOLVE FOR APP
# =========================================================

def solve(
    talismans,
    guides,
    designs,
    apply_pareto=True
):
    counts = build_level_counts(talismans)

    leaves = []
    visited = set()

    search(
        counts=counts,
        guides=guides,
        designs=designs,
        total_power=0,
        total_kvk=0,
        upgrades_done=0,
        leaves=leaves,
        visited=visited,
    )

    if apply_pareto:
        leaves = pareto_filter(leaves)

    leaves.sort(
        key=lambda x: (
            -x.total_kvk,
            -x.total_power
        )
    )

    return leaves
# =========================================================

if __name__ == "__main__":
    main()