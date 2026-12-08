"""Dossier unique DARQA (six livrables de l'atelier) : 01_Dossier_DARQA.pdf.

Les chiffres financiers viennent de modele.compute() ; les chiffres de marche viennent des
sources listees en annexe D (niveau de confiance indique quand il n'est pas eleve).
"""
from __future__ import annotations

from pathlib import Path

from common import fr_num
from docs import ROOT, Doc, esc, img, svg_inline, table
from modele import H, compute

OUT = ROOT / "01_Dossier_DARQA.pdf"
R = compute()
Y = R["years"]
ROWS = R["rows"]


def n(x, d=0):
    return fr_num(x, d)


def k(x):
    """Milliers de MAD, arrondis."""
    return fr_num(x / 1000, 0)


def clients(m):
    i = m - 1
    return ROWS["cli_E"][i] + ROWS["cli_P"][i] + ROWS["cli_Pro"][i]


# ---------------------------------------------------------------- calculs derives (economie unitaire)
def contribution(prix_mensuel, postes):
    com = prix_mensuel * H["part_canal"] * H["commission"]
    return prix_mensuel - com - postes * H["cout_poste"]


def ltv36(contrib, churn):
    return contrib * (1 - (1 - churn) ** 36) / churn


UE = {
    "E": dict(nom="Essentiel", prix=H["prix_E"], postes=H["postes_E"], churn=H["churn_E"]),
    "P": dict(nom="PME", prix=H["postes_P"] * H["prix_P"], postes=H["postes_P"], churn=H["churn_P"]),
    "Pro": dict(nom="Pro", prix=H["postes_Pro"] * H["prix_Pro"], postes=H["postes_Pro"], churn=H["churn_Pro"]),
}
for u in UE.values():
    u["contrib"] = contribution(u["prix"], u["postes"])
    u["ltv"] = ltv36(u["contrib"], u["churn"])
NEW_Y2 = 12 * (H["new_E"][1] + H["new_P"][1] + H["new_Pro"][1])
CAC_Y2 = H["marketing"][1] * 12 / NEW_Y2
MARGE = [(Y["ca"][j] - Y["cout_var"][j] - Y["commissions"][j]) / Y["ca"][j] for j in range(3)]
N_PM = 380230
TAM = N_PM * H["prix_E"] * 12
CLI_END = clients(36)
USD = 10.1520  # Bank Al-Maghrib, cours de reference du 07/12/2026

EXTRA_CSS = """
.bmc { display: grid; grid-template-columns: repeat(10, 1fr); grid-auto-rows: minmax(26mm, auto);
  border-top: 1px solid var(--fg); border-left: 1px solid var(--line); font-size: 7.8pt; line-height: 1.38; }
.bmc > div { border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 2.2mm 2.4mm; }
.bmc h5 { font: 500 6.6pt var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--fg-muted); margin: 0 0 1.5mm; }
.bmc ul { padding-left: 3.4mm; margin: 0; } .bmc li { margin-bottom: .6mm; }
.bmc .kp { grid-column: 1 / 3; grid-row: 1 / 3; } .bmc .ka { grid-column: 3 / 5; } .bmc .kr { grid-column: 3 / 5; }
.bmc .vp { grid-column: 5 / 7; grid-row: 1 / 3; background: var(--bg-2); } .bmc .vp h5 { color: var(--accent-ink); }
.bmc .cr { grid-column: 7 / 9; } .bmc .ch { grid-column: 7 / 9; } .bmc .cs { grid-column: 9 / 11; grid-row: 1 / 3; }
.bmc .co { grid-column: 1 / 6; } .bmc .rs { grid-column: 6 / 11; }
.flow { display: grid; grid-template-columns: repeat(5, 1fr); gap: 0; border-top: 1px solid var(--fg); }
.flow > div { padding: 3mm 3mm 3mm 0; border-bottom: 1px solid var(--line); position: relative; font-size: 8.2pt; line-height: 1.4; }
.flow > div + div { padding-left: 4mm; border-left: 1px solid var(--line); }
.flow .st { font: 500 6.8pt var(--font-mono); letter-spacing: .1em; text-transform: uppercase; color: var(--accent-ink); display: block; margin-bottom: 1mm; }
.flow b { font: 400 11pt/1.2 var(--font-display); display: block; margin-bottom: 1.5mm; }
.persona { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0 6mm; }
table.tight td, table.tight th { padding-top: 1.2mm; padding-bottom: 1.2mm; }
table.small { font-size: 7.9pt; }
.src { font: 400 7.3pt/1.45 var(--font-mono); color: var(--fg-muted); word-break: break-all; }
ol.refs { padding-left: 6mm; font-size: 8.4pt; } ol.refs li { margin-bottom: 1.6mm; }
"""


