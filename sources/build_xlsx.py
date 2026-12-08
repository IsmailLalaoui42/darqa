"""Genere 05_Plan_financier_DARQA.xlsx : hypotheses, calcul mensuel en formules, synthese annuelle."""
from __future__ import annotations

import sys
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

from common import ACCENT, ACCENT_INK, LIGHT, MOIS
from modele import H, MONTHS, START_YEAR

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "05_Plan_financier_DARQA.xlsx"

wb = xlsxwriter.Workbook(str(OUT), {"strings_to_urls": False})
wb.set_properties({"title": "DARQA, plan financier 2027-2029", "subject": "Atelier Imaginez votre startup",
                   "comments": "Montants en MAD HT. Hypotheses de l'equipe, sources dans l'onglet Sources."})
SANS, MONO, SERIF = "Segoe UI", "IBM Plex Mono", "Georgia"
base = {"font_name": SANS, "font_size": 10, "font_color": LIGHT["fg"], "valign": "vcenter"}
F = lambda **k: wb.add_format({**base, **k})  # noqa: E731
f_title = F(font_name=SERIF, font_size=20)
f_cap = F(font_name=MONO, font_size=8, font_color=LIGHT["muted"])
f_head = F(font_name=MONO, font_size=8, font_color=LIGHT["muted"], bottom=1, bottom_color=LIGHT["line"], align="right")
f_headl = F(font_name=MONO, font_size=8, font_color=LIGHT["muted"], bottom=1, bottom_color=LIGHT["line"])
f_lab = F(bottom=1, bottom_color=LIGHT["line"])
f_lab_b = F(bold=True, bottom=1, bottom_color=LIGHT["fg"])
f_sec = F(font_name=MONO, font_size=8, font_color=ACCENT_INK, bold=True)
f_num = F(font_name=MONO, num_format="#,##0;-#,##0;\"–\"", bottom=1, bottom_color=LIGHT["line"])
f_num_b = F(font_name=MONO, bold=True, num_format="#,##0;-#,##0;\"–\"", bottom=1, bottom_color=LIGHT["fg"])
f_num1 = F(font_name=MONO, num_format="#,##0.0;-#,##0.0;\"–\"", bottom=1, bottom_color=LIGHT["line"])
f_cash = F(font_name=MONO, bold=True, font_color=ACCENT_INK, num_format="#,##0;-#,##0", bottom=1, bottom_color=ACCENT)
f_in = F(font_name=MONO, num_format="#,##0.##", bg_color=LIGHT["bg2"], bottom=1, bottom_color=LIGHT["line"])
f_pct = F(font_name=MONO, num_format="0.00%", bg_color=LIGHT["bg2"], bottom=1, bottom_color=LIGHT["line"])
f_txt = F(bottom=1, bottom_color=LIGHT["line"], text_wrap=True)
f_link = F(font_color=ACCENT_INK, underline=1, bottom=1, bottom_color=LIGHT["line"])

# ---------------------------------------------------------------- Hypotheses
hy = wb.add_worksheet("Hypothèses")
hy.hide_gridlines(2)
hy.set_column("A:A", 2)
hy.set_column("B:B", 52)
hy.set_column("C:E", 14)
hy.set_column("F:F", 60)
hy.write("B2", "DARQA · hypothèses du plan", f_title)
hy.write("B3", "CELLULES GRISÉES = HYPOTHÈSES MODIFIABLES · MAD HT · L'ONGLET MENSUEL SE RECALCULE", f_cap)
names = {}


def put(row, label, values, fmt=f_in, note="", name=None):
    hy.write(row, 1, label, f_lab)
    vals = values if isinstance(values, (list, tuple)) else [values]
    for j, v in enumerate(vals):
        hy.write(row, 2 + j, v, fmt)
    hy.write(row, 5, note, f_txt)
    if name:
        if len(vals) == 1:
            wb.define_name(name, f"='Hypothèses'!$C${row + 1}")
        else:
            wb.define_name(name, f"='Hypothèses'!$C${row + 1}:${xl_col_to_name(1 + len(vals))}${row + 1}")
        names[name] = row


