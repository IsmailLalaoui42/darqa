"""Exporte les chiffres du deck (deck_data.json) depuis modele.py et build_dossier.py : aucune valeur retapee."""
from __future__ import annotations

import json
from pathlib import Path

from common import ACCENT, DARK, oklch_to_hex
from modele import H, compute

import build_dossier as B  # constantes derivees (UE, CAC_Y2, MARGE, TAM, N_PM)

R = compute()
rows = R["rows"]


def clients(m: int) -> float:
    i = m - 1
    return rows["cli_E"][i] + rows["cli_P"][i] + rows["cli_Pro"][i]


data = {
    "years": R["years"],
    "mrr_end": R["mrr_end"], "arr_end": R["arr_end"],
    "cash_min": R["cash_min"], "cash_min_month": R["cash_min_month"],
    "breakeven_month": R["breakeven_month"], "financement_total": R["financement_total"],
    "tresorerie": rows["tresorerie"], "ca": rows["ca"],
    "clients": {m: clients(m) for m in (9, 12, 24, 36)},
    "H": {k: H[k] for k in ("prix_E", "prix_P", "prix_Pro", "postes_E", "postes_P", "postes_Pro", "mes_Pro",
                            "commission", "part_canal", "cout_poste", "marketing", "financement")},
    "ue": {k: {kk: u[kk] for kk in ("nom", "prix", "contrib", "ltv", "churn")} for k, u in B.UE.items()},
    # palette maison (OKLCH) ; surface et filet releves pour rester visibles au vidéoprojecteur
    "palette": {"bg": DARK["bg"], "bg2": oklch_to_hex(0.17, 0.012, 240), "fg": DARK["fg"], "muted": DARK["muted"],
                "line": oklch_to_hex(0.32, 0.012, 240), "accent": ACCENT},
    "cac_y2": B.CAC_Y2, "marge": B.MARGE, "tam": B.TAM, "n_pm": B.N_PM,
}
out = Path(__file__).with_name("deck_data.json")
out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok", out)
