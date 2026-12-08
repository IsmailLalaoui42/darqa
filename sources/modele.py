"""Modele financier DARQA : 36 mois (janvier 2027 a decembre 2029), montants en MAD HT.

Ce module est la reference unique des chiffres : le classeur Excel, le dossier et le deck
utilisent les valeurs calculees ici. Toutes les valeurs de H sont des HYPOTHESES de l'equipe,
sauf mention d'une source dans SOURCES.
"""
from __future__ import annotations

MONTHS = 36
START_YEAR = 2027

H = {
    # Prix (MAD HT par mois)
    "prix_E": 199,        # offre Essentiel, forfait TPE jusqu'a 10 postes
    "prix_P": 25,         # offre PME, par utilisateur
    "prix_Pro": 35,       # offre Pro, par utilisateur (simulations vocales, conformite)
    "postes_E": 6, "postes_P": 20, "postes_Pro": 60,   # postes moyens par client
    "mes_Pro": 2500,      # frais de mise en service, offre Pro (une fois)
    # Acquisition : nouveaux clients payants par mois, annee 1 (a partir du mois 4) / 2 / 3
    "new_E": (4, 8, 14), "new_P": (2, 4, 7), "new_Pro": (0, 1, 2),
    "debut_ventes": 4,    # mois 1 a 3 : pilote gratuit avec 5 PME
    # Attrition mensuelle
    "churn_E": 0.020, "churn_P": 0.015, "churn_Pro": 0.010,
    # Canal fiduciaires
    "part_canal": 0.50, "commission": 0.20,
    # Cout variable par poste et par mois (IA, messagerie, stockage) : enveloppe prudente
    "cout_poste": 2.5,
    # Salaires bruts mensuels
    "sal_fondateur": (5000, 9000, 12000),  # par fondateur, an 1 a partir du mois 4
    "nb_fondateurs": 4,
    "charges": 0.2109,    # charges patronales CNSS/AMO/TFP (source secondaire, a confirmer)
    "recrues": [  # (poste, brut mensuel, mois d'arrivee)
        ("Développeur junior", 10000, 13),
        ("Chargé de comptes", 7000, 16),
        ("Ingénieur sécurité", 12000, 25),
        ("Support client darija", 6000, 28),
    ],
    # Charges fixes mensuelles par annee
    "hebergement": (1500, 3000, 6000),
    "marketing": (4000, 10000, 18000),     # an 1 a partir du mois 4
    "bureau": (2500, 5000, 8000),
    "comptable": 1500,
    "assurance": 500,
    # Charges ponctuelles (mois, libelle, montant)
    "ponctuel": [
        (1, "Création de la SARL", 6000),
        (1, "Dépôt de marque OMPIC (3 classes)", 5400),
        (1, "Recherche d'antériorité et conseil PI", 5000),
        (1, "Matériel", 20000),
        (2, "Contrats, CGV, accord de sous-traitance 09-08 (avocat)", 15000),
        (9, "Test d'intrusion externe", 15000),
        (18, "Test d'intrusion externe", 30000),
        (20, "Option brevet de procédé (dépôt OMPIC et conseil)", 40000),
        (30, "Test d'intrusion externe", 30000),
    ],
    # Financement (mois, source, montant)
    "financement": [
        (1, "Apport des fondateurs (capital SARL)", 100000),
        (4, "Tech Start, Innov Invest (hypothèse prudente)", 200000),
        (10, "Seed : business angels et fonds d'amorçage", 1200000),
        (12, "Innov Risk, avance remboursable (≤ 50 % des apports)", 600000),
    ],
}


def year_of(m: int) -> int:
    return (m - 1) // 12  # 0, 1, 2