r = 5
hy.write(r, 1, "PRIX ET OFFRES", f_sec); r += 1
hy.write_row(r, 1, ["Paramètre", "Valeur", "", "", "Commentaire"], f_headl); r += 1
put(r, "Essentiel : forfait mensuel TPE (≤ 10 postes)", H["prix_E"], note="Sous le coût d'un seul abonnement de messagerie par poste chez les grands éditeurs", name="prix_E"); r += 1
put(r, "PME : prix par utilisateur et par mois", H["prix_P"], note="Repère : KnowBe4 SAT Foundation 2,40 $ par poste et par mois (25-50 postes, mai 2026)", name="prix_P"); r += 1
put(r, "Pro : prix par utilisateur et par mois", H["prix_Pro"], note="Repère : KnowBe4 SAT Advanced 3,75 $ ; 1 $ = 10,152 MAD (BAM, 07/12/2026)", name="prix_Pro"); r += 1
put(r, "Postes moyens, client Essentiel", H["postes_E"], note="Sert au coût variable", name="postes_E"); r += 1
put(r, "Postes moyens, client PME", H["postes_P"], name="postes_P"); r += 1
put(r, "Postes moyens, client Pro", H["postes_Pro"], name="postes_Pro"); r += 1
put(r, "Frais de mise en service, offre Pro (une fois)", H["mes_Pro"], name="mes_Pro"); r += 1
r += 1
hy.write(r, 1, "ACQUISITION ET ATTRITION", f_sec); r += 1
hy.write_row(r, 1, ["Paramètre", "An 1", "An 2", "An 3", "Commentaire"], f_headl); r += 1
put(r, "Nouveaux clients Essentiel par mois", list(H["new_E"]), note="An 1 : à partir du mois de lancement des ventes", name="new_E"); r += 1
put(r, "Nouveaux clients PME par mois", list(H["new_P"]), name="new_P"); r += 1
put(r, "Nouveaux clients Pro par mois", list(H["new_Pro"]), name="new_Pro"); r += 1
put(r, "Mois de lancement des ventes", H["debut_ventes"], note="Mois 1 à 3 : pilote gratuit avec 5 PME (TRL 6)", name="debut_ventes"); r += 1
put(r, "Attrition mensuelle, Essentiel", H["churn_E"], f_pct, name="churn_E"); r += 1
put(r, "Attrition mensuelle, PME", H["churn_P"], f_pct, name="churn_P"); r += 1
put(r, "Attrition mensuelle, Pro", H["churn_Pro"], f_pct, name="churn_Pro"); r += 1
put(r, "Part des abonnements vendus par les fiduciaires", H["part_canal"], f_pct, name="part_canal"); r += 1
put(r, "Commission récurrente des fiduciaires", H["commission"], f_pct, name="commission"); r += 1
put(r, "Coût variable par poste et par mois (IA, messagerie, stockage)", H["cout_poste"], note="Enveloppe prudente ; l'inférence IA seule coûte bien moins (modèle de langage léger : 0,10 $ / 0,50 $ par million de jetons)", name="cout_poste"); r += 1
r += 1
hy.write(r, 1, "ÉQUIPE", f_sec); r += 1
hy.write_row(r, 1, ["Paramètre", "An 1", "An 2", "An 3", "Commentaire"], f_headl); r += 1
put(r, "Salaire brut mensuel par fondateur", list(H["sal_fondateur"]), note="An 1 : à partir du mois 4 ; SMIG 2026 ≈ 3 422,72 MAD brut (17,92 × 191 h)", name="sal_fondateur"); r += 1
put(r, "Nombre de fondateurs", H["nb_fondateurs"], name="nb_fondateurs"); r += 1
put(r, "Charges patronales (CNSS, AMO, TFP)", H["charges"], f_pct, note="Taux de sources secondaires : à confirmer avec l'expert-comptable", name="charges"); r += 1
hy.write_row(r, 1, ["Recrutement", "Brut mensuel", "Mois d'arrivée", "", ""], f_headl); r += 1
rec0 = r
for poste, brut, start in H["recrues"]:
    hy.write(r, 1, poste, f_lab); hy.write(r, 2, brut, f_in); hy.write(r, 3, start, f_in); r += 1