def build() -> Doc:
    d = Doc("DARQA · Dossier de l'atelier « Imaginez votre startup »", "DARQA · Dossier unique",
            "Six livrables · v1.0 · 07/12/2026")
    d.add(f"<style>{EXTRA_CSS}</style>")

    # ============================================================ COUVERTURE
    d.add("""
<section class="cover">
  <div class="top"><span class="brand">DARQA<span>.</span></span><span>Atelier « Imaginez votre startup » · Dossier unique</span></div>
  <div>
    <p class="cap" style="margin-bottom:6mm">Piste PME · IA et cybersécurité · Maroc</p>
    <h1>Le bouclier anti-arnaque des TPE et PME marocaines, en darija.</h1>
    <div class="rule"></div>
    <p class="sub">DARQA (درقة, « bouclier ») réduit le risque humain : un audit gratuit du domaine, un coach qui analyse les messages suspects, des micro-formations sur WhatsApp et un kit de conformité à la loi 09-08.</p>
  </div>
  <dl>
    <dt>Livrables</dt><dd>1 Problème · 2 Évaluation · 3 MVP · 4 Modèle · 5 Protection · 6 Présentation</dd>
    <dt>Équipe</dt><dd>Membre A, CEO et CFO · Membre B, CTO · Membre C, RSSI et PI · Membre D, CMO</dd>
    <dt>Formation</dt><dd>Ingénierie IA et cybersécurité, 5e année · Recherche et innovation</dd>
    <dt>Encadrement</dt><dd>Pr. A. ABOUHILAL · année 2026-2027</dd>
    <dt>Version</dt><dd>1.0 du 7 décembre 2026 · remise le 13 décembre 2026 · soutenance le 14 décembre 2026</dd>
  </dl>
</section>""")

    # ============================================================ SOMMAIRE / FIGURES
    d.add('<div class="section"></div><h2><span class="num">Sommaire</span>Sommaire</h2>{{TOC}}')
    d.add('<div class="section"></div><h2><span class="num">Figures</span>Table des figures</h2>{{TOF}}'
          '<p class="small muted">Les tableaux de données sont numérotés dans le texte ; les figures portent un numéro FIG. nn repris en légende.</p>')

    # ============================================================ 00 SYNTHESE
    d.add(d.h2("00", "Synthèse", kicker="00 · Synthèse"))
    d.add(f"""
<p class="lead">Les TPE et PME marocaines n'ont ni RSSI ni budget de sécurité, mais leurs salariés reçoivent chaque jour des SMS, des messages WhatsApp et des e-mails frauduleux. DARQA leur apporte, en darija et en français, une défense centrée sur le facteur humain, vendue par abonnement et distribuée par les fiduciaires qui tiennent déjà leur comptabilité.</p>
<div class="kpis k4">
  <div class="kpi"><div class="v acc">56,1 %</div><div class="l">des 57 grandes organisations marocaines mesurées n'empêchent pas l'usurpation de leur domaine (DMARC absent ou en observation), mesure de l'équipe du 07/12/2026.</div></div>
  <div class="kpi"><div class="v">6,4 M</div><div class="l">tentatives de phishing bloquées au Maroc en 2024 par un seul éditeur (Kaspersky).</div></div>
  <div class="kpi"><div class="v">88 %</div><div class="l">des violations de données subies par les PME impliquent un rançongiciel, contre 39 % pour les grandes organisations (Verizon DBIR 2025).</div></div>
  <div class="kpi"><div class="v">380 230</div><div class="l">entreprises personnes morales au Maroc en 2024, dont 86,1 % des déclarantes ont moins de 10 salariés (OMTPME).</div></div>
</div>
<div class="grid2">
<div>
<h4>Ce que nous construisons</h4>
<ul>
<li><b>Darqa Scan</b>, gratuit : audit passif d'un domaine (SPF, DMARC, DNSSEC, HTTPS, en-têtes) noté sur 100 avec correctifs en français et en darija.</li>
<li><b>Darqa Coach</b> : analyse d'un message suspect en français, darija ou arabe, réponse explicable en quelques secondes ; micro-formations et simulations consenties par WhatsApp.</li>
<li><b>Darqa Conformité</b> : kit loi 09-08 (registre, mentions, contrat de sous-traitance, procédure d'incident).</li>
</ul>
<p>Le MVP (Scan, Coach, micro-formation) fonctionne aujourd'hui : TRL 4. Le pilote gratuit avec 5 PME vise le TRL 6 au mois 3, les premiers clients payants le TRL 7.</p>
</div>
<div>
<h4>Ce que nous demandons</h4>
<table class="tight">
<tr><td>Apport des fondateurs</td><td class="n">100 000 MAD</td></tr>
<tr><td>Tech Start, Innov Invest (hypothèse prudente)</td><td class="n">200 000 MAD</td></tr>
<tr><td>Seed : business angels, fonds d'amorçage</td><td class="n">1 200 000 MAD</td></tr>
<tr><td>Innov Risk, avance remboursable</td><td class="n">600 000 MAD</td></tr>
<tr class="total"><td>Total sur 36 mois</td><td class="n">{n(R['financement_total'])} MAD</td></tr>
</table>
<p class="small">Fin 2029 : {n(CLI_END)} clients, ARR de {n(R['arr_end'][2])} MAD, premier mois bénéficiaire en octobre 2029 (mois {R['breakeven_month']}), trésorerie de {n(Y['tresorerie'][2])} MAD. Hypothèses détaillées en L4 et dans le classeur 05_Plan_financier_DARQA.xlsx.</p>
</div>
</div>
<div class="note"><span class="cap">Règle de preuve</span>Aucun chiffre n'est inventé. Chaque donnée de marché renvoie à une source (annexe D) ; les hypothèses de l'équipe sont signalées comme telles ; les entretiens clients restent à mener (protocole en annexe A) et aucun résultat d'entretien n'est présenté.</div>
""")

    # ============================================================ PARTIE I
    d.add(d.h2("01", "Méthode, sources et règles de preuve", kicker="Partie I · Analyse · 01"))
    d.add("""
<p class="lead">L'analyse suit le cours : partir du besoin (market pull), évaluer l'idée par quatre questions, tester par un MVP, puis protéger. La collecte a cherché des faits datés et sourcés, pas des opinions.</p>
<div class="cols">
<h3>Collecte</h3>
<p>Cinq bases de faits ont été constituées le 7 décembre 2026 : écosystème startup marocain 2021-2026, stratégies et financements internationaux, cybersécurité des PME au Maroc, cinq secteurs candidats, coûts et prix. Les recherches ont combiné plusieurs moteurs de recherche web et la lecture directe des pages et rapports (Crunchbase News, Partech, Verizon, IBM, Gartner, Banque mondiale, Bank Al-Maghrib, OMTPME, DGSSI via la presse, CNDP pour le texte de la loi 09-08).</p>
<p>Une mesure originale complète ces sources : l'équipe a interrogé le DNS public de 57 grandes organisations marocaines (méthode en annexe C) pour mesurer leur protection contre l'usurpation d'e-mail.</p>
<h3>Filtrage</h3>
<p>Chaque affirmation porte un niveau de confiance : <b>élevé</b> quand la page ou le rapport primaire a été lu, <b>moyen</b> quand le chiffre vient d'un relais sérieux de la source primaire, <b>faible</b> pour une source unique secondaire. Seuls les niveaux élevé et moyen sont utilisés ; le niveau moyen est signalé. Les chiffres contradictoires sont présentés avec leur source, pas moyennés.</p>
<h3>Exclusions explicites</h3>
<p>Ont été écartés faute de source vérifiable : un « +180 % d'attaques contre les PME » attribué à la DGSSI par un comparateur commercial ; un classement Mastercard 2025 dont la page source est introuvable ; le montant des levées marocaines de 2022 (quatre chiffres incompatibles selon les trackers) ; la moyenne africaine de Check Point (3 153 attaques par semaine), souvent présentée à tort comme un chiffre marocain.</p>
<h3>Outils</h3>
<p>Chaque chiffre a été vérifié contre sa source. Le modèle financier est un script Python unique dont les résultats sont recalculés à l'identique par le classeur Excel (écart nul vérifié). Le MVP est testé (10 tests automatisés).</p>
</div>
<div class="box"><h4 style="margin-top:0">Ce dossier distingue trois natures d'information</h4>
<table class="tight"><thead><tr><th>Nature</th><th>Exemple</th><th>Signalement</th></tr></thead><tbody>
<tr><td>Fait sourcé</td><td>380 230 personnes morales en 2024 (OMTPME)</td><td>Source citée, annexe D</td></tr>
<tr><td>Mesure de l'équipe</td><td>56,1 % des domaines mesurés usurpables</td><td>Méthode publiée, données agrégées jointes</td></tr>
<tr><td>Hypothèse de l'équipe</td><td>4 nouveaux clients Essentiel par mois en 2027</td><td>« Hypothèse », à valider par le MVP</td></tr>
</tbody></table></div>
""")

    # ------------------------------------------------------------ 02 strategies
    d.add(d.h2("02", "Cinq ans de stratégies de startups, 2021-2026", kicker="Partie I · Analyse · 02"))
    d.add(f"""
<p class="lead">De 2021 à 2026, le capital-risque a connu un cycle complet : euphorie, correction, puis reprise concentrée sur l'IA. Les stratégies gagnantes ont changé avec lui : efficacité du capital, distribution par partenaires, IA verticale et tarification à l'usage.</p>
{d.figure("vcm", "Capital-risque mondial levé par année et part des startups d'IA, en milliards de dollars (dernières révisions publiées)", svg_inline("fig_vc_mondial.svg"), "Crunchbase News, bilans annuels janv. 2023 à janv. 2026. Les années antérieures sont révisées à la hausse ; la série utilise la dernière révision")}
<div class="cols">
<p>Selon Crunchbase, le financement mondial est passé de 681 Md$ en 2021 à 304 Md$ en 2023, puis remonté à 425 Md$ en 2025. La reprise est portée par l'IA : 211 Md$ en 2025, environ la moitié du total, contre 55,6 Md$ en 2023 ({d.ref("vcm")}). La cybersécurité suit le même cycle, avec un creux à 8,1 Md$ en 2023 et 18 Md$ en 2025, mais avec le plus faible nombre d'opérations depuis dix ans : l'argent se concentre ({d.ref("vcc")}).</p>
<p>Pour une jeune startup, ce contexte a deux conséquences. D'abord, l'IA attire les fonds mais aussi la concurrence : la différenciation doit venir d'un marché mal servi, pas de la technologie seule. Ensuite, les investisseurs exigent une efficacité du capital démontrée : CB Insights relève, dans sa dernière analyse de 431 startups fermées depuis 2023, que 70 % ont manqué de trésorerie et 43 % n'avaient pas trouvé leur marché (édition 2026, citée par Crowdfund Insider ; l'édition 2021 donnait 38 % et 35 %).</p>
</div>
{d.figure("vcc", "Capital-risque investi dans les startups de cybersécurité, monde, en milliards de dollars", svg_inline("fig_vc_cyber.svg"), "Crunchbase News (janv. 2022, janv. 2025, janv. 2026). Les autres trackers (Pinpoint, PitchBook, Momentum Cyber) donnent d'autres niveaux mais le même profil : pic en 2021, creux en 2023")}
""")
    d.add(d.h3("Les stratégies qui ont marché, preuves à l'appui", toc=True))
    d.add(table(["Stratégie", "Preuve internationale", "Application à DARQA"], [
        ["Croissance par le produit (PLG) et freemium", "PLG : 27 % des dépenses d'IA des entreprises (Menlo Ventures, 2025). Conversion freemium libre-service : 3 à 5 % « bon », 6 à 8 % « excellent » (Lenny's Newsletter, 2023, plus de 1 000 produits)", "Darqa Scan gratuit comme porte d'entrée ; objectif de conversion prudent fixé à 3 %"],
        ["Distribution par partenaires", "91,7 % du revenu cyber passe par ou avec des partenaires (Canalys, 2026) ; 90 % des MSP prévoyaient une hausse de leurs ventes cyber en 2025 (N-able et Canalys)", "Fiduciaires et assureurs comme prescripteurs, commission récurrente de 20 %"],
        ["IA verticale", "Les applications verticales sont le premier terrain des éditeurs d'IA (43 % des répondants, ICONIQ 2026) ; Bessemer prévoit une capitalisation de l'IA verticale au moins 10 fois celle du SaaS vertical (2024)", "Un seul métier : le risque humain des PME marocaines, en darija"],
        ["Tarification à l'usage ou au résultat", "Tarification à la consommation de 35 à 42 % des entreprises, au résultat de 18 à 23 % en six mois (ICONIQ 2026) ; 61 % des SaaS utilisaient l'usage en 2022 (OpenView)", "Prix par utilisateur actif ; offre forfaitaire pour les TPE"],
        ["Simulation de deepfakes et de vishing", "Adaptive Security : 43 M$ en série A (2025, premier investissement cyber du fonds d'OpenAI) puis 81 M$ en série B ; Arsen lance la simulation vocale par IA (2025)", "Simulations consenties par WhatsApp et message vocal, au mois 18 de la feuille de route"],
        ["Prudence sur les agents IA", "Gartner prévoit l'annulation de plus de 40 % des projets d'IA agentique d'ici fin 2027 (juin 2025)", "IA en assistance, explicable, avec moteur de règles de secours"],
        ["Efficacité du capital", "70 % des fermetures par manque de trésorerie (CB Insights, 2026)", "Coûts fixes bas, salaires différés des fondateurs en cas de retard de financement"],
    ], cls="small", widths=["24%", "44%", "32%"]))
    d.add(f"""
<div class="pull"><div class="big"><em>4,99</em> M$</div><p>Coût moyen mondial d'une violation de données en 2026 ; une violation malveillante sur quatre est désormais facilitée par l'IA, pour un coût moyen de 6 M$ (IBM, Cost of a Data Breach 2026, 602 organisations).</p></div>
""")
    d.add(d.h3("Les startups de la sensibilisation et de la sécurité des PME", toc=True))
    d.add(table(["Entreprise", "Positionnement", "Fait financier", "Date"], [
        ["KnowBe4 (États-Unis)", "Formation et simulation d'hameçonnage, plus de 70 000 organisations", "Rachat par Vista Equity Partners, 24,90 $ par action (environ 4,6 Md$)", "Févr. 2023"],
        ["Adaptive Security (États-Unis)", "Simulations de deepfakes et de clonage de voix", "Série A 43 M$ (fonds d'OpenAI, a16z), série B 81 M$", "2025"],
        ["Riot (France)", "Sensibilisation des salariés, 1 500 entreprises", "Série B 30 M$ ; 10 M$ de revenus en 2024", "Févr. 2025"],
        ["Cyber Guru (Italie)", "Formation, plus de 700 clients ; implanté à Casablanca", "Série B 25 M$", "Oct. 2024"],
        ["Hoxhunt (Finlande)", "Entraînement comportemental à l'hameçonnage", "Série B 40 M$", "Mai 2022"],
        ["Guardz (Israël)", "Plateforme de sécurité des PME vendue par les MSP", "Série B 56 M$", "Juin 2025"],
        ["Huntress (États-Unis)", "Détection et réponse managée pour PME via MSP", "Série D 150 M$, valorisation supérieure à 1,5 Md$", "Juin 2024"],
        ["Cowbell (États-Unis)", "Cyberassurance des PME", "Série C 60 M$ (Zurich)", "Juil. 2024"],
    ], cls="small tight", widths=["20%", "38%", "30%", "12%"]))
    d.add('<p class="small muted">Sources : communiqués et articles listés en annexe D (KnowBe4, TechCrunch, SecurityWeek, Huntress). Hoxhunt : niveau de confiance moyen.</p>')

    d.add(d.h3("Le Maroc : un écosystème qui se structure", toc=True))
    d.add(f"""
{d.figure("vcma", "Montants levés par les startups marocaines, en millions de dollars", svg_inline("fig_vc_maroc.svg"), "Partech Africa Tech VC reports (equity et dette), relayés par Le Matin et Hespress ; rapport 2025 lu en source primaire. 2022 non vérifié")}
<div class="cols">
<p>Les startups marocaines ont levé 80 M$ en 2025 selon Partech (29 opérations, 7e rang africain), après 82 M$ en 2024 et 93 M$ en 2023, année gonflée par les 62 M$ de CashPlus ({d.ref("vcma")}). Les trackers divergent : Africa: The Big Deal compte 70 M$ en 2024, UM6P Ventures 94,96 M$. Une constante : la concentration, trois startups captant près de 65 % des fonds en 2024 (UM6P Ventures, relayé par Le Matin).</p>
<p>L'État structure l'offre. La stratégie Digital Morocco 2030, lancée le 25 septembre 2024, vise 3 000 startups, 240 000 emplois directs et 100 Md DH de contribution au PIB en 2030. Une enveloppe de 1,3 Md DH pour l'écosystème startup a été annoncée en décembre 2025, et un dispositif de soutien aux fonds startups a été signé le 21 novembre 2025 (400 M DH engagés par le ministère). Le fonds Innov Invest, lancé en 2016 avec 50 M$ de la Banque mondiale, a financé plus de 500 startups pour plus de 590 M DH (bilan de septembre 2026).</p>
<p>Le Nouveau Modèle de Développement fixe pour 2035 le passage de 1 000 à 3 000 jeunes entreprises à forte croissance et de moins de 300 à 1 000 brevets déposés par an. En cybersécurité, quelques startups marocaines existent : Nucleon Security (Zero Trust et IA agentique, seed de 3,5 M$ en 2025), Cypherleak (surveillance des fuites pour PME, 8 M DH), Defendis (renseignement sur les menaces). Aucune ne propose, dans nos sources, de sensibilisation des salariés en darija.</p>
</div>
""")
    d.add(table(["Startup marocaine", "Activité", "Financement vérifié", "Leçon de stratégie"], [
        ["Chari", "Fintech et e-commerce B2B pour épiciers", "Série A 12 M$ (oct. 2025)", "Licence d'établissement de paiement : la réglementation devient un avantage"],
        ["YoLa Fresh", "Distribution de fruits et légumes", "7 M$ pre-série A (mai 2024)", "Logistique et données sur un marché fragmenté"],
        ["Nuitée", "API de distribution hôtelière", "Série A 48 M$ (déc. 2024)", "Équipe technique au Maroc, marché mondial"],
        ["ORA Technologies", "Livraison et portefeuille mobile", "Série A 7,5 M$ (juil. 2025), investisseurs locaux", "Capital local possible pour un produit grand public"],
        ["Nucleon Security", "Cybersécurité Zero Trust, IA agentique", "Seed 3,5 M$ (sept. 2025)", "La cybersécurité marocaine peut lever et viser l'Afrique"],
        ["Cypherleak", "Surveillance du risque cyber des PME", "8 M DH (2023)", "Une offre PME peut partir du seul nom de domaine"],
    ], cls="small tight", widths=["17%", "28%", "24%", "31%"]))
    d.add("""
<div class="box"><h4 style="margin-top:0">Six leçons retenues pour DARQA</h4>
<ol style="margin-bottom:0">
<li>Partir d'un besoin mesurable et mal servi plutôt que d'une technologie : 35 à 43 % des échecs viennent de l'absence de marché (CB Insights).</li>
<li>Entrer par un produit gratuit utile seul (le scan), puis convertir (PLG).</li>
<li>Vendre par ceux qui ont déjà la confiance des PME : fiduciaires, assureurs, opérateurs.</li>
<li>Rester vertical : un pays, une langue, un risque.</li>
<li>Prévoir 12 à 18 mois de trésorerie et des coûts fixes bas.</li>
<li>Utiliser les financements publics non dilutifs (Innov Invest) avant d'ouvrir le capital.</li>
</ol></div>
""")

    # ------------------------------------------------------------ 03 decision
    d.add(d.h2("03", "Schéma de décision : six pistes, quatre critères", kicker="Partie I · Analyse · 03"))
    flow = """<div class="flow">
<div><span class="st">Étape 1</span><b>Données</b>5 bases de faits, 2021-2026, Maroc et monde ; une mesure DNS originale.</div>
<div><span class="st">Étape 2</span><b>Six pistes</b>Agriculture, finance, santé, PME, éducation, industrie et ville.</div>
<div><span class="st">Étape 3</span><b>Quatre questions</b>Désirable, faisable, viable, responsable : note de 1 à 5 justifiée par un indicateur.</div>
<div><span class="st">Étape 4</span><b>Idée</b>DARQA, piste PME ; déclinaisons sectorielles par vagues.</div>
<div><span class="st">Étape 5</span><b>Preuve</b>MVP, pilote 5 PME, 7 hypothèses mesurées ; pivot si les seuils ne sont pas atteints.</div>
</div>"""
    d.add(d.figure("flow", "Schéma de décision de l'équipe, des données au MVP", flow, "Équipe DARQA, d'après la démarche du cours (chap. 1 à 3)"))
    sc = [
        ("Agriculture et eau", "IA d'irrigation, alerte sécheresse", 3, 2, 2, 4,
         "87 % de l'eau consommée par l'agriculture (HCP, 2020) ; mais barrages à 65,9 % au 29/11/2026 (Hespress) : urgence moindre ; capteurs et terrain coûteux"),
        ("Finance et mobile money", "Détection de fraude M-Wallet", 4, 2, 3, 3,
         "13,8 M de comptes de paiement fin 2024 (BAM) ; accès aux données des établissements de paiement et agrément : faisabilité faible pour une équipe étudiante"),
        ("Santé rurale", "Télé-triage par IA", 5, 2, 2, 2,
         "0,69 médecin pour 10 000 ruraux (ministère, 2024) ; données de santé sensibles (art. 24, loi 09-08), télémédecine soumise à autorisation"),
        ("PME", "Risque humain et hygiène cyber", 4, 4, 4, 4,
         "6,4 M de phishing bloqués (Kaspersky, 2024) ; MVP réalisable avec données publiques ; abonnement et canal fiduciaire ; simulations consenties"),
        ("Éducation", "Tuteur IA anti-décrochage", 4, 3, 2, 3,
         "276 179 élèves ont quitté l'école en 2024-2025 (Hespress) ; payeur incertain (familles, État) ; données de mineurs"),
        ("Industrie et ville", "Sécurité OT des usines", 3, 2, 3, 4,
         "Automobile 1er exportateur (159,2 Md MAD en 2025) ; aucun incident OT marocain public trouvé ; matériel et cycles de vente longs"),
    ]
    rows = []
    for name, idea, de, fa, vi, re_, why in sc:
        tot = de + fa + vi + re_
        cells = [f"<b>{name}</b><br><span class='muted'>{idea}</span>"] + [
            f"<div class='score s{v}'>{v}</div>" for v in (de, fa, vi, re_)] + [
            f"<div class='score {'s5' if tot >= 15 else 's2'}'><b>{tot}</b></div>", why]
        rows.append(cells)
    mat = table(["Piste et idée", "Désirable", "Faisable", "Viable", "Responsable", "Total /20", "Indicateur décisif"], rows,
                cls="small", widths=["19%", "9%", "8%", "8%", "10%", "8%", "38%"])
    d.add(d.figure("score", "Grille de décision : notes de 1 (faible) à 5 (fort) par piste et par critère", mat,
                   "Notes de l'équipe ; indicateurs sourcés en annexe D"))
    d.add(f"""
<div class="cols">
<p>La piste PME est la seule à obtenir au moins 4 sur chaque critère ({d.ref("score")}). La santé rurale a le besoin le plus fort mais échoue sur la faisabilité et la responsabilité : sans médecin ni autorisation de télémédecine, l'équipe ne peut pas porter un triage clinique. La finance exige l'accès aux données des établissements de paiement. Les autres pistes deviennent des segments, car la fraude par ingénierie sociale touche aussi les cabinets médicaux, les écoles privées et les exploitations agricoles (section 04).</p>
<p>La notation est un jugement d'équipe, rendu discutable par l'indicateur affiché pour chaque note : la piste PME reste en tête tant que sa faisabilité dépasse d'au moins deux points celle des pistes santé et finance, ce que démontre le MVP.</p>
</div>""")

    # ------------------------------------------------------------ 04 secteurs
    d.add(d.h2("04", "Secteurs où la solution peut être déployée", kicker="Partie I · Analyse · 04"))
    d.add("""
<p class="lead">Le risque d'ingénierie sociale est transversal : toute structure qui paie, encaisse ou conserve des données personnelles par téléphone et messagerie est exposée. Nous avons classé les secteurs par vague de déploiement selon l'accès au client et la sensibilité des données.</p>
""")
    d.add(table(["Secteur", "Scénario de fraude typique", "Données exposées", "Accès commercial", "Vague"], [
        ["Fiduciaires et experts-comptables", "Faux ordre de virement, usurpation de la DGI ou de la CNSS", "Paie, RIB, déclarations de clients", "Direct : ce sont aussi nos prescripteurs", "1"],
        ["Commerce et e-commerce", "Faux paiement, faux livreur, lien de colis", "Données clients, comptes marchands", "Fiduciaires, places de marché", "1"],
        ["Immobilier, notaires, agences", "Changement de RIB lors d'une vente, faux acquéreur", "Pièces d'identité, fonds en transit", "Ordres professionnels, fiduciaires", "1"],
        ["Agences de voyage et hôtellerie", "Faux client, réservation frauduleuse, usurpation de plateforme", "Cartes, passeports", "Fédérations, fiduciaires", "1"],
        ["Cabinets médicaux, cliniques, laboratoires", "Usurpation de l'AMO ou d'un fournisseur, rançongiciel", "Données de santé (sensibles, art. 24)", "Assureurs, éditeurs de logiciels médicaux", "2"],
        ["Écoles et centres de formation privés", "Faux paiement de frais, usurpation de la direction", "Données de mineurs et de parents", "Associations d'écoles", "2"],
        ["Transport et logistique", "Faux transporteur, fraude au carburant, faux client", "Documents de transport, comptes", "Fédérations, opérateurs", "2"],
        ["BTP et industrie", "Fraude au président, faux fournisseur", "Paiements fournisseurs, plans", "Assureurs, CGEM régionales", "2"],
        ["Coopératives agricoles", "Fausse subvention, faux acheteur", "Comptes des adhérents", "ONG, organismes d'appui", "3"],
        ["Agents de paiement et de transfert", "Prise de contrôle du compte agent, faux client", "Fonds, identité des clients", "Établissements de paiement (marque blanche)", "3"],
        ["Associations et ONG", "Faux donateur, usurpation de bailleur", "Données de bénéficiaires", "Réseaux associatifs", "3"],
    ], cls="small", widths=["19%", "26%", "19%", "26%", "10%"]))
    d.add("""
<div class="cols">
<p><b>Vague 1</b> (mois 4 à 12) : secteurs joignables par les fiduciaires, sans données sensibles au sens de l'article 24 de la loi 09-08. <b>Vague 2</b> (mois 13 à 24) : secteurs à données sensibles ou à prescripteurs spécialisés, après le test d'intrusion externe et la mise à jour de la déclaration CNDP. <b>Vague 3</b> (mois 25 et suivants) : offres en marque blanche pour des réseaux (établissements de paiement, coopératives), qui supposent une API et des contrats de distribution.</p>
<p>Les secteurs couverts par la loi 05-20 sur la cybersécurité (administrations, infrastructures d'importance vitale, opérateurs) ne sont pas une cible : ils relèvent d'obligations et de prestataires qualifiés que DARQA ne prétend pas remplacer. Leurs sous-traitants PME, en revanche, sont des clients naturels.</p>
</div>""")

    # ============================================================ PARTIE II : L1
    d.add(d.h2("L1", "Livrable 1 · Problème", kicker="Partie II · Les six livrables · L1"))
    d.add("""
<div class="box" style="background:var(--bg)"><h4 style="margin-top:0">Énoncé du problème</h4>
<p style="font:400 13pt/1.45 var(--font-display);margin:0">Les dirigeants de TPE et PME marocaines, sans informaticien ni budget de sécurité, ne savent pas si leurs salariés reconnaîtront un SMS, un message WhatsApp ou un e-mail frauduleux, ni si leur propre nom de domaine peut être usurpé ; une seule erreur peut coûter un virement, des données clients ou l'activité entière, et les offres existantes sont pensées pour de grandes entreprises, en anglais ou en français.</p></div>
""")
    d.add(d.h3("Le problème est massif", toc=True))
    d.add(table(["Indicateur", "Valeur", "Source et date"], [
        ["Tentatives de phishing bloquées au Maroc", "6,4 millions", "Kaspersky, année 2024 (EcoActu, Medias24)"],
        ["Tentatives d'attaques détectées au Maroc", "20,7 millions au 1er semestre", "Kaspersky, S1 2025 (Finances News Hebdo)"],
        ["Attaques hebdomadaires par organisation", "2 317 au Maroc contre 1 963 dans le monde", "Check Point, African Perspectives on Cyber Security 2025, p. 25"],
        ["Incidents traités par la DGSSI", "879, dont 109 avec intervention sur site", "DGSSI, janvier à septembre 2025 (Le360, H24info)"],
        ["Fuite revendiquée à la CNSS", "Plus de 53 000 fichiers, environ 500 000 entreprises", "CybelAngel, INCIBE-CERT, avril 2025 ; volumes non confirmés par la CNSS"],
        ["Maturité cyber des organisations marocaines", "Indice 56 %, 16 % sans budget cyber identifié", "AUSIMètre 2026 (AUSIM et PwC), 62 organisations"],
        ["Rançongiciel dans les violations des PME", "88 % contre 39 % pour les grandes", "Verizon DBIR 2025, PME de moins de 1 000 salariés"],
        ["Facteur humain dans les violations", "62 %", "Verizon DBIR 2026"],
        ["Taux de clic par mobile (SMS, voix) face à l'e-mail", "40 % plus élevé", "Verizon DBIR 2026"],
    ], num_cols=(1,), cls="small", widths=["38%", "26%", "36%"]))
    d.add('<p class="small muted">Le chiffre Kaspersky mesure des tentatives bloquées par un éditeur, pas des victimes ; le chiffre DGSSI couvre surtout le secteur public. Aucun ne mesure directement les PME marocaines : c\'est pourquoi l\'équipe a produit sa propre mesure.</p>')
    d.add(d.h3("Notre mesure : l'usurpation d'e-mail reste possible chez la majorité des grands acteurs", toc=True))
    d.add(d.figure("dmarc", "Politique DMARC publiée par 57 grandes organisations marocaines (banques, assurances, télécoms, industrie, énergie, distribution, transport, santé, enseignement)",
                   svg_inline("fig_dmarc.svg"), "Mesure de l'équipe par DNS-over-HTTPS le 07/12/2026 ; méthode en annexe C ; résultats agrégés dans donnees/etude_dmarc_agregats.csv"))
    d.add(f"""
<div class="cols">
<p>Le protocole DMARC indique aux serveurs de messagerie quoi faire d'un e-mail qui prétend venir d'un domaine sans en avoir le droit. Sans DMARC, ou avec une politique « none » (observation seule), un fraudeur peut envoyer un e-mail portant l'adresse exacte d'une banque ou d'un fournisseur. Sur 57 grandes organisations marocaines disposant d'un serveur de messagerie, 18 n'ont aucune politique DMARC et 14 se limitent à l'observation : 32 domaines, soit 56,1 %, restent usurpables ({d.ref("dmarc")}). 54 publient un enregistrement SPF, dont 42 en mode strict.</p>
<p>Si de grandes organisations dotées d'équipes informatiques laissent cette porte ouverte, les PME, qui n'en ont pas, sont au moins aussi exposées, et leurs salariés reçoivent des messages usurpant ces grandes marques. Le problème est double : protéger le domaine de la PME, et apprendre aux salariés à reconnaître les messages qui usurpent les autres. Les noms des organisations mesurées ne sont pas publiés : l'objectif est d'informer, pas d'exposer.</p>
</div>""")
    d.add(d.h3("Qui a le problème, et comment il le contourne aujourd'hui", toc=True))
    d.add("""
<div class="persona">
<div class="box"><span class="tag">Persona hypothétique, à valider</span>
<h4>Dirigeante d'une fiduciaire de 8 personnes, Casablanca</h4>
<p class="small">Tient la paie et les déclarations de 60 TPE clientes. Reçoit des e-mails et des messages WhatsApp « de la DGI » ou « de la CNSS ». Craint un faux ordre de virement sur le compte d'un client. Pas d'informaticien ; un prestataire passe quand une imprimante tombe en panne. Décide seule des dépenses sous 500 MAD par mois.</p></div>
<div class="box"><span class="tag">Persona hypothétique, à valider</span>
<h4>Gérant d'une agence de voyage de 5 personnes, Marrakech</h4>
<p class="small">Encaisse par virement et carte ; échange avec ses clients surtout sur WhatsApp, en darija et en français. A déjà reçu un faux message « colis bloqué » sur le téléphone de l'agence. Veut une solution qui ne demande ni installation ni formation longue.</p></div>
</div>
""")
    d.add(table(["Solution actuelle", "Limite pour une TPE ou PME"], [
        ["Rien, ou « faire attention »", "Aucune mesure ; l'erreur d'un salarié suffit"],
        ["Antivirus et filtre de messagerie", "Ne couvre ni WhatsApp ni les SMS ; n'apprend rien au salarié"],
        ["Plateformes internationales de sensibilisation (KnowBe4, Hoxhunt, Riot...)", "Contenus non localisés en darija, scénarios non marocains, vente par devis"],
        ["Prestataires et MSSP marocains (DataProtect, offres des opérateurs)", "Orientés grands comptes et secteur public ; aucune offre de sensibilisation PME en darija trouvée"],
        ["Formation ponctuelle en salle", "Coûteuse, oubliée en quelques semaines, sans mesure"],
    ], cls="small", widths=["42%", "58%"]))

    # ============================================================ L2
    d.add(d.h2("L2", "Livrable 2 · Évaluation de l'idée", kicker="Partie II · Les six livrables · L2"))
    d.add(d.h3("Grille des quatre critères", toc=True))
    d.add(table(["Critère", "Question du cours", "Ce que nous savons", "Ce qui reste à prouver", "Note"], [
        ["<b>Désirable</b>", "Quelqu'un a-t-il vraiment ce problème ? Est-il prêt à changer ses habitudes et à payer ?",
         "Menace massive et mesurée (L1) ; 56,1 % des grands domaines usurpables ; aucune offre PME en darija repérée",
         "Volonté de payer 199 MAD par mois (H4) ; adoption de WhatsApp comme canal de formation (H5)", "<div class='score s4'>4</div>"],
        ["<b>Faisable</b>", "Les données, les compétences, la puissance de calcul existent-elles ? Quel TRL ?",
         "MVP fonctionnel : scan DNS et web, coach à règles et IA, micro-formation ; 10 tests ; Docker. Compétences IA et cyber de l'équipe",
         "Précision du coach sur un corpus marocain étiqueté (H7) ; intégration WhatsApp Business", "<div class='score s4'>4</div>"],
        ["<b>Viable</b>", "Le modèle couvre-t-il les coûts (inférence, support, conformité) ? Qui paie, combien ?",
         f"Coût variable plafonné à {n(H['cout_poste'], 1)} MAD par poste et par mois ; marge brute de {n(100 * MARGE[2], 0)} % en 2029 ; payeur : le dirigeant",
         "Taux de conversion et d'attrition réels ; adhésion des fiduciaires (H3)", "<div class='score s4'>4</div>"],
        ["<b>Responsable</b>", "Éthique, biais, vie privée ; conformité (loi 09-08, AI Act) ; double usage",
         "Aucun stockage des messages analysés ; simulations limitées aux domaines vérifiés ; pas de sanction individuelle",
         "Déclaration CNDP, transfert hors Maroc de l'API d'IA (art. 43-44), biais linguistiques du modèle", "<div class='score s4'>4</div>"],
    ], cls="small", widths=["11%", "22%", "30%", "29%", "8%"]))
    d.add(d.h3("Fiche d'identité de l'innovation", toc=True))
    d.add(table(["Rubrique", "DARQA"], [
        ["Nom", "DARQA (درقة, « bouclier » en darija et en arabe)"],
        ["Objet (typologie selon l'objet)", "Innovation de service, complétée par une innovation de modèle d'affaires (sécurité vendue par abonnement et distribuée par les fiduciaires)"],
        ["Intensité", "Incrémentale sur la technologie (SPF, DMARC, classification de texte existent), architecturale sur l'assemblage : audit technique, coach IA multilingue et formation par messagerie dans une seule offre pour TPE"],
        ["Rapport au marché", "Innovation de continuité, tirée par le marché (market pull)"],
        ["Typologies complémentaires", "Frugale et inclusive (public mal servi, smartphone, darija) ; marketing (freemium) ; ouverte (outil d'audit libre sous Apache 2.0)"],
        ["Adoptants visés (Rogers)", "Innovateurs et adopteurs précoces : fiduciaires et PME déjà sensibilisées après un incident ; la majorité précoce suivra via les prescripteurs"],
        ["TRL actuel", "<b>TRL 4</b> : éléments clés validés en laboratoire (scan sur domaines réels, coach testé sur messages types)"],
        ["TRL visé", "TRL 6 au mois 3 (prototype démontré chez 5 PME pilotes) ; TRL 7 vers le mois 9 (démonstration en environnement opérationnel chez des clients payants)"],
        ["Modèle économique", "SaaS par abonnement, freemium d'entrée, commission de canal"],
        ["Piste de l'atelier", "PME, avec déclinaisons sectorielles (santé, éducation, agriculture) en vagues 2 et 3"],
    ], cls="small", widths=["26%", "74%"]))
    d.add(d.h3("Risques principaux", toc=True))
    d.add(table(["Risque", "Probabilité", "Impact", "Parade"], [
        ["Faible volonté de payer des TPE", "Moyenne", "Fort", "Prix d'entrée forfaitaire ; financement par l'assureur ou la fiduciaire ; pivot vers une offre B2B2C en marque blanche"],
        ["Retard du Tech Start (trésorerie minimale de 30 600 MAD au mois 3)", "Moyenne", "Fort", "Report des salaires des fondateurs ; demande déposée dès le mois 1"],
        ["Faux positifs du coach", "Moyenne", "Moyen", "Moteur de règles explicable en secours ; corpus étiqueté ; retour utilisateur en un clic"],
        ["Détournement des simulations (double usage)", "Faible", "Fort", "Vérification DNS de la propriété du domaine, modèles validés, journalisation, aucune saisie de mot de passe"],
        ["Transfert de données vers l'API d'IA hors Maroc", "Certaine si IA activée", "Moyen", "Masquage des données personnelles avant envoi, autorisation CNDP, option règles seules"],
        ["Copie par un acteur installé (opérateur, MSSP)", "Moyenne", "Moyen", "Corpus darija et canal fiduciaire difficiles à copier ; partenariat plutôt que concurrence"],
    ], cls="small", widths=["30%", "12%", "10%", "48%"]))

    # ============================================================ L3
    d.add(d.h2("L3", "Livrable 3 · Hypothèses, MVP et indicateurs", kicker="Partie II · Les six livrables · L3"))
    d.add("""<p class="lead">Le MVP n'est pas une version réduite du produit : c'est l'expérience la moins chère qui permet de tester nos hypothèses les plus risquées dans la boucle Construire, Mesurer, Apprendre.</p>""")
    d.add(d.h3("Hypothèses à tester", toc=True))
    d.add(table(["#", "Hypothèse", "Mesure", "Seuil de validation", "Méthode", "Échéance"], [
        ["H1", "Les dirigeants de TPE ont subi une tentative de fraude par message dans l'année", "Part des interviewés citant un cas précis", "≥ 6 sur 10", "10 entretiens (annexe A)", "13/12/2026"],
        ["H2", "Le scan gratuit suscite l'intérêt", "Part des scans suivis d'un contact laissé", "≥ 30 %", "Page d'accueil et formulaire", "Mois 2"],
        ["H3", "Les fiduciaires acceptent de prescrire", "Fiduciaires signant un accord de prescription à 20 %", "≥ 2 sur 3 rencontrées", "Rendez-vous, lettre d'intention", "Mois 3"],
        ["H4", "Le prix de 199 MAD par mois est acceptable", "PME pilotes signant une lettre d'intention payante", "≥ 2 sur 5", "Fin du pilote gratuit", "Mois 3"],
        ["H5", "WhatsApp est un bon canal de formation", "Salariés terminant au moins 3 micro-formations en 4 semaines", "≥ 60 %", "Pilote, 5 PME", "Mois 3"],
        ["H6", "DARQA change les comportements", "Baisse du taux de clic en simulation consentie entre semaines 1 et 8", "≥ 30 % de baisse", "Pilote, simulation consentie", "Mois 5"],
        ["H7", "Le coach est fiable", "Précision et faux positifs sur 200 messages étiquetés FR, darija, arabe", "Précision ≥ 85 %, faux positifs ≤ 10 %", "Corpus de test", "Mois 2"],
    ], cls="small", widths=["5%", "27%", "23%", "15%", "18%", "12%"]))
    d.add('<p class="small">Règle de pivot : si H1 ou H4 échouent, l\'équipe teste une offre vendue aux fiduciaires et aux assureurs (B2B2C) avant tout autre développement ; si H7 échoue, le coach reste en moteur de règles et l\'IA n\'est activée qu\'en second avis.</p>')
    d.add(d.h3("Le MVP réalisé", toc=True))
    d.add(f"""
<div class="cols">
<p><b>Darqa Scan</b> interroge le DNS public par DNS-over-HTTPS et la page d'accueil HTTPS d'un domaine. Dix contrôles notés sur 100 : DMARC (25 points), SPF et HTTPS (15 chacun), HSTS et politique CSP (10 chacun), DNSSEC, redirection HTTPS, X-Content-Type-Options, protection anti-clickjacking et Referrer-Policy (5 chacun). Chaque écart produit un correctif en français et en darija. L'audit est passif : aucune requête intrusive.</p>
<p><b>Darqa Coach</b> analyse un message collé par l'utilisateur. Un moteur de règles explicable repère six signaux (urgence, demande de code, gain inattendu, demande de paiement, usurpation d'institution, demande de discrétion) en français, darija latine et arabe, ainsi que les liens suspects (raccourcisseurs, extensions à risque, imitation de marques marocaines). Si un accès à une API de modèle de langage est configuré, un second avis IA est donné ; le moteur de règles reste affiché à côté. Le message n'est jamais stocké.</p>
<p><b>Micro-formation</b> : un quiz de reconnaissance des arnaques, prototype des capsules WhatsApp.</p>
<p>Non réalisé à ce stade : intégration WhatsApp Business, plateforme de simulation, tableau de bord du dirigeant, paiement en ligne. Ces modules sont planifiés (fiche technique, feuille de route).</p>
</div>
<div class="grid2">
{d.figure("shot_scan", "Darqa Scan : audit d'un domaine public, note et correctifs", img("mvp_scan.png"), "MVP DARQA v0.1, capture du 08/12/2026", cls="shot")}
{d.figure("shot_coach", "Darqa Coach : analyse d'un faux message en darija", img("mvp_coach.png"), "MVP DARQA v0.1", cls="shot")}
</div>
<div class="grid2">
{d.figure("shot_quiz", "Micro-formation : quiz de reconnaissance", img("mvp_quiz.png"), "MVP DARQA v0.1", cls="shot")}
{d.figure("shot_mobile", "Interface mobile, largeur 390 px", img("mvp_mobile.png", "62%"), "MVP DARQA v0.1", cls="shot")}
</div>
""")
    d.add(d.h3("Indicateurs de mesure", toc=True))
    d.add(table(["Étape", "Indicateur", "Définition", "Cible pilote", "Cible mois 12"], [
        ["Acquisition", "Scans gratuits", "Domaines audités par mois", "100", "1 000"],
        ["Activation", "Contact qualifié", "Scans suivis d'un contact", "30 %", "25 %"],
        ["Conversion", "Freemium vers payant", "Comptes payants sur comptes gratuits actifs", "n. a.", "3 %"],
        ["Rétention", "Attrition mensuelle", "Clients perdus sur clients du mois précédent", "n. a.", "≤ 2 %"],
        ["Engagement", "Micro-formations terminées", "Par salarié et par mois", "≥ 3", "≥ 3"],
        ["Impact", "Taux de clic en simulation", "Clics sur liens piégés consentis", "- 30 %", "- 50 %"],
        ["Impact", "Taux de signalement", "Messages suspects signalés au coach", "Hausse", "≥ 1 par salarié et par mois"],
        ["Qualité IA", "Précision du coach", "Sur corpus étiqueté de 200 messages", "≥ 85 %", "≥ 90 %"],
        ["Revenu", "MRR", "Revenu mensuel récurrent", "0", f"{n(R['mrr_end'][0])} MAD"],
    ], num_cols=(3, 4), cls="small", widths=["13%", "20%", "35%", "15%", "17%"]))

    # ============================================================ L4
    d.add(d.h2("L4", "Livrable 4 · Business Model Canvas et plan de financement", kicker="Partie II · Les six livrables · L4"))
    bmc = """<div class="bmc">
<div class="kp"><h5>Partenaires clés</h5><ul><li>Fiduciaires et experts-comptables (prescription, 20 % récurrents)</li><li>Assureurs proposant une garantie cyber aux PME</li><li>Opérateurs télécoms (distribution, à démarcher)</li><li>APEBI, CGEM, associations professionnelles</li><li>Fournisseur d'API d'IA et hébergeur (sous-traitants, art. 23)</li><li>Innov Invest et structures labellisées</li></ul></div>
<div class="ka"><h5>Activités clés</h5><ul><li>Développement de la plateforme</li><li>Contenus de micro-formation en darija</li><li>Veille sur les arnaques marocaines</li><li>Animation du canal</li></ul></div>
<div class="vp"><h5>Proposition de valeur</h5><ul><li>Savoir en 1 minute si son domaine peut être usurpé, gratuitement</li><li>Un réflexe anti-arnaque pour chaque salarié, en darija, sur WhatsApp, 10 minutes par mois</li><li>Un avis immédiat sur un message suspect</li><li>Un dossier de conformité 09-08 prêt à l'emploi</li><li>Sans informaticien, sans installation</li></ul></div>
<div class="cr"><h5>Relation client</h5><ul><li>Libre-service et assistance WhatsApp</li><li>Rapport mensuel au dirigeant</li><li>Accompagnement par la fiduciaire</li></ul></div>
<div class="cs"><h5>Segments</h5><ul><li>TPE de 1 à 10 postes : offre Essentiel</li><li>PME de 11 à 50 postes : offre PME</li><li>PME à données sensibles, 50 à 250 postes : offre Pro</li><li>Prescripteurs : fiduciaires, assureurs</li></ul></div>
<div class="kr"><h5>Ressources clés</h5><ul><li>Corpus de messages frauduleux marocains (FR, darija, arabe)</li><li>Moteur de règles et prompts (secret)</li><li>Équipe IA et cyber, marque DARQA</li></ul></div>
<div class="ch"><h5>Canaux</h5><ul><li>Scan gratuit (PLG)</li><li>Réseau des fiduciaires</li><li>Assureurs, événements CGEM et APEBI</li><li>LinkedIn, WhatsApp</li></ul></div>
<div class="co"><h5>Structure de coûts</h5><ul><li>Salaires (fondateurs dès le mois 4, 4 recrues entre les mois 13 et 28)</li><li>Coût variable : IA, messagerie, stockage, plafonné à 2,5 MAD par poste et par mois</li><li>Commissions de canal, marketing, conformité, tests d'intrusion, PI</li></ul></div>
<div class="rs"><h5>Sources de revenus</h5><ul><li>Essentiel : 199 MAD HT par mois, forfait jusqu'à 10 postes</li><li>PME : 25 MAD HT par utilisateur et par mois</li><li>Pro : 35 MAD HT par utilisateur et par mois, mise en service 2 500 MAD</li><li>Scan gratuit ; marque blanche en vague 3 (non chiffrée)</li></ul></div>
</div>"""
    d.add(d.figure("bmc", "Business Model Canvas de DARQA (Osterwalder et Pigneur, 2010)", bmc, "Équipe DARQA"))
    d.add(d.h3("Prix et économie unitaire", toc=True))
    d.add(f"""
<div class="cols">
<p>Le prix par utilisateur de l'offre PME (25 MAD par mois) est aligné sur le prix catalogue de KnowBe4 pour sa formation de base : 2,40 $ par poste et par mois pour 25 à 50 postes sur trois ans (page tarifaire, mai 2026), soit {n(2.40 * USD, 1)} MAD au cours Bank Al-Maghrib du 07/12/2026 (1 $ = 10,1520 MAD). DARQA y ajoute la langue, WhatsApp, l'audit du domaine et le kit 09-08. L'offre Essentiel, forfaitaire, évite à une TPE de compter ses postes : 199 MAD par mois, soit 19,90 MAD par poste à 10 postes.</p>
<p>Le coût variable est fixé à {n(H['cout_poste'], 1)} MAD par poste et par mois. Ce plafond est prudent : au tarif public d'un modèle de langage léger du marché (0,10 $ par million de jetons en entrée, 0,50 $ en sortie), huit analyses de 3 000 jetons en entrée et 1 000 en sortie coûtent environ 0,07 MAD par salarié et par mois ; le reste de l'enveloppe couvre la messagerie WhatsApp Business, dont le tarif pour le Maroc reste à confirmer, et le stockage.</p>
</div>""")
    d.add(table(["Offre", "Revenu / mois", "Contribution / mois", "Attrition / mois", "LTV 36 mois", "LTV / CAC"], [
        [u["nom"], n(u["prix"]), n(u["contrib"]), f"{n(100 * u['churn'], 1)} %", n(u["ltv"]), f"{n(u['ltv'] / CAC_Y2, 1)}"]
        for u in UE.values()], num_cols=(1, 2, 3, 4, 5), cls="small", widths=["14%", "16%", "22%", "15%", "18%", "15%"]))
    d.add(f'<p class="small">Montants en MAD HT. Contribution = prix - commission moyenne ({n(100 * H["part_canal"] * H["commission"], 0)} %, la moitié des clients venant du canal à 20 %) - coût variable. LTV plafonnée à 36 mois pour rester prudente. CAC de 2028 = budget marketing annuel / nouveaux clients = {n(H["marketing"][1] * 12)} / {NEW_Y2} = {n(CAC_Y2)} MAD. Toutes les valeurs dérivent d\'hypothèses à valider par H3 et H4.</p>')
    d.add(d.h3("Taille de marché", toc=True))
    d.add(f"""
<div class="kpis">
<div class="kpi"><div class="v">380 230</div><div class="l">entreprises personnes morales (OMTPME, 2024) : population de référence.</div></div>
<div class="kpi"><div class="v">{n(TAM / 1e6)} M MAD</div><div class="l">plafond théorique annuel si chacune payait l'offre Essentiel (199 MAD x 12).</div></div>
<div class="kpi"><div class="v acc">{n(100 * CLI_END / N_PM, 2)} %</div><div class="l">part visée fin 2029 : {n(CLI_END)} clients. L'objectif ne suppose pas de conquérir le marché.</div></div>
</div>""")
    pl_title = d.h3("Plan financier sur 36 mois", toc=True)
    fin_rows = [
        ["Chiffre d'affaires", *[k(v) for v in Y["ca"]]],
        ["Commissions de canal", *[k(-v) for v in Y["commissions"]]],
        ["Coûts variables (IA, messagerie)", *[k(-v) for v in Y["cout_var"]]],
        ["<b>Marge brute</b>", *[f"<b>{k(Y['ca'][j] - Y['commissions'][j] - Y['cout_var'][j])}</b>" for j in range(3)]],
        ["Salaires des fondateurs", *[k(-v) for v in Y["sal_fond"]]],
        ["Salaires des recrues", *[k(-v) for v in Y["sal_recrues"]]],
        ["Charges sociales patronales", *[k(-v) for v in Y["charges_soc"]]],
        ["Marketing", *[k(-v) for v in Y["marketing"]]],
        ["Hébergement, bureau, comptable, assurance", *[k(-(Y["hebergement"][j] + Y["bureau"][j] + Y["comptable"][j] + Y["assurance"][j])) for j in range(3)]],
        ["Charges ponctuelles (création, PI, tests d'intrusion)", *[k(-v) for v in Y["ponctuel"]]],
        ["<b>Résultat</b>", *[f"<b>{k(v)}</b>" for v in Y["resultat"]]],
        ["Financements reçus", *[k(v) for v in Y["financement"]]],
        ["Trésorerie en fin d'année", *[k(v) for v in Y["tresorerie"]]],
    ]
    d.add('<div class="keep">' + pl_title + table(["En milliers de MAD HT", "2027", "2028", "2029"], fin_rows, num_cols=(1, 2, 3),
                cls="small", total_last=True, widths=["58%", "14%", "14%", "14%"]) + "</div>")
    d.add(f"""
{d.figure("treso", "Trésorerie et chiffre d'affaires mensuels, janvier 2027 à décembre 2029, en milliers de MAD", svg_inline("fig_tresorerie.svg"), "Modèle financier DARQA (sources/modele.py et 05_Plan_financier_DARQA.xlsx)")}
<div class="cols">
<p>Le chiffre d'affaires passe de {k(Y['ca'][0])} k MAD en 2027 à {n(Y['ca'][2] / 1e6, 2)} M MAD en 2029, avec {n(CLI_END)} clients en décembre 2029 ({n(Y['cli_E'][2])} Essentiel, {n(Y['cli_P'][2])} PME, {n(Y['cli_Pro'][2])} Pro). Le premier mois bénéficiaire est octobre 2029 ({d.ref("treso")}). Le point bas de trésorerie, {n(R['cash_min'])} MAD, survient au mois {R['cash_min_month']}, avant le versement attendu du Tech Start : c'est le risque principal du plan, couvert par le report des salaires des fondateurs (qui ne sont versés qu'à partir du mois 4).</p>
<p>Les hypothèses complètes, modifiables, sont dans le classeur Excel : chaque cellule mensuelle y est une formule, et le classeur recalculé par Excel reproduit le modèle Python à l'identique. Les charges patronales (21,09 %) proviennent de sources secondaires et doivent être confirmées auprès de la CNSS.</p>
</div>""")
    losses = -sum(Y["resultat"])
    d.add(d.h3("Plan de financement : sources et emplois", toc=True))
    d.add('<div class="grid2"><div>' + table(["Sources", "MAD", "Mois"], [
        [esc(lbl), n(a), str(m)] for m, lbl, a in H["financement"]] + [["<b>Total</b>", f"<b>{n(R['financement_total'])}</b>", ""]],
        num_cols=(1, 2), cls="small") + '</div><div>' + table(["Emplois sur 36 mois", "MAD"], [
        ["Couverture des pertes cumulées 2027-2029", n(losses)],
        ["Trésorerie de sécurité fin 2029", n(Y["tresorerie"][2])],
        ["<b>Total</b>", f"<b>{n(losses + Y['tresorerie'][2])}</b>"]], num_cols=(1,), cls="small") + "</div></div>")
    d.add("""
<p><b>Tech Start</b> (Innov Invest, Tamwilcom) finance les startups technologiques ayant dépassé le stade de la preuve de concept. Le plafond publié varie selon les sources, de 200 000 à 400 000 DH (ce dernier cité pour les projets avec brevet) ; le plan retient 200 000 MAD, à confirmer auprès d'une structure d'accompagnement labellisée. <b>Innov Risk</b> est une avance remboursable plafonnée, selon le cours, à 50 % des apports des investisseurs et à 2 MDH : 600 000 MAD correspondent à 50 % du seed. Le seed de 1,2 MDH serait cherché auprès de business angels et des fonds d'amorçage soutenus par le dispositif public de 2025 ; sa valorisation reste à négocier.</p>""")

    # ============================================================ L5
    d.add(d.h2("L5", "Livrable 5 · Protection : propriété intellectuelle et données", kicker="Partie II · Les six livrables · L5"))
    d.add(d.h3("Tableau de propriété intellectuelle", toc=True))
    d.add(table(["Actif", "Nature", "Protection choisie", "Action", "Échéance", "Coût estimé (MAD)"], [
        ["Code source de la plateforme", "Œuvre logicielle", "Droit d'auteur (loi 2-00), dépôt privé ; cession des droits des fondateurs à la société par le pacte d'associés", "Dépôt Git signé et horodaté ; clause de cession", "Mois 1", "Inclus (avocat)"],
        ["Moteur de règles, pondérations, prompts", "Savoir-faire", "Secret d'affaires", "Accès restreint, NDA, journalisation", "Mois 1", "0"],
        ["Corpus de messages frauduleux marocains", "Base de données", "Droit sur la compilation, secret, contrats de contribution (CGU)", "CGU et consentement des contributeurs", "Mois 2", "Inclus (avocat)"],
        ["Procédé de notation combinant hygiène technique et comportement", "Procédé technique", "Brevet de procédé à étudier ; le programme en tant que tel n'est pas brevetable (loi 17-97)", "Recherche d'antériorité, décision", "Mois 18 à 20", "40 000 (option)"],
        ["Marque DARQA", "Signe distinctif", "Marque OMPIC, classes 9, 41 et 42, après recherche d'antériorité", "Recherche puis dépôt en ligne", "Mois 1", "5 400 + 5 000 de conseil"],
        ["Noms de domaine", "Identifiants", "Enregistrement : darqa.ma, darqa.ai, darqa.io libres au 07/12/2026 ; darqa.com déjà parqué", "Réservation immédiate", "Mois 0", "Faible"],
        ["Micro-formations, quiz, scénarios", "Œuvres", "Droit d'auteur ; licence d'usage aux clients", "Mentions et CGU", "Mois 3", "0"],
        ["Interface et charte graphique", "Œuvres, dessins", "Droit d'auteur ; dessins et modèles en option", "Archivage daté", "Mois 6", "0"],
    ], cls="small", widths=["18%", "11%", "27%", "17%", "10%", "17%"]))
    d.add("""<p class="small muted">Coût de marque : 1 800 MAD par classe pour une société selon un guide tiers (avril 2026), non confirmé sur le site de l'OMPIC, qui accorde jusqu'à 50 % de réduction pour le dépôt en ligne. Le budget retient le tarif plein. À l'international, le PCT permet une demande unique (taxe de base de 1 330 CHF au barème 2026 de l'OMPI, niveau de confiance moyen).</p>""")
    d.add(d.h3("Choix des licences", toc=True))
    d.add(table(["Composant", "Licence", "Justification"], [
        ["Plateforme DARQA (SaaS)", "Propriétaire, contrat d'abonnement", "Le cœur de valeur (coach, corpus, simulations) reste fermé et protégé par le secret"],
        ["Outil d'audit en ligne de commande darqa-scan", "Apache 2.0", "Licence permissive avec clause de brevet : diffusion large, confiance des prescripteurs, acquisition (PLG) ; ne contient ni le coach ni le corpus"],
        ["Kit grand public anti-arnaque (affiches, fiches)", "CC BY 4.0", "Impact social et notoriété : réutilisable par les associations et les fiduciaires avec attribution"],
        ["Dépendances logicielles", "MIT, BSD, Apache 2.0 acceptées ; AGPLv3 exclue du cœur ; GPLv3 examinée au cas par cas", "L'AGPL impose de publier le code d'un service réseau : incompatible avec un SaaS fermé"],
        ["API d'IA tierce", "Conditions commerciales du fournisseur", "Vérifier que les données clients ne servent pas à l'entraînement ; contrat de sous-traitance"],
    ], cls="small", widths=["26%", "24%", "50%"]))
    d.add("""
<div class="note"><span class="cap">Divulgation</span>La soutenance du 14 décembre et ce dossier sont des divulgations publiques. Ils ne décrivent ni les pondérations du coach, ni les prompts, ni le détail du procédé de notation, pour préserver la nouveauté d'un éventuel brevet. Toute démonstration à un tiers avant décision passe par un accord de confidentialité.</div>""")
    d.add(d.h3("Données personnelles et sécurité dès la conception", toc=True))
    d.add(table(["Traitement", "Données", "Base légale (loi 09-08)", "Mesures"], [
        ["Audit de domaine", "Nom de domaine, en-têtes publics", "Pas de donnée personnelle", "Requêtes passives, limitation de débit"],
        ["Analyse d'un message suspect", "Texte collé, pouvant contenir des données de tiers", "Consentement de l'utilisateur (art. 4)", "Traitement en mémoire, aucun stockage ; masquage des numéros, e-mails et noms avant envoi à l'API d'IA (à développer) ; option règles seules"],
        ["Comptes et formation des salariés", "Nom, numéro WhatsApp, résultats de formation", "Contrat avec l'employeur, information préalable des salariés", "Déclaration préalable CNDP (art. 12) ; résultats agrégés pour le dirigeant, pas de classement nominatif"],
        ["Simulations d'hameçonnage", "Clics et signalements", "Contrat signé par le dirigeant, information des salariés par une charte", "Propriété du domaine prouvée par un enregistrement DNS ; aucune page ne collecte de mot de passe ; pas de scénario sur la santé, le deuil ou le salaire"],
        ["Sous-traitance (hébergeur, API d'IA)", "Toutes", "Contrat de sous-traitance (art. 23)", "Chiffrement en transit et au repos ; transfert hors Maroc : pays à protection adéquate ou autorisation CNDP (art. 43-44)"],
    ], cls="small", widths=["19%", "22%", "22%", "37%"]))
    d.add("""<p class="small">Sanctions de référence : jusqu'à 200 000 DH d'amende pour défaut de mesures de sécurité (art. 58), amendes doublées pour les personnes morales (art. 64). Pour le marché européen, le coach relève des obligations de transparence de l'AI Act envers les personnes qui interagissent avec un système d'IA (art. 50). Le détail technique (STRIDE, chiffrement, journalisation) est dans la fiche technique.</p>""")

    # ============================================================ L6
    d.add(d.h2("L6", "Livrable 6 · Présentation", kicker="Partie II · Les six livrables · L6"))
    d.add("""<p class="lead">Douze diapositives, quatorze minutes trente, quatre orateurs ; trente secondes de marge sur les quinze minutes autorisées. Ordre imposé : Problème, Solution, Marché, Modèle, Protection, Demande.</p>""")
    deck = [
        (1, "DARQA, le bouclier anti-arnaque des PME", "Titre, accroche, équipe", "A", "0:15"),
        (2, "Le problème", "Menaces chiffrées ; énoncé ; persona", "D", "1:30"),
        (3, "Notre preuve : 56,1 % usurpables", "Étude DMARC de l'équipe (" + d.ref("dmarc") + ")", "C", "1:00"),
        (4, "La solution et les quatre critères", "Scan, Coach, Conformité ; grille ; TRL 4 vers 7", "B", "1:15"),
        (5, "Démonstration du MVP", "Scan d'un domaine public ; coach sur un message en darija", "B", "2:00"),
        (6, "Ce que nous allons mesurer", "Hypothèses H1 à H7 ; seuils de pivot", "C", "0:45"),
        (7, "Marché et segments", "380 230 entreprises ; vagues sectorielles ; personas", "D", "1:15"),
        (8, "Mise sur le marché et concurrence", "Scan gratuit, fiduciaires, assureurs ; carte concurrentielle", "D", "1:15"),
        (9, "Modèle économique", "BMC ; prix ; économie unitaire", "A", "1:15"),
        (10, "Plan financier", "Trésorerie 36 mois ; rentabilité au mois 34", "A", "1:15"),
        (11, "Protection", "Marque, secret, licences ; loi 09-08 ; double usage", "C", "1:30"),
        (12, "La demande", "Équipe et rôles ; 2,1 MDH ; usage ; jalons", "A", "1:15"),
    ]
    d.add(table(["#", "Titre", "Contenu", "Orateur", "Durée"], [[str(a), b, c, f"Membre {o}", t] for a, b, c, o, t in deck],
                num_cols=(4,), cls="small", widths=["5%", "30%", "45%", "11%", "9%"]))
    d.add(f"""
<div class="kpis k4">
<div class="kpi"><div class="v">4:00</div><div class="l">Membre A, CEO et CFO : diapositives 1, 9, 10, 12</div></div>
<div class="kpi"><div class="v">3:15</div><div class="l">Membre B, CTO : diapositives 4, 5</div></div>
<div class="kpi"><div class="v">3:15</div><div class="l">Membre C, RSSI et PI : diapositives 3, 6, 11</div></div>
<div class="kpi"><div class="v">4:00</div><div class="l">Membre D, CMO : diapositives 2, 7, 8</div></div>
</div>
<p>Le support est livré séparément (02_Presentation_DARQA.pptx et sa version PDF). La démonstration est enregistrée en vidéo de secours au cas où le réseau de la salle serait indisponible. Le script minuté et la répartition des questions du jury sont dans le guide de l'équipe (04_Guideline_equipe_DARQA.pdf).</p>
<div class="box"><h4 style="margin-top:0">La demande, en une phrase</h4><p style="font:400 12.5pt/1.45 var(--font-display);margin:0">Nous demandons 2 MDH de financement externe sur 12 mois (Tech Start 0,2 ; seed 1,2 ; Innov Risk 0,6) pour passer de 5 PME pilotes à {n(CLI_END)} clients en 2029 et atteindre l'équilibre mensuel en octobre 2029.</p></div>
""")

    # ============================================================ PARTIE III : marketing
    d.add(d.h2("05", "Marketing et mise sur le marché", kicker="Partie III · Marché · 05"))
    d.add(d.h3("Positionnement", toc=True))
    d.add("""<p class="lead">Pour les dirigeants de TPE et PME marocaines qui ne peuvent pas s'offrir un service informatique, DARQA est le bouclier anti-arnaque qui forme leurs salariés en darija sur WhatsApp et vérifie leur domaine, contrairement aux plateformes internationales pensées pour de grandes entreprises anglophones.</p>""")
    d.add(table(["Acteur", "Cible", "Sensibilisation des salariés", "Darija", "Prix public PME", "Canal"], [
        ["DARQA", "TPE et PME", "Oui, WhatsApp", "Oui", "Oui, 199 MAD par mois", "Fiduciaires, scan gratuit"],
        ["KnowBe4", "Toutes tailles", "Oui, e-mail et web", "Non trouvé", "Oui, en dollars", "Direct, revendeurs"],
        ["Cyber Guru (Casablanca)", "Entreprises", "Oui", "Non trouvé", "Non trouvé", "Direct"],
        ["DataProtect", "Grands comptes, public", "Non mentionnée sur le site", "Non", "Non", "Direct"],
        ["Offres des opérateurs (MSSP)", "Grands comptes", "Non mentionnée", "Non", "Non", "Force de vente"],
        ["ISSROAD", "PME, DSI externalisée", "Annoncée", "Non trouvé", "Non", "Direct"],
    ], cls="small", widths=["20%", "16%", "18%", "10%", "18%", "18%"]))
    d.add('<p class="small muted">Lecture des sites et articles listés en annexe D, décembre 2026. « Non trouvé » signifie absent de nos sources, pas absent du marché.</p>')
    d.add(d.h3("Canaux et entonnoir", toc=True))
    d.add(f"""
<div class="cols">
<p><b>Produit gratuit.</b> Le scan donne une note sur 100 et trois correctifs ; le rapport complet et la surveillance mensuelle demandent un compte. Objectif : 1 000 scans par mois au mois 12, 25 % de contacts, 3 % de conversion des comptes gratuits actifs (bas de la fourchette « bon » des benchmarks freemium).</p>
<p><b>Fiduciaires.</b> Une fiduciaire suit souvent plusieurs dizaines de TPE : chaque accord ouvre un portefeuille. Commission de 20 % sur la durée du contrat, kit de vente, webinaire mensuel. Le plan suppose que la moitié des clients vient de ce canal.</p>
<p><b>Assureurs.</b> Un assureur a intérêt à ce que ses assurés soient formés. Plusieurs assureurs présents au Maroc proposeraient une garantie cyber aux PME (comparateur en ligne, information à vérifier auprès des assureurs). Offre : DARQA comme service de prévention inclus ou remisé.</p>
<p><b>Communauté.</b> Kit grand public sous licence libre, publications LinkedIn sur les arnaques du mois, interventions aux événements CGEM et APEBI.</p>
<p>Budget marketing : {n(H['marketing'][0] * 9)} MAD en 2027 (9 mois), {n(H['marketing'][1] * 12)} MAD en 2028, {n(H['marketing'][2] * 12)} MAD en 2029.</p>
</div>""")
    d.add(d.h3("Plan des 90 premiers jours après la soutenance", toc=True))
    d.add(table(["Période", "Objectif", "Responsable", "Livrable"], [
        ["Semaines 1-2", "Création de la SARL, marque, domaines, dossier Tech Start", "Membres A et C", "Statuts, dépôt OMPIC, dossier déposé"],
        ["Semaines 1-4", "Recrutement de 5 PME pilotes via 3 fiduciaires", "Membre D", "5 conventions de pilote signées"],
        ["Semaines 3-8", "Intégration WhatsApp, tableau de bord, masquage des données", "Membre B", "Version 0.2 en pilote"],
        ["Semaines 3-6", "Déclaration CNDP, contrats de sous-traitance, charte des simulations", "Membre C", "Récépissé CNDP, contrats"],
        ["Semaines 6-12", "Mesure des hypothèses H2 à H7", "Toute l'équipe", "Rapport d'apprentissage, décision persévérer ou pivoter"],
    ], cls="small", widths=["14%", "42%", "16%", "28%"]))

    # ------------------------------------------------------------ 06 livres
    d.add(d.h2("06", "Ce que les ouvrages de référence apportent au projet", kicker="Partie III · Marché · 06"))
    d.add("""<p class="lead">Les ouvrages ci-dessous ont été choisis pour leur influence établie sur la création de startups et sur l'économie marocaine. Leurs idées sont résumées dans nos mots ; aucune citation n'est reproduite.</p>""")
    d.add(table(["Ouvrage", "Idée retenue", "Application à DARQA"], [
        ["Ries, <i>The Lean Startup</i>, Crown Business, 2011", "Construire, mesurer, apprendre ; le MVP teste une hypothèse ; pivoter sur des données", "Hypothèses H1 à H7 et règle de pivot (L3)"],
        ["Blank et Dorf, <i>The Startup Owner's Manual</i>, K&amp;S Ranch, 2012", "Découverte client avant exécution ; sortir du bureau", "10 entretiens avant la remise ; pilote avant la vente"],
        ["Osterwalder et Pigneur, <i>Business Model Generation</i>, Wiley, 2010", "Le modèle d'affaires en neuf blocs, testé bloc par bloc", "BMC (L4) et hypothèses par bloc"],
        ["Fitzpatrick, <i>The Mom Test</i>, 2013", "Interroger sur des faits passés, pas sur des intentions", "Guide d'entretien (annexe A)"],
        ["Rogers, <i>Diffusion of Innovations</i>, Free Press, 1962", "Adoption par catégories : innovateurs, précoces, majorités", "Cibler d'abord les PME déjà victimes d'un incident"],
        ["Moore, <i>Crossing the Chasm</i>, HarperBusiness, 1991", "Le gouffre entre précoces et majorité se franchit par un segment de tête", "Fiduciaires comme segment de tête et prescripteurs"],
        ["Christensen, <i>The Innovator's Dilemma</i>, Harvard Business School Press, 1997", "Les acteurs établis négligent les clients peu rentables", "Les PME, délaissées par les MSSP, sont l'angle d'entrée"],
        ["Radjou, Prabhu et Ahuja, <i>Jugaad Innovation</i>, Jossey-Bass, 2012", "Innovation frugale : faire mieux avec moins pour des publics mal servis", "Smartphone, WhatsApp, darija, pas d'installation"],
        ["Prahalad, <i>The Fortune at the Bottom of the Pyramid</i>, Wharton School Publishing, 2004", "Les marchés à faible revenu exigent prix, accès et confiance adaptés", "Forfait TPE, distribution par des tiers de confiance"],
        ["Thaler et Sunstein, <i>Nudge</i>, Yale University Press, 2008", "Le contexte de décision oriente le comportement", "Micro-formations courtes au moment du risque"],
        ["Kahneman, <i>Thinking, Fast and Slow</i>, Farrar, Straus and Giroux, 2011", "Les décisions rapides sont exploitées par l'urgence", "Le signal « urgence » est le premier indicateur du coach"],
        ["Mitnick et Simon, <i>The Art of Deception</i>, Wiley, 2002", "L'ingénierie sociale vise l'humain plutôt que la machine", "Simulations consenties fondées sur des prétextes réalistes"],
        ["Mazzucato, <i>The Entrepreneurial State</i>, Anthem Press, 2013", "L'État prend des risques d'innovation que le privé évite", "Recours à Innov Invest avant le capital privé"],
        ["Chauffour, <i>Le Maroc à l'horizon 2040</i>, Banque mondiale, 2017", "Le capital immatériel (institutions, compétences, confiance) conditionne l'émergence", "La confiance numérique des PME comme capital immatériel"],
        ["CSMD, <i>Le Nouveau Modèle de Développement</i>, rapport général, 2021", "Objectifs 2035 : startups, brevets, investissement privé", "DARQA contribue aux cibles startups et à la PI"],
    ], cls="small", widths=["36%", "34%", "30%"]))

    # ============================================================ PARTIE IV : equipe
    d.add(d.h2("07", "Équipe : une hiérarchie circulaire à quatre", kicker="Partie IV · Organisation · 07"))
    hier = """<svg viewBox="0 0 640 330" xmlns="http://www.w3.org/2000/svg" style="width:82%;height:auto;display:block;margin:0 auto;font-family:'Segoe UI',sans-serif">
<circle cx="320" cy="165" r="104" fill="none" stroke="oklch(88% 0.010 240)" stroke-width="1"/>
<circle cx="320" cy="165" r="46" fill="oklch(96% 0.008 240)" stroke="oklch(72% 0.18 38)" stroke-width="1.5"/>
<text x="320" y="161" text-anchor="middle" font-size="12" fill="oklch(11% 0.012 240)" font-family="Georgia,serif">Client PME</text>
<text x="320" y="177" text-anchor="middle" font-size="8.5" fill="oklch(45% 0.013 240)" font-family="'IBM Plex Mono',monospace">4 QUESTIONS</text>
<g font-family="'IBM Plex Mono',monospace">
<circle cx="320" cy="61" r="7" fill="oklch(11% 0.012 240)"/><text x="320" y="28" font-size="10" text-anchor="middle" fill="oklch(11% 0.012 240)">A · CEO ET CFO</text><text x="320" y="42" font-size="9" text-anchor="middle" fill="oklch(45% 0.013 240)">Viable · vision, finances</text>
<circle cx="424" cy="165" r="7" fill="oklch(11% 0.012 240)"/><text x="438" y="161" font-size="10" fill="oklch(11% 0.012 240)">B · CTO</text><text x="438" y="175" font-size="9" fill="oklch(45% 0.013 240)">Faisable · produit, données, TRL</text>
<circle cx="320" cy="269" r="7" fill="oklch(11% 0.012 240)"/><text x="320" y="296" font-size="10" text-anchor="middle" fill="oklch(11% 0.012 240)">C · RSSI ET PI</text><text x="320" y="310" font-size="9" text-anchor="middle" fill="oklch(45% 0.013 240)">Responsable · 09-08, sécurité, PI</text>
<circle cx="216" cy="165" r="7" fill="oklch(11% 0.012 240)"/><text x="202" y="161" font-size="10" text-anchor="end" fill="oklch(11% 0.012 240)">D · CMO</text><text x="202" y="175" font-size="9" text-anchor="end" fill="oklch(45% 0.013 240)">Désirable · clients, canaux</text>
</g>
</svg>"""
    d.add(d.figure("hier", "Organisation circulaire : chaque membre porte l'un des quatre critères du cours et l'animation tourne chaque semaine", hier, "Équipe DARQA"))
    d.add("""
<div class="cols">
<p>L'atelier demande cinq rôles pour quatre ou cinq personnes. À quatre, le CEO cumule la fonction de CFO : la vision et le financement sont liés dans une startup naissante. Chaque membre est propriétaire d'un des quatre critères d'évaluation : il doit apporter la preuve correspondante et peut bloquer une décision qui la contredit.</p>
<p>La hiérarchie est fonctionnelle, pas statutaire. Les décisions se prennent par consentement : une proposition est adoptée si personne n'a d'objection argumentée par un fait ou un risque. En cas de blocage au-delà de 24 heures, le propriétaire du critère concerné tranche ; à défaut, le CEO tranche, et la décision est consignée. L'animation des réunions tourne chaque semaine, pour que chacun pratique la conduite d'équipe.</p>
</div>""")
    d.add(table(["Activité", "A · CEO et CFO", "B · CTO", "C · RSSI et PI", "D · CMO"], [
        ["L1 Problème", "C", "C", "C", "R/A"],
        ["L2 Évaluation", "A", "R", "R", "R"],
        ["L3 MVP et indicateurs", "C", "R/A", "C", "C"],
        ["L4 BMC et plan de financement", "R/A", "C", "I", "C"],
        ["L5 PI et licences, données", "C", "C", "R/A", "I"],
        ["L6 Présentation", "R/A", "R", "R", "R"],
        ["Entretiens clients", "R", "I", "R", "R/A"],
        ["Assemblage et dépôt du PDF", "A", "I", "R", "I"],
    ], cls="small", widths=["32%", "17%", "17%", "17%", "17%"]))
    d.add('<p class="small">R : réalise · A : approuve et rend compte · C : consulté · I : informé. Un seul A par ligne.</p>')
    d.add(table(["Rituel", "Fréquence", "Durée", "Sortie"], [
        ["Point quotidien", "Chaque jour", "15 min", "Blocages et entraides"],
        ["Revue des preuves", "Hebdomadaire", "45 min", "Hypothèses validées, invalidées, à tester"],
        ["Répétition du pitch", "3 fois avant le 14/12", "30 min", "Chronométrage, questions du jury"],
        ["Rétrospective", "Après chaque livrable", "20 min", "Une amélioration de fonctionnement"],
    ], cls="small tight", widths=["28%", "24%", "14%", "34%"]))

    # ------------------------------------------------------------ 08 risques/jalons
    d.add(d.h2("08", "Jalons, limites et prochaines étapes", kicker="Partie IV · Organisation · 08"))
    d.add(table(["Mois", "Date", "Jalon", "Preuve attendue"], [
        ["0", "Déc. 2026", "Soutenance, dossier, MVP TRL 4", "Démonstration, 10 entretiens"],
        ["1", "Janv. 2027", "SARL, marque, domaines, dépôt Tech Start", "Statuts, récépissés"],
        ["3", "Mars 2027", "Fin du pilote, 5 PME : TRL 6", "Rapport des hypothèses H2 à H7"],
        ["4", "Avr. 2027", "Lancement commercial, Tech Start reçu", "Premiers clients payants"],
        ["9", "Sept. 2027", f"Test d'intrusion externe ; {n(clients(9))} clients : TRL 7", "Rapport de test, corrections"],
        ["10-12", "Oct.-déc. 2027", f"Seed puis Innov Risk ; {n(clients(12))} clients", "Pacte d'associés, convention"],
        ["13-28", "2028-2029", "Recrutements, vague 2 (santé, écoles, BTP)", "Déclaration CNDP mise à jour"],
        ["18-20", "Juin-août 2028", "Simulations vocales ; décision brevet", "Recherche d'antériorité"],
        ["24", "Déc. 2028", f"{n(clients(24))} clients, MRR {n(R['mrr_end'][1])} MAD", "Tableau de bord"],
        ["34", "Oct. 2029", "Premier mois bénéficiaire", "Comptes mensuels"],
    ], num_cols=(0,), cls="small", widths=["9%", "15%", "44%", "32%"]))
    d.add("""
<h3>Limites assumées</h3>
<ul>
<li>Les entretiens clients ne sont pas encore réalisés : la désirabilité repose sur des données de menace, pas sur des déclarations de clients. Le protocole est prêt (annexe A).</li>
<li>Les hypothèses commerciales (acquisition, attrition, part du canal) ne sont pas encore observées ; le plan doit être recalé après le pilote.</li>
<li>Plusieurs coûts proviennent de sources secondaires (taux de charges patronales, taxe de marque OMPIC, plafond Tech Start) et doivent être confirmés auprès des organismes.</li>
<li>L'étude DMARC porte sur de grandes organisations ; une mesure sur un échantillon de domaines de PME est prévue pendant le pilote.</li>
<li>Le tarif de WhatsApp Business pour le Maroc n'a pas été vérifié ; il est couvert par l'enveloppe de coût variable.</li>
</ul>""")

    # ============================================================ ANNEXES
    d.add(d.h2("A", "Annexe A · Guide d'entretien client", kicker="Annexes · A"))
    d.add("""
<p class="lead">Méthode inspirée de The Mom Test : parler de faits passés, jamais de la solution avant la fin. Durée : 20 minutes. Langue : celle de l'interviewé (darija, français ou arabe). Consentement oral demandé avant toute prise de notes ; aucune donnée nominative conservée.</p>
<div class="cols">
<h4>Ouverture, 2 minutes</h4>
<ol><li>Pouvez-vous décrire votre activité et le nombre de personnes qui utilisent un téléphone ou un ordinateur pour le travail ?</li></ol>
<h4>Faits passés, 10 minutes</h4>
<ol start="2">
<li>Racontez-moi la dernière fois que vous ou un salarié avez reçu un message bizarre (SMS, WhatsApp, e-mail, appel). Que disait-il ? Qu'avez-vous fait ?</li>
<li>Est-ce déjà arrivé qu'un salarié clique, réponde ou paie ? Qu'est-ce que cela a coûté (temps, argent, clients) ?</li>
<li>Qui s'occupe aujourd'hui de l'informatique et de la sécurité ? Combien cela vous coûte-t-il par mois ?</li>
<li>Avez-vous déjà cherché une solution ? Laquelle ? Pourquoi ne l'avez-vous pas gardée ?</li>
<li>Qui vous conseille sur ces sujets (comptable, fournisseur, assureur, proche) ?</li>
</ol>
<h4>Priorités, 4 minutes</h4>
<ol start="7">
<li>Parmi vos soucis du moment, où placez-vous les arnaques et le piratage ?</li>
<li>Vos salariés utilisent-ils WhatsApp pour le travail ? Sur leur téléphone personnel ?</li>
</ol>
<h4>Clôture, 4 minutes</h4>
<ol start="9">
<li>Démonstration du scan sur le domaine de l'entreprise, avec son accord.</li>
<li>Seriez-vous d'accord pour tester DARQA gratuitement pendant 8 semaines avec vos salariés ? (engagement mesurable : date, nombre de salariés)</li>
<li>Qui d'autre devrais-je rencontrer ?</li>
</ol>
</div>
<div class="note"><span class="cap">À éviter</span>« Est-ce que vous achèteriez... ? », « Combien paieriez-vous... ? » avant la démonstration, et toute présentation de la solution avant la question 9 : ces questions produisent des réponses polies, pas des faits.</div>
<h3>Cibles des 10 entretiens avant le 13 décembre</h3>""")
    d.add(table(["Profil", "Nombre", "Canal de recrutement", "Responsable"], [
        ["Dirigeants de TPE (1 à 10 personnes) de secteurs de vague 1", "4", "Réseau personnel, commerces de quartier, LinkedIn", "Membres D et A"],
        ["Fiduciaires ou experts-comptables", "3", "Annuaire professionnel, recommandations", "Membres D et A"],
        ["Responsable informatique d'une PME de 20 à 100 personnes", "1", "Anciens stages, LinkedIn", "Membre B"],
        ["Assureur ou courtier proposant une garantie cyber", "1", "Agences de quartier", "Membre C"],
        ["Représentant d'une association professionnelle (APEBI, CGEM régionale)", "1", "Événements, courriel", "Membre A"],
    ], num_cols=(1,), cls="small", widths=["46%", "10%", "28%", "16%"]))

    d.add(d.h2("B", "Annexe B · Grille de suivi des entretiens", kicker="Annexes · B"))
    d.add("""<p>Une ligne par entretien, remplie le jour même. Les verbatims sont paraphrasés et anonymisés. Le tableau est vide à la date de ce dossier : aucun entretien n'a été inventé.</p>""")
    d.add(table(["#", "Date", "Profil", "Secteur", "Taille", "Incident vécu (H1)", "Coût de l'incident", "Solution actuelle", "Prescripteur cité", "Accepte le pilote", "Suivant recommandé"],
                [[str(i)] + [""] * 10 for i in range(1, 11)], cls="small", widths=["4%", "8%", "10%", "9%", "7%", "13%", "10%", "11%", "10%", "8%", "10%"]))
    d.add("""<p class="small">Lecture : H1 est validée si au moins 6 lignes sur 10 décrivent un incident précis daté de moins de 12 mois. Les résultats seront ajoutés à la version 1.1 du dossier avant la soutenance s'ils sont disponibles.</p>""")

    d.add(d.h2("C", "Annexe C · Méthode de l'étude DMARC", kicker="Annexes · C"))
    d.add("""
<div class="cols">
<p><b>Objectif.</b> Mesurer si de grandes organisations marocaines empêchent l'usurpation de leur domaine dans les e-mails.</p>
<p><b>Échantillon.</b> Liste raisonnée de 78 domaines de grandes organisations marocaines (banques, assurances, télécoms, industrie, énergie, distribution, transport, santé, enseignement supérieur), dont 57 publient un enregistrement MX et constituent l'échantillon. L'échantillon n'est pas aléatoire : il décrit les grands acteurs, pas l'ensemble des entreprises.</p>
<p><b>Collecte.</b> Le 7 décembre 2026, requêtes DNS publiques par DNS-over-HTTPS (dns.google, puis cloudflare-dns.com en secours) : enregistrement TXT de _dmarc.domaine, TXT de l'apex pour SPF, MX. Aucune requête n'a été adressée aux serveurs des organisations : la mesure est entièrement passive.</p>
<p><b>Classement.</b> Politique p= de l'enregistrement DMARC : reject, quarantine, none ; absence d'enregistrement. Un domaine est dit « usurpable » s'il n'a pas de DMARC ou une politique none.</p>
<p><b>Résultats agrégés.</b> reject 15 ; quarantine 10 ; none 14 ; absent 18 ; total 57. SPF présent 54, dont 42 en mode strict (-all).</p>
<p><b>Éthique.</b> Les résultats par organisation ne sont pas publiés. Ils peuvent être communiqués à chaque organisation concernée sur demande, dans une démarche de divulgation responsable.</p>
<p><b>Reproductibilité.</b> Le script utilise le même moteur que Darqa Scan ; les agrégats sont dans donnees/etude_dmarc_agregats.csv. Une politique DNS peut changer à tout moment : la mesure vaut pour la date indiquée.</p>
</div>""")

    d.add(d.h2("D", "Annexe D · Sources", kicker="Annexes · D"))
    srcs = [
        ("Marché et écosystème marocains", [
            "OMTPME, rapport 2025 (données 2024), via Le360 : fr.le360.ma/economie/rapport-2025-de-lomtpme-un-tissu-entrepreneurial-dynamique-mais-encore-fragile-pour-les-petites_CJO6CJHO45HZNDYWKHZHJ66RCE/ ; Hespress : fr.hespress.com/457430",
            "Partech, 2025 Africa Tech Venture Capital Report : cdn-website.partechpartners.com/africa-reports/2025-africa-tech-venture-capital-report ; Le Matin, 26/01/2026 et 27/01/2025 ; Le Matin, 07/02/2022 (2021) ; Challenge.ma, 12/05/2024 (2023)",
            "UM6P Ventures, via Le Matin, 08/07/2025 : lematin.ma/economie/startups-marocaines-une-levee-record-de-94-millions-de-dollars-en-2024/289976 ; Africa: The Big Deal via Le360, 13/01/2025",
            "Digital Morocco 2030 : Hespress, fr.hespress.com/387500 ; Le Matin, 13/12/2025 (1,3 Md DH) ; maroc.ma, dispositif catalytique de soutien aux fonds startups (21/11/2025)",
            "Innov Invest : Banque mondiale, 12/10/2026, banquemondiale.org/fr/news/feature/2026/10/12/how-morocco-unlocked-private-capital-for-startup ; Finances News Hebdo, 17/09/2026 ; Tamwilcom, tamwilcom.ma/nos-solutions/fonds-innov-invest ; Le360, 08/01/2024 (Tech Start)",
            "Nouveau Modèle de Développement : Finances News Hebdo et Le Courrier de l'Atlas (08/06/2021)",
            "Startups : Zawya (Chari), Le360 (YoLa Fresh, ORA), Fortune 18/12/2024 (Nuitée), Infomediaire (Nucleon Security, Cypherleak), Le360 24/05/2024 (Defendis), IFC 10/10/2023 (CashPlus)",
        ]),
        ("Cybersécurité au Maroc", [
            "Kaspersky via EcoActu : ecoactu.ma/maroc-plus-de-64-millions-phishing-bloquees/ ; via Finances News Hebdo (S1 2025) : fnh.ma/article/actualites-marocaines/Cybersecurite-maroc--tentatives-attaque-2025",
            "Check Point, African Perspectives on Cyber Security 2025 : securitysa.com/ex/AfricanSecurityReport_2025.pdf, p. 25-26",
            "DGSSI, bilan 2025 : Le360, fr.le360.ma/societe/879-cyberattaques-dejouees-le-maroc-muscle-son-arsenal-numerique_AVEKGY54PNHDLFJ2JTNKOM7BA4/ ; H24info",
            "Fuite CNSS : CybelAngel, cybelangel.com/fr/blog/our-investigation-of-the-cnss-data-leak-flash-report/ ; INCIBE-CERT, 24/04/2025",
            "AUSIMètre 2026 : Le360, 18/07/2026 ; pénurie de compétences : TelQuel, 17/07/2026 (confiance moyenne)",
            "Loi 09-08 : texte publié par la CNDP, cndp.ma/wp-content/uploads/2023/11/Loi-09-08-Fr.pdf ; loi 05-20 : adala.justice.gov.ma",
            "Usages numériques : ANRT via Finances News Hebdo (fin 2025) ; DataReportal, Digital 2026 Morocco ; HCP, RGPH 2024 (darija, chiffres contestés)",
            "Acteurs : dataprotect.ma ; inwi.ma ; Le360, 14/10/2026 (Maroc Telecom) ; Finances News Hebdo (ISSROAD, Orange Cyberdefense) ; TelQuel (Cyber Guru Casablanca)",
        ]),
        ("International", [
            "Crunchbase News : bilans mondiaux (news.crunchbase.com/venture/global-vc-funding-slide-q4-2022/ ; /global-funding-data-analysis-ai-eoy-2023/ ; /global-funding-data-analysis-ai-eoy-2024 ; /funding-data-third-largest-year-2025/) et cybersécurité (/cybersecurity-venture-funding-2021-record/ ; /cybersecurity/big-rounds-comeback-4q-eoy-2024/ ; /venture/cybersecurity-startup-investment-up-ye-2025/)",
            "Verizon, DBIR 2025 SMB Snapshot : verizon.com/business/resources/infographics/2025-dbir-smb-snapshot.pdf ; DBIR 2026 Executive Summary",
            "IBM, Cost of a Data Breach 2026 : newsroom.ibm.com, communiqué du 29/07/2026",
            "Gartner, dépenses de sécurité, communiqué du 29/07/2025 ; IA agentique, communiqué du 25/06/2025",
            "CB Insights, raisons d'échec : édition 2021 (PDF) ; édition 2026 via Crowdfund Insider, 13/03/2026",
            "Menlo Ventures, State of Generative AI in the Enterprise, 09/12/2025 ; ICONIQ, State of AI 2026 ; Bessemer, The future of AI is vertical, 03/09/2024 ; Lenny's Newsletter, 01/08/2023 ; OpenView via TechCrunch, 02/02/2023",
            "Canalys via Channel Insider, 26/05/2026 ; N-able et Canalys via SecurityBrief, 06/03/2025",
            "KnowBe4, communiqué de rachat et page tarifaire (mai 2026) ; TechCrunch et SecurityWeek (Adaptive, Riot, Cyber Guru, Guardz) ; Huntress, communiqué du 18/06/2024",
        ]),
        ("Secteurs, coûts et change", [
            "Bank Al-Maghrib via Finances News Hebdo, 24/07/2025 (comptes de paiement) ; Hespress, 29/11/2026 (barrages) ; Hespress, 20/11/2024 (médecins ruraux) ; Hespress, 26/08/2026 (décrochage) ; Hespress (exportations 2025)",
            "Bank Al-Maghrib, cours de référence du 07/12/2026 : bkam.ma ; page tarifaire publique du fournisseur d'API d'IA retenu (07/12/2026) ; KnowBe4 : knowbe4.com/pricing-security-awareness-training",
            "OMPIC, tarifs : ompic.ma/fr/marques/tarifs ; guide LesMRE (tarif de marque, non confirmé) ; OMPI, barème PCT 2026",
        ]),
    ]
    for title, items in srcs:
        d.add(f"<h4>{title}</h4><ol class='refs'>" + "".join(f"<li class='src'>{esc(s)}</li>" for s in items) + "</ol>")
    d.add('<p class="small">Toutes les pages ont été consultées le 7 décembre 2026. Les bases de faits complètes, avec citation courte et niveau de confiance pour chaque chiffre, sont conservées par l\'équipe et disponibles sur demande.</p>')

    d.add(d.h2("E", "Annexe E · Glossaire", kicker="Annexes · E"))
    d.add(table(["Terme", "Définition"], [
        ["ARR, MRR", "Revenu récurrent annuel, mensuel"],
        ["BMC", "Business Model Canvas : modèle d'affaires en neuf blocs"],
        ["CAC, LTV", "Coût d'acquisition d'un client ; valeur d'un client sur sa durée de vie"],
        ["CNDP", "Commission nationale de contrôle de la protection des données à caractère personnel"],
        ["DGSSI", "Direction générale de la sécurité des systèmes d'information"],
        ["DMARC", "Protocole qui indique aux serveurs de messagerie comment traiter un e-mail usurpant un domaine"],
        ["DNS-over-HTTPS", "Requête DNS transportée en HTTPS"],
        ["Freemium, PLG", "Offre gratuite d'entrée ; croissance tirée par le produit"],
        ["Hameçonnage (phishing), vishing, smishing", "Fraude par message, par appel vocal, par SMS"],
        ["MSSP, MSP", "Prestataire de services de sécurité managés ; prestataire informatique managé"],
        ["MVP", "Produit minimum viable : expérience minimale pour tester une hypothèse"],
        ["SPF", "Liste des serveurs autorisés à envoyer des e-mails pour un domaine"],
        ["STRIDE", "Méthode d'analyse des menaces : usurpation, altération, répudiation, divulgation, déni de service, élévation de privilèges"],
        ["TRL", "Technology Readiness Level : niveau de maturité technologique de 1 à 9"],
    ], cls="small", widths=["28%", "72%"]))

    # ============================================================ COLOPHON
    d.add('<div class="section"></div><h2><span class="num">Colophon</span>Colophon</h2>')
    d.add("""<dl class="colophon">
<dt>Titre</dt><dd>DARQA · Dossier unique de l'atelier « Imaginez votre startup », version 1.0</dd>
<dt>Date</dt><dd>7 décembre 2026 ; remise le 13 décembre 2026</dd>
<dt>Auteurs</dt><dd>Équipe DARQA, Ingénierie IA et cybersécurité, 5e année ; encadrement Pr. A. ABOUHILAL</dd>
<dt>Polices</dt><dd>Georgia (titres), Segoe UI (texte), IBM Plex Mono (données, légendes)</dd>
<dt>Couleurs</dt><dd>Palette OKLCH ; un seul accent, oklch(72 % 0,18 38)</dd>
<dt>Fabrication</dt><dd>HTML et CSS imprimés par Chromium (Playwright), en-têtes et pagination par PyMuPDF ; graphiques matplotlib ; modèle financier Python recalculé dans Excel</dd>
<dt>Fichiers associés</dt><dd>02_Presentation_DARQA.pptx et .pdf · 03_Fiche_technique_DARQA.pdf · 04_Guideline_equipe_DARQA.pdf · 05_Plan_financier_DARQA.xlsx · MVP_Darqa/ · donnees/</dd>
<dt>Licence</dt><dd>Document remis dans le cadre d'un exercice pédagogique ; tous droits réservés à l'équipe, sauf le kit grand public (CC BY 4.0)</dd>
</dl>""")
    return d


if __name__ == "__main__":
    doc = build()
    pages = doc.render(OUT)
    import fitz
    print("pages", len(fitz.open(OUT)), "figures", len(doc.figs), "sections", len(doc.sections))
