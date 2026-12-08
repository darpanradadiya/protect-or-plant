"""Every cutoff used to build the protect and plant lists.

The dashboard (Step 5) builds a Rules object from slider values and passes it to
src.scoring.build_lists. Percentile cutoffs are shares (0.67 = 67th percentile) of the
analysis hexagons. Equity fields never appear here: they are context only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

HEAT_MEASURES = ("air", "hi")        # air temperature (main) or heat index (sensitivity)
RANK_BASES = ("analysis", "all")     # ranks inside the 553 analysis hexagons (main) or the old all-hexagon ranks


@dataclass(frozen=True)
class Rules:
    # ---- which ranks to use
    heat_measure: str = "air"
    rank_basis: str = "analysis"

    # ---- protect list
    protect_leafy_pctile: float = 0.67      # 2019 canopy (2019-2024 file) at or above this percentile
    protect_loss_max: float = -1.0          # canopy change 2019-2024 (points) at or below this
    protect_prior_loss_max: float = -1.0    # Tier A: canopy change 2014-2019 (points) at or below this

    # ---- plant list
    plant_heat_min: float = 0.80            # heat rank at or above this
    plant_canopy_pctile: float = 0.20       # canopy 2024 at or below this percentile

    # ---- satellite check
    sat_hot_min: float = 0.60               # satellite rank at or above = still_hot
    sat_mixed_min: float = 0.40             # satellite rank from here to sat_hot_min = mixed
    shoreline_water_min: float = 0.01       # "contains water" = at least 1 percent of the land cover area is water

    # ---- labels and stability
    hot_3pm_top_share: float = 0.20         # hot_at_3pm = top 20 percent of 3 pm temperature (label only)
    core_max_misses: int = 1                # core = stays on its list in all of that list's scenarios but at most this many

    def __post_init__(self) -> None:
        if self.heat_measure not in HEAT_MEASURES:
            raise ValueError(f"heat_measure must be one of {HEAT_MEASURES}")
        if self.rank_basis not in RANK_BASES:
            raise ValueError(f"rank_basis must be one of {RANK_BASES}")
        for name in ["protect_leafy_pctile", "plant_heat_min", "plant_canopy_pctile", "sat_hot_min",
                     "sat_mixed_min", "shoreline_water_min", "hot_3pm_top_share"]:
            v = getattr(self, name)
            if not 0 <= v <= 1:
                raise ValueError(f"{name} must be between 0 and 1 (got {v})")
        if self.sat_mixed_min > self.sat_hot_min:
            raise ValueError("sat_mixed_min must not be above sat_hot_min")
        if self.protect_loss_max > 0 or self.protect_prior_loss_max > 0:
            raise ValueError("loss cutoffs are changes in points and must be 0 or negative")
        if self.core_max_misses < 0:
            raise ValueError("core_max_misses must be 0 or more")

    def with_(self, **changes) -> "Rules":
        return replace(self, **changes)


BASELINE = Rules()

# Hexagons to check in the field. They are plant list hexagons that the satellite does not confirm
# as hot, away from the shoreline (findings log F51). This is a flag, never a rule input.
FIELD_CHECK: dict[str, str] = {
    hex_id: ("Heat Watch measured air at street level from a car. Landsat sees roofs and ground from above. "
             "Tall downtown buildings can make the two disagree. This is a hypothesis, not a finding.")
    for hex_id in ("AA-10", "Y-9", "Y-10")
}

# Sensitivity scenarios: one rule changed at a time. "list" names the list whose rule inputs change.
# Scenarios that do not touch a list's rule inputs are left out of that list's stability score.
# The Tier A cutoff (protect_prior_loss_max) stays at -1.0 in every scenario: tiers set order, not
# membership, and the 1 point noise reason applies to both periods.
SCENARIOS: dict[str, dict] = {
    "heat index instead of air temperature": {"list": "plant", "changes": {"heat_measure": "hi"}},
    "plant heat cutoff 0.75": {"list": "plant", "changes": {"plant_heat_min": 0.75}},
    "plant heat cutoff 0.85": {"list": "plant", "changes": {"plant_heat_min": 0.85}},
    "plant canopy cutoff 15th percentile": {"list": "plant", "changes": {"plant_canopy_pctile": 0.15}},
    "plant canopy cutoff 25th percentile": {"list": "plant", "changes": {"plant_canopy_pctile": 0.25}},
    "protect leafy cutoff 60th percentile": {"list": "protect", "changes": {"protect_leafy_pctile": 0.60}},
    "protect leafy cutoff 75th percentile": {"list": "protect", "changes": {"protect_leafy_pctile": 0.75}},
    "protect loss cutoff -0.5 points": {"list": "protect", "changes": {"protect_loss_max": -0.5}},
    "protect loss cutoff -1.5 points": {"list": "protect", "changes": {"protect_loss_max": -1.5}},
    "ranks over all hexagons (old ranks)": {"list": "plant", "changes": {"rank_basis": "all"}},
}