wb.define_name("rec_brut", f"='Hypothèses'!$C${rec0 + 1}:$C${r}")
wb.define_name("rec_mois", f"='Hypothèses'!$D${rec0 + 1}:$D${r}")
r += 1
hy.write(r, 1, "CHARGES FIXES MENSUELLES", f_sec); r += 1
hy.write_row(r, 1, ["Poste", "An 1", "An 2", "An 3", "Commentaire"], f_headl); r += 1
put(r, "Hébergement, supervision, outils", list(H["hebergement"]), name="hebergement"); r += 1
put(r, "Marketing (salons, contenus, partenariats)", list(H["marketing"]), note="An 1 : à partir du mois de lancement", name="marketing"); r += 1
put(r, "Bureau (incubateur puis local)", list(H["bureau"]), name="bureau"); r += 1
put(r, "Expert-comptable", H["comptable"], name="comptable"); r += 1
put(r, "Assurance responsabilité civile professionnelle", H["assurance"], name="assurance"); r += 1
r += 1
hy.write(r, 1, "CHARGES PONCTUELLES", f_sec); r += 1
hy.write_row(r, 1, ["Objet", "Montant", "Mois", "", "Commentaire"], f_headl); r += 1
p0 = r
notes_p = {"Depot de marque OMPIC (3 classes)": "1 800 MAD par classe pour une société (source tierce, à confirmer sur ompic.ma) ; classes 9, 41, 42",
           "Option brevet de procede (depot OMPIC et conseil)": "Option : décision au mois 18 selon l'avis du conseil en PI"}
import unicodedata


def ascii_key(t: str) -> str:
    """Cle sans accents : modele.py a ete accentue apres l'ecriture de ces tables de libelles."""
    t = t.replace("≤", "<=")
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


labels_fr = {"Creation SARL": "Création de la SARL", "Depot de marque OMPIC (3 classes)": "Dépôt de marque OMPIC (3 classes)",
             "Recherche d'anteriorite et conseil PI": "Recherche d'antériorité et conseil PI", "Materiel": "Matériel",
             "Contrats, CGV, accord de sous-traitance 09-08 (avocat)": "Contrats, CGV, accord de sous-traitance 09-08 (avocat)",
             "Test d'intrusion externe": "Test d'intrusion externe",
             "Option brevet de procede (depot OMPIC et conseil)": "Option brevet de procédé (dépôt OMPIC et conseil)"}
for m, lab, amt in H["ponctuel"]:
    hy.write(r, 1, labels_fr.get(ascii_key(lab), lab), f_lab); hy.write(r, 2, amt, f_in); hy.write(r, 3, m, f_in)
    hy.write(r, 5, notes_p.get(ascii_key(lab), ""), f_txt); r += 1
wb.define_name("ponct_montant", f"='Hypothèses'!$C${p0 + 1}:$C${r}")
wb.define_name("ponct_mois", f"='Hypothèses'!$D${p0 + 1}:$D${r}")
r += 1
hy.write(r, 1, "FINANCEMENT", f_sec); r += 1
hy.write_row(r, 1, ["Source", "Montant", "Mois", "", "Commentaire"], f_headl); r += 1
f0 = r
fin_fr = {"Apport des fondateurs (capital SARL)": ("Apport des fondateurs (capital de la SARL)", "Love money : 4 × 25 000 MAD"),
          "Tech Start, Innov Invest (hypothese prudente)": ("Tech Start, Fonds Innov Invest (Tamwilcom)", "Le cours indique jusqu'à 400 000 DH ; 200 000 retenus par prudence, plafond à vérifier sur tamwilcom.ma"),
          "Seed : business angels et fonds d'amorcage": ("Seed : business angels et fonds d'amorçage", "Après preuve de traction (TRL 7) ; dilution à négocier"),
          "Innov Risk, avance remboursable (<= 50 % des apports)": ("Innov Risk, avance remboursable", "Plafond : 50 % des apports d'investisseurs, 2 MDH maximum (cours) ; remboursement après l'horizon du plan")}
