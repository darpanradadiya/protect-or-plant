"""Step 6 report figures: the final heat rank and its spatial clusters.

The final heat rank is the measure the plant list uses: air temperature, ranked inside the 553 analysis
hexagons for each time of day, averaged, then ranked again (heat_rank_air_a in hex_scored.csv). Step 3 mapped
and clustered the heat index rank over all hexagons. Those figures stay as they are, for comparison.

Run after build_lists.py:  .venv/bin/python -I src/report_figures.py

Writes:
- reports/figures/fig_s6_map_heat_rank_final.png   map of the final heat rank
- reports/figures/fig_s6_lisa_heat_rank_final.png  local Moran's I clusters of the final heat rank
- reports/tables/tab_s6_heat_moran.csv (.tex)      global Moran's I, final rank and the Step 3 rank
- reports/tables/tab_s6_heat_lisa.csv (.tex)       cluster counts, final rank and the Step 3 rank
- reports/tables/step6_results.json                the numbers above plus list overlaps
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.colors as mcolors  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from esda import Moran, Moran_Local, fdr  # noqa: E402

from src import eda  # noqa: E402
from src import plot_style as ps  # noqa: E402
from src.common import PROCESSED  # noqa: E402

FINAL = "heat_rank_final"
OLD = "heat_rank_2019"
NAMES = {FINAL: "Final heat rank (air temperature, analysis set)",
         OLD: "Step 3 heat rank (heat index, all hexagons)"}


def lisa(aw, w, col: str) -> tuple[pd.Series, np.ndarray]:
    lm = Moran_Local(aw[col].to_numpy(dtype=float), w, permutations=eda.PERMUTATIONS, seed=eda.SEED)
    cat = pd.Series(np.where(lm.p_sim < eda.LISA_ALPHA, lm.q, 0), index=aw.index)
    return cat, lm.p_sim <= fdr(lm.p_sim, eda.LISA_ALPHA)


def main() -> None:
    ps.apply_style()
    m, nb = eda.load()
    scored = pd.read_csv(PROCESSED / "hex_scored.csv", index_col="hex_id", dtype={"tier": str})
    m[FINAL] = scored["heat_rank_air_a"].reindex(m.index)
    x0, y0, x1, y1 = m.total_bounds
    pad = 0.02 * (x1 - x0)
    eda.XLIM, eda.YLIM = (x0 - pad, x1 + pad), (y0 - pad, y1 + pad)
    a = m[m["in_analysis"]].copy()
    if a[FINAL].isna().any():
        raise RuntimeError("final heat rank is missing for some analysis hexagons")
    res: dict = {"n_analysis": int(len(a))}

    # Map of the final heat rank, as a percent: 80 = hotter than 80 percent of analysis hexagons.
    sub = f"{len(a)} analysis hexagons (25 ha each). Gray = not in analysis. Lines = neighborhoods."
    fig, _ = eda.base_map(m, nb, 100 * m[FINAL], ps.CMAP["heat"], mcolors.Normalize(0, 100),
                          "Final heat rank, July 2019 (air temperature, three times of day)", sub,
                          "Hotter than this percent of analysis hexagons")
    res["map"] = str(ps.save(fig, eda.FIG / "fig_s6_map_heat_rank_final.png").relative_to(ROOT))

    # Global Moran's I for the final rank and the Step 3 rank, on the same neighbor network.
    aw, w, islands, wdiag = eda.weights(a)
    res["weights"] = {k: v for k, v in wdiag.items() if k != "component_neighborhoods"}
    rows = []
    for col in [FINAL, OLD]:
        np.random.seed(eda.SEED)
        mi = Moran(aw[col].to_numpy(dtype=float), w, permutations=eda.PERMUTATIONS)
        rows.append({"measure": NAMES[col], "n": int(w.n), "moran_i": mi.I, "z_sim": mi.z_sim, "p_sim": mi.p_sim})
    moran = pd.DataFrame(rows)
    eda.write_table(moran, "tab_s6_heat_moran",
                    f"Global Moran's I of the two heat ranks, queen neighbors, {eda.PERMUTATIONS} permutations.",
                    fmt={"moran_i": "{:.3f}", "z_sim": "{:.1f}", "p_sim": "{:.3f}"})
    res["moran"] = moran.set_index("measure").to_dict("index")

    # Local clusters for both ranks; map for the final rank.
    counts, cats = [], {}
    for col in [FINAL, OLD]:
        cat, sig_fdr = lisa(aw, w, col)
        cats[col] = cat
        for q in [1, 4, 3, 2, 0]:
            counts.append({"measure": NAMES[col], "cluster": ps.LISA_LABEL["heat"][q] if q else "Not significant",
                           "hexagons": int((cat == q).sum()),
                           "hexagons_fdr": int(((cat == q) & sig_fdr).sum()) if q else int((~sig_fdr).sum())})
        if col == FINAL:
            res["lisa_map"] = str(eda.lisa_map(
                m, nb, cat, sig_fdr, islands, int(w.n), "heat",
                "Heat clusters, final heat rank (local Moran's I)",
                eda.FIG / "fig_s6_lisa_heat_rank_final.png").relative_to(ROOT))
    lt = pd.DataFrame(counts)
    eda.write_table(lt, "tab_s6_heat_lisa",
                    f"Local Moran's I cluster counts for the two heat ranks (pseudo p < {eda.LISA_ALPHA}). "
                    "hexagons_fdr = clusters that stay significant after a false discovery rate correction.")
    res["lisa"] = lt.to_dict("records")

    # How the final clusters relate to the lists and to the Step 3 clusters.
    hot_final, hot_old = cats[FINAL] == 1, cats[OLD] == 1
    plant = scored.index[scored["list"] == "plant"]
    res["hot_spots_final"] = int(hot_final.sum())
    res["hot_spots_old"] = int(hot_old.sum())
    res["hot_spots_both"] = int((hot_final & hot_old).sum())
    res["cool_spots_final"] = int((cats[FINAL] == 3).sum())
    res["plant_in_final_hot_spots"] = int(hot_final.reindex(plant).fillna(False).sum())
    res["n_plant"] = int(len(plant))
    res["hot_spots_final_by_neighborhood"] = aw.loc[hot_final, "neighborhood"].value_counts().head(8).to_dict()
    res["cool_spots_final_by_neighborhood"] = aw.loc[cats[FINAL] == 3, "neighborhood"].value_counts().head(8).to_dict()
    (eda.TAB / "step6_results.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("lisa",)}, indent=1, default=str))


if __name__ == "__main__":
    main()