def compute() -> dict:
    rows = {k: [0.0] * MONTHS for k in (
        "new_E", "new_P", "new_Pro", "cli_E", "cli_P", "cli_Pro",
        "ca_E", "ca_P", "ca_Pro", "ca_mes", "ca",
        "commissions", "cout_var", "sal_fond", "sal_recrues", "charges_soc",
        "hebergement", "marketing", "bureau", "comptable", "assurance", "ponctuel",
        "charges", "resultat", "financement", "tresorerie")}
    cli = {"E": 0.0, "P": 0.0, "Pro": 0.0}
    cash = 0.0
    for i in range(MONTHS):
        m = i + 1
        y = year_of(m)
        selling = m >= H["debut_ventes"]
        for s in ("E", "P", "Pro"):
            new = H["new_" + s][y] if selling else 0
            cli[s] = cli[s] * (1 - H["churn_" + s]) + new
            rows["new_" + s][i] = new
            rows["cli_" + s][i] = cli[s]
        rows["ca_E"][i] = cli["E"] * H["prix_E"]
        rows["ca_P"][i] = cli["P"] * H["postes_P"] * H["prix_P"]
        rows["ca_Pro"][i] = cli["Pro"] * H["postes_Pro"] * H["prix_Pro"]
        rows["ca_mes"][i] = rows["new_Pro"][i] * H["mes_Pro"]
        ca = rows["ca_E"][i] + rows["ca_P"][i] + rows["ca_Pro"][i] + rows["ca_mes"][i]
        rows["ca"][i] = ca
        rows["commissions"][i] = (ca - rows["ca_mes"][i]) * H["part_canal"] * H["commission"]
        postes = cli["E"] * H["postes_E"] + cli["P"] * H["postes_P"] + cli["Pro"] * H["postes_Pro"]
        rows["cout_var"][i] = postes * H["cout_poste"]
        rows["sal_fond"][i] = H["nb_fondateurs"] * H["sal_fondateur"][y] if selling else 0
        rows["sal_recrues"][i] = sum(b for _, b, start in H["recrues"] if m >= start)
        rows["charges_soc"][i] = (rows["sal_fond"][i] + rows["sal_recrues"][i]) * H["charges"]
        rows["hebergement"][i] = H["hebergement"][y]
        rows["marketing"][i] = H["marketing"][y] if selling else 0
        rows["bureau"][i] = H["bureau"][y]
        rows["comptable"][i] = H["comptable"]
        rows["assurance"][i] = H["assurance"]
        rows["ponctuel"][i] = sum(a for mm, _, a in H["ponctuel"] if mm == m)
        charges = sum(rows[k][i] for k in ("commissions", "cout_var", "sal_fond", "sal_recrues", "charges_soc",
                                            "hebergement", "marketing", "bureau", "comptable", "assurance", "ponctuel"))
        rows["charges"][i] = charges
        rows["resultat"][i] = ca - charges
        rows["financement"][i] = sum(a for mm, _, a in H["financement"] if mm == m)
        cash += rows["resultat"][i] + rows["financement"][i]
        rows["tresorerie"][i] = cash
    years = {}
    for k, v in rows.items():
        if k.startswith("cli_") or k == "tresorerie":
            years[k] = [v[11], v[23], v[35]]  # fin d'annee
        else:
            years[k] = [sum(v[0:12]), sum(v[12:24]), sum(v[24:36])]
    mrr_end = [rows["ca_E"][j] + rows["ca_P"][j] + rows["ca_Pro"][j] for j in (11, 23, 35)]
    breakeven = next((i + 1 for i in range(MONTHS) if rows["resultat"][i] > 0), None)
    return {"rows": rows, "years": years, "mrr_end": mrr_end, "arr_end": [x * 12 for x in mrr_end],
            "cash_min": min(rows["tresorerie"]), "cash_min_month": rows["tresorerie"].index(min(rows["tresorerie"])) + 1,
            "breakeven_month": breakeven,
            "financement_total": sum(a for _, _, a in H["financement"])}


if __name__ == "__main__":
    r = compute()
    y = r["years"]
    for k in ("cli_E", "cli_P", "cli_Pro", "ca", "charges", "resultat", "financement", "tresorerie"):
        print(f"{k:12}", [round(v) for v in y[k]])
    print("MRR fin", [round(v) for v in r["mrr_end"]], "ARR", [round(v) for v in r["arr_end"]])
    print("treso min", round(r["cash_min"]), "mois", r["cash_min_month"], "1er mois benef", r["breakeven_month"])
    print("treso mensuelle", [round(v / 1000) for v in r["rows"]["tresorerie"]])
    print("resultat mensuel", [round(v / 1000) for v in r["rows"]["resultat"]])