for m, lab, amt in H["financement"]:
    lf, note = fin_fr[ascii_key(lab)]
    hy.write(r, 1, lf, f_lab); hy.write(r, 2, amt, f_in); hy.write(r, 3, m, f_in); hy.write(r, 5, note, f_txt); r += 1
wb.define_name("fin_montant", f"='Hypothèses'!$C${f0 + 1}:$C${r}")
wb.define_name("fin_mois", f"='Hypothèses'!$D${f0 + 1}:$D${r}")
hy.write(r + 1, 1, "Impôt sur les sociétés non calculé : résultat cumulé négatif sur l'horizon (report déficitaire) ; cotisation minimale à valider avec l'expert-comptable.", f_cap)

# ---------------------------------------------------------------- Mensuel
ms = wb.add_worksheet("Mensuel")
ms.hide_gridlines(2)
ms.freeze_panes(5, 2)
ms.set_column("A:A", 44)
ms.set_column("B:B", 10)
ms.set_column(2, 1 + MONTHS, 10.5)
ms.write("A1", "DARQA · calcul mensuel 2027-2029", f_title)
ms.write("A2", "TOUTES LES CELLULES SONT DES FORMULES · MAD HT", f_cap)
C0 = 2  # colonne du mois 1
R = {}  # ligne Excel (0-index) par cle


def col(i):
    return xl_col_to_name(C0 + i)


ms.write(3, 0, "Mois n°", f_headl); ms.write(3, 1, "", f_headl)
ms.write(4, 0, "Mois", f_headl); ms.write(4, 1, "Unité", f_headl)
for i in range(MONTHS):
    ms.write_number(3, C0 + i, i + 1, f_head)
    ms.write(4, C0 + i, f"{MOIS[i % 12]} {START_YEAR + i // 12}", f_head)
R["mois"] = 3
row = 5


def line(key, label, unit, fn, fmt=f_num, lab=f_lab):
    """fn(i, c) -> formule Excel pour la colonne du mois i (c = lettre de colonne)."""
    global row
    R[key] = row
    ms.write(row, 0, label, lab)
    ms.write(row, 1, unit, f_cap)
    for i in range(MONTHS):
        ms.write_formula(row, C0 + i, fn(i, col(i)), fmt)
    row += 1


def ref(key, c):
    return f"{c}{R[key] + 1}"


def prev(key, i):
    return f"{col(i - 1)}{R[key] + 1}" if i > 0 else "0"


line("annee", "Année du plan", "1-3", lambda i, c: f"=INT(({c}4-1)/12)+1")
line("actif", "Ventes ouvertes", "0/1", lambda i, c: f"=IF({c}4>=debut_ventes,1,0)")
row += 1; ms.write(row - 1, 0, "CLIENTS", f_sec)
line("new_E", "Nouveaux clients Essentiel", "clients", lambda i, c: f"={ref('actif', c)}*INDEX(new_E,1,{ref('annee', c)})")
line("new_P", "Nouveaux clients PME", "clients", lambda i, c: f"={ref('actif', c)}*INDEX(new_P,1,{ref('annee', c)})")
line("new_Pro", "Nouveaux clients Pro", "clients", lambda i, c: f"={ref('actif', c)}*INDEX(new_Pro,1,{ref('annee', c)})")
line("cli_E", "Clients actifs Essentiel", "clients", lambda i, c: f"={prev('cli_E', i)}*(1-churn_E)+{ref('new_E', c)}", f_num1)
line("cli_P", "Clients actifs PME", "clients", lambda i, c: f"={prev('cli_P', i)}*(1-churn_P)+{ref('new_P', c)}", f_num1)
line("cli_Pro", "Clients actifs Pro", "clients", lambda i, c: f"={prev('cli_Pro', i)}*(1-churn_Pro)+{ref('new_Pro', c)}", f_num1)
line("postes", "Postes protégés", "postes", lambda i, c: f"={ref('cli_E', c)}*postes_E+{ref('cli_P', c)}*postes_P+{ref('cli_Pro', c)}*postes_Pro")
row += 1; ms.write(row - 1, 0, "CHIFFRE D'AFFAIRES", f_sec)
line("ca_E", "Abonnements Essentiel", "MAD", lambda i, c: f"={ref('cli_E', c)}*prix_E")
line("ca_P", "Abonnements PME", "MAD", lambda i, c: f"={ref('cli_P', c)}*postes_P*prix_P")
line("ca_Pro", "Abonnements Pro", "MAD", lambda i, c: f"={ref('cli_Pro', c)}*postes_Pro*prix_Pro")
line("ca_mes", "Mises en service Pro", "MAD", lambda i, c: f"={ref('new_Pro', c)}*mes_Pro")
line("ca", "Chiffre d'affaires", "MAD", lambda i, c: f"=SUM({c}{R['ca_E'] + 1}:{c}{R['ca_mes'] + 1})", f_num_b, f_lab_b)
row += 1; ms.write(row - 1, 0, "CHARGES", f_sec)
line("commissions", "Commissions des fiduciaires", "MAD", lambda i, c: f"=({ref('ca', c)}-{ref('ca_mes', c)})*part_canal*commission")
line("cout_var", "Coût variable (IA, messagerie, stockage)", "MAD", lambda i, c: f"={ref('postes', c)}*cout_poste")
line("sal_fond", "Salaires des fondateurs", "MAD", lambda i, c: f"={ref('actif', c)}*nb_fondateurs*INDEX(sal_fondateur,1,{ref('annee', c)})")
line("sal_recrues", "Salaires des recrues", "MAD", lambda i, c: f"=SUMPRODUCT((rec_mois<={c}4)*rec_brut)")
line("charges_soc", "Charges patronales", "MAD", lambda i, c: f"=({ref('sal_fond', c)}+{ref('sal_recrues', c)})*charges")
line("hebergement", "Hébergement et outils", "MAD", lambda i, c: f"=INDEX(hebergement,1,{ref('annee', c)})")
line("marketing", "Marketing", "MAD", lambda i, c: f"={ref('actif', c)}*INDEX(marketing,1,{ref('annee', c)})")
line("bureau", "Bureau", "MAD", lambda i, c: f"=INDEX(bureau,1,{ref('annee', c)})")
line("comptable", "Expert-comptable", "MAD", lambda i, c: "=comptable")
line("assurance", "Assurance RC professionnelle", "MAD", lambda i, c: "=assurance")
line("ponctuel", "Charges ponctuelles", "MAD", lambda i, c: f"=SUMIF(ponct_mois,{c}4,ponct_montant)")
line("charges", "Total des charges", "MAD", lambda i, c: f"=SUM({c}{R['commissions'] + 1}:{c}{R['ponctuel'] + 1})", f_num_b, f_lab_b)
row += 1
line("resultat", "Résultat d'exploitation", "MAD", lambda i, c: f"={ref('ca', c)}-{ref('charges', c)}", f_num_b, f_lab_b)
line("financement", "Financement reçu", "MAD", lambda i, c: f"=SUMIF(fin_mois,{c}4,fin_montant)")
line("tresorerie", "Trésorerie de fin de mois", "MAD", lambda i, c: f"={prev('tresorerie', i)}+{ref('resultat', c)}+{ref('financement', c)}", f_cash, f_lab_b)

# ---------------------------------------------------------------- Annuel
an = wb.add_worksheet("Synthèse")
an.hide_gridlines(2)
an.set_column("A:A", 2)
an.set_column("B:B", 44)
an.set_column("C:E", 16)
an.write("B2", "DARQA · synthèse annuelle", f_title)
an.write("B3", "MAD HT · FORMULES LIÉES À L'ONGLET MENSUEL", f_cap)
an.write_row(4, 1, ["Indicateur", "2027", "2028", "2029"], f_headl)
spans = [(0, 11), (12, 23), (24, 35)]
ar = 5
SUMMARY = [("cli_E", "Clients Essentiel (fin d'année)", "end"), ("cli_P", "Clients PME (fin d'année)", "end"),
           ("cli_Pro", "Clients Pro (fin d'année)", "end"), ("postes", "Postes protégés (fin d'année)", "end"),
           ("ca", "Chiffre d'affaires", "sum"), ("commissions", "Commissions des fiduciaires", "sum"),
           ("cout_var", "Coût variable", "sum"), ("sal_fond", "Salaires des fondateurs", "sum"),
           ("sal_recrues", "Salaires des recrues", "sum"), ("charges_soc", "Charges patronales", "sum"),
           ("marketing", "Marketing", "sum"), ("ponctuel", "Charges ponctuelles", "sum"),
           ("charges", "Total des charges", "sum"), ("resultat", "Résultat d'exploitation", "sum"),
           ("financement", "Financement reçu", "sum"), ("tresorerie", "Trésorerie de fin d'année", "end")]
AROW = {}
for key, label, kind in SUMMARY:
    bold = key in ("ca", "charges", "resultat", "tresorerie")
    an.write(ar, 1, label, f_lab_b if bold else f_lab)
    for j, (a, b) in enumerate(spans):
        rr = R[key] + 1
        if kind == "sum":
            fml = f"=SUM(Mensuel!{col(a)}{rr}:{col(b)}{rr})"
        else:
            fml = f"=Mensuel!{col(b)}{rr}"
        an.write_formula(ar, 2 + j, fml, f_cash if key == "tresorerie" else (f_num_b if bold else f_num))
    AROW[key] = ar
    ar += 1
ar += 1
an.write(ar, 1, "INDICATEURS", f_sec); ar += 1
mrr = lambda b: f"Mensuel!{col(b)}{R['ca_E'] + 1}+Mensuel!{col(b)}{R['ca_P'] + 1}+Mensuel!{col(b)}{R['ca_Pro'] + 1}"  # noqa: E731
an.write(ar, 1, "Revenu récurrent mensuel (MRR, décembre)", f_lab)
for j, (a, b) in enumerate(spans):
    an.write_formula(ar, 2 + j, f"={mrr(b)}", f_num)
AROW["mrr"] = ar; ar += 1
an.write(ar, 1, "Revenu récurrent annualisé (ARR = MRR × 12)", f_lab)
for j, (a, b) in enumerate(spans):
    an.write_formula(ar, 2 + j, f"=12*({mrr(b)})", f_num)
AROW["arr"] = ar; ar += 1
first, last = col(0), col(MONTHS - 1)
an.write(ar, 1, "Trésorerie minimale sur 36 mois", f_lab)
an.write_formula(ar, 2, f"=MIN(Mensuel!{first}{R['tresorerie'] + 1}:{last}{R['tresorerie'] + 1})", f_num)
AROW["cash_min"] = ar; ar += 1
an.write(ar, 1, "Premier mois de résultat positif (n°)", f_lab)
an.write_formula(ar, 2, f"=IFERROR(MATCH(TRUE,INDEX(Mensuel!{first}{R['resultat'] + 1}:{last}{R['resultat'] + 1}>0,0),0),\"au-delà\")", f_num)
AROW["breakeven"] = ar; ar += 1
an.write(ar, 1, "Financement total levé", f_lab)
an.write_formula(ar, 2, "=SUM(fin_montant)", f_num)
AROW["fin_total"] = ar; ar += 1

chart = wb.add_chart({"type": "line"})
chart.add_series({"name": "Trésorerie", "categories": ["Mensuel", 4, C0, 4, C0 + MONTHS - 1],
                  "values": ["Mensuel", R["tresorerie"], C0, R["tresorerie"], C0 + MONTHS - 1],
                  "line": {"color": ACCENT, "width": 2}})
chart.add_series({"name": "Chiffre d'affaires mensuel", "categories": ["Mensuel", 4, C0, 4, C0 + MONTHS - 1],
                  "values": ["Mensuel", R["ca"], C0, R["ca"], C0 + MONTHS - 1],
                  "line": {"color": LIGHT["fg"], "width": 1.25}})
chart.set_title({"name": "Trésorerie et chiffre d'affaires mensuels (MAD)", "name_font": {"name": SERIF, "size": 12, "bold": False}})
chart.set_legend({"position": "bottom", "font": {"name": SANS, "size": 9}})
chart.set_x_axis({"num_font": {"name": MONO, "size": 7}, "line": {"color": LIGHT["line"]}})
chart.set_y_axis({"num_font": {"name": MONO, "size": 8}, "major_gridlines": {"visible": True, "line": {"color": LIGHT["line"]}}, "line": {"none": True}})
chart.set_chartarea({"border": {"none": True}})
chart.set_size({"width": 760, "height": 340})
an.insert_chart(ar + 1, 1, chart)

# ---------------------------------------------------------------- Sources
so = wb.add_worksheet("Sources")
so.hide_gridlines(2)
so.set_column("A:A", 2); so.set_column("B:B", 46); so.set_column("C:C", 70); so.set_column("D:D", 14)
so.write("B2", "Sources des repères chiffrés", f_title)
so.write("B3", "TOUT LE RESTE EST UNE HYPOTHÈSE DE L'ÉQUIPE, À VALIDER PAR LES INTERVIEWS ET LE PILOTE", f_cap)
so.write_row(4, 1, ["Repère", "Source", "Confiance"], f_headl)
SRC = [
    ("KnowBe4 SAT Foundation 2,40 $, Advanced 3,75 $ par poste et par mois (25-50 postes)", "https://knowbe4.com/pricing-security-awareness-training (tarifs de mai 2026)", "élevée"),
    ("Cours de référence 1 $ = 10,1520 MAD ; 1 € = 11,0232 MAD", "https://www.bkam.ma (cours de référence, 07/12/2026)", "élevée"),
    ("Modèle de langage léger : 0,10 $ entrée, 0,50 $ sortie par million de jetons", "Page tarifaire publique du fournisseur d'API d'IA (07/12/2026)", "élevée"),
    ("SMIG 17,92 MAD/h au 1er janvier 2026 (décret 2.25.983)", "https://www.dreamjob.ma/droit-du-travail/smig-maroc/ (source secondaire)", "moyenne"),
    ("Charges patronales ≈ 21,09 %", "https://upsilon-consulting.com/cotisations-cnss-maroc-2026/ (source secondaire)", "moyenne à faible"),
    ("Marque OMPIC : 1 800 MAD par classe (société)", "https://www.lesmre.com/fr/guides/marque-brevet-ompic-maroc (source tierce)", "faible : à confirmer"),
    ("Tech Start jusqu'à 400 000 DH ; Innov Risk ≤ 50 % des apports, 2 MDH maximum", "Cours Recherche et Innovation, partie 2 (chap. 4) ; https://tamwilcom.ma/nos-solutions/fonds-innov-invest", "élevée (cours)"),
    ("Salaire d'un ingénieur cybersécurité junior : 9 000 à 16 000 MAD brut", "https://www.jobsquare.ma/blog/ingenieur-cybersecurite-maroc-salaire/ (blog)", "faible"),
    ("Taux de conversion freemium : 3 à 5 % bon, 6 à 8 % très bon", "https://www.lennysnewsletter.com/p/what-is-a-good-free-to-paid-conversion (2023)", "élevée"),
]
for k, (a, b, c) in enumerate(SRC):
    so.write(5 + k, 1, a, f_txt); so.write(5 + k, 2, b, f_txt); so.write(5 + k, 3, c, f_txt)

wb.close()
# Ecrit les adresses des lignes cles pour la verification par Excel.
print({"mensuel_rows": R, "synthese_rows": AROW, "out": str(OUT)})
