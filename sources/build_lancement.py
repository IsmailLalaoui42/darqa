"""Plan de lancement et de commercialisation DARQA : 06_Plan_de_lancement_DARQA.pdf.

Chiffres d'activite : modele.compute() (meme source que le dossier et le classeur).
Chiffres de contexte : sources de l'annexe B, consultees le 8 decembre 2026.
"""
from __future__ import annotations

from build_dossier import EXTRA_CSS, UE, USD
from common import fr_num
from docs import ROOT, Doc, esc, table
from modele import H, compute

OUT = ROOT / "06_Plan_de_lancement_DARQA.pdf"
R = compute()
ROWS = R["rows"]
Y = R["years"]


def n(x, d=0):
    return fr_num(x, d)


def clients(m):
    i = m - 1
    return ROWS["cli_E"][i] + ROWS["cli_P"][i] + ROWS["cli_Pro"][i]


# ---------------------------------------------------------------- objectifs derives du modele
NEW_M_Y1 = H["new_E"][0] + H["new_P"][0] + H["new_Pro"][0]       # nouveaux clients par mois en 2027
CANAL = NEW_M_Y1 * H["part_canal"]                                  # dont via fiduciaires
DIRECT = NEW_M_Y1 - CANAL
TX_CONTACT, TX_CONV = 0.25, 0.03                                    # hypotheses du dossier (scan -> compte -> payant)
SCANS_DIRECT = DIRECT / TX_CONV / TX_CONTACT
MKT_Y1 = H["marketing"][0]
CAC_Y1 = MKT_Y1 / NEW_M_Y1
LOSS_USD = 504.28                                                   # Kaspersky via Le Matin, 28/06/2026
LOSS_MAD = LOSS_USD * USD
WA_MKT, WA_UTIL = 0.0414, 0.0230                                    # USD par message, a partir du 01/10/2026 (sources secondaires)
WA_N = 4                                                            # messages de micro-formation par salarie et par mois

CSS = EXTRA_CSS + """
.house { border-top: 1px solid var(--fg); }
.house .roof { padding: 3.2mm 0; border-bottom: 1px solid var(--line); font: 400 13pt/1.35 var(--font-display); }
.house .pillars { display: grid; grid-template-columns: repeat(4, 1fr); }
.house .pillars > div { padding: 3mm 3mm 3mm 0; border-bottom: 1px solid var(--line); font-size: 8.2pt; line-height: 1.42; }
.house .pillars > div + div { padding-left: 3.5mm; border-left: 1px solid var(--line); }
.house .pillars b { display: block; font: 400 10.5pt/1.25 var(--font-display); margin-bottom: 1.4mm; }
.house .pillars .p { display: block; margin-top: 1.6mm; font: 400 7pt/1.4 var(--font-mono); color: var(--fg-muted); }
.script { border-left: 1px solid var(--fg); padding: 1mm 0 1mm 4mm; margin: 2mm 0 4mm; font-size: 8.6pt; line-height: 1.5; }
.script .cap { display: block; margin-bottom: 1mm; }
.dj { font-style: italic; color: var(--fg-muted); }
"""

INK, MUTED, LINE, BG2, ACC = "oklch(11% 0.012 240)", "oklch(45% 0.013 240)", "oklch(88% 0.010 240)", "oklch(96% 0.008 240)", "oklch(72% 0.18 38)"


def funnel_svg() -> str:
    """Entonnoir direct pour 3 clients payants par mois, aux taux du dossier."""
    steps = [
        ("Scans gratuits du domaine", SCANS_DIRECT, "par mois"),
        ("Comptes gratuits actifs", SCANS_DIRECT * TX_CONTACT, f"{n(100 * TX_CONTACT)} % des scans"),
        ("Clients payants directs", DIRECT, f"{n(100 * TX_CONV)} % des comptes actifs"),
    ]
    w0 = 520
    rows = []
    for i, (lab, v, note) in enumerate(steps):
        w = max(w0 * v / steps[0][1], 26)
        y = 20 + i * 62
        fill = ACC if i == len(steps) - 1 else BG2
        rows.append(f'<rect x="0" y="{y}" width="{w:.1f}" height="34" fill="{fill}" stroke="{INK if i < 2 else ACC}" stroke-width="0.8"/>')
        rows.append(f'<text x="{w + 10:.1f}" y="{y + 15}" font-size="12" fill="{INK}" font-family="Georgia,serif">{n(v)} · {esc(lab)}</text>')
        rows.append(f'<text x="{w + 10:.1f}" y="{y + 30}" font-size="9" fill="{MUTED}" font-family="\'IBM Plex Mono\',monospace">{esc(note.upper())}</text>')
    return ('<svg viewBox="0 0 760 200" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block">'
            + "".join(rows) + "</svg>")


def gantt_svg() -> str:
    """Les 13 semaines du 15 decembre 2026 au 14 mars 2027."""
    lanes = [
        ("Société et financement", "A", [(1, 3), (5, 6)]),
        ("Pilotes et prescripteurs", "D", [(1, 4), (6, 13)]),
        ("Produit v0.2", "B", [(3, 8), (9, 13)]),
        ("Conformité 09-08", "C", [(2, 6)]),
        ("Contenus et notoriété", "D", [(2, 13)]),
        ("Mesure H2 à H7", "Tous", [(6, 13)]),
    ]
    x0, cw, rh = 190, 42, 30
    out = []
    for wk in range(1, 14):
        x = x0 + (wk - 1) * cw
        out.append(f'<line x1="{x}" y1="14" x2="{x}" y2="{24 + len(lanes) * rh}" stroke="{LINE}" stroke-width="0.6"/>')
        out.append(f'<text x="{x + cw / 2}" y="10" font-size="8.5" text-anchor="middle" fill="{MUTED}" font-family="\'IBM Plex Mono\',monospace">S{wk}</text>')
    for i, (lab, who, spans) in enumerate(lanes):
        y = 20 + i * rh
        out.append(f'<text x="0" y="{y + 15}" font-size="10.5" fill="{INK}" font-family="\'Segoe UI\',sans-serif">{esc(lab)}</text>')
        out.append(f'<text x="{x0 - 8}" y="{y + 15}" font-size="8.5" text-anchor="end" fill="{MUTED}" font-family="\'IBM Plex Mono\',monospace">{esc(who.upper())}</text>')
        for a, b in spans:
            fill = ACC if lab.startswith("Pilotes") else INK
            out.append(f'<rect x="{x0 + (a - 1) * cw + 2}" y="{y + 5}" width="{(b - a + 1) * cw - 4}" height="14" fill="{fill}"/>')
    h = 30 + len(lanes) * rh
    return (f'<svg viewBox="0 0 {x0 + 13 * cw + 4} {h}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block">'
            + "".join(out) + "</svg>")


def build() -> Doc:
    d = Doc("DARQA · Plan de lancement et de commercialisation", "DARQA · Plan de lancement",
            "Plan de lancement · v1.0 · 08/12/2026")
    d.add(f"<style>{CSS}</style>")

    # ============================================================ COUVERTURE
    d.add("""
<section class="cover">
  <div class="top"><span class="brand">DARQA<span>.</span></span><span>Plan de lancement et de commercialisation</span></div>
  <div>
    <p class="cap" style="margin-bottom:6mm">Maroc · TPE et PME · décembre 2026 à décembre 2027</p>
    <h1>Du pilote aux premiers clients payants.</h1>
    <div class="rule"></div>
    <p class="sub">Le contexte économique marocain, l'écosystème qui finance et prescrit, le marketing et la vente adaptés à DARQA, et les 90 premiers jours, semaine par semaine.</p>
  </div>
  <dl>
    <dt>Objet</dt><dd>Lancer DARQA après la soutenance et atteindre les objectifs de 2027 du modèle financier</dd>
    <dt>Équipe</dt><dd>Membre A, CEO et CFO · Membre B, CTO · Membre C, RSSI et PI · Membre D, CMO</dd>
    <dt>Complète</dt><dd>01_Dossier_DARQA.pdf · 05_Plan_financier_DARQA.xlsx · MVP_Darqa/</dd>
    <dt>Version</dt><dd>1.0 du 8 décembre 2026 · sources consultées le 8 décembre 2026</dd>
  </dl>
</section>""")
    d.add('<div class="section"></div><h2><span class="num">Sommaire</span>Sommaire</h2>{{TOC}}')
    d.add('<div class="section"></div><h2><span class="num">Figures</span>Table des figures</h2>{{TOF}}')

    # ============================================================ 00 SYNTHESE
    d.add(d.h2("00", "Synthèse", kicker="00 · Synthèse"))
    d.add(f"""
<p class="lead">DARQA dispose d'un MVP qui fonctionne, d'un modèle financier et d'un dossier. Il lui manque des clients. Ce plan dit qui démarcher, avec quel message, par quel canal, à quel coût et dans quel ordre, pour passer de cinq PME pilotes en janvier 2027 à {n(clients(12))} clients payants en décembre 2027.</p>
<div class="kpis k4">
<div class="kpi"><div class="v">5</div><div class="l">PME pilotes signées avant le 12 janvier 2027, par trois fiduciaires.</div></div>
<div class="kpi"><div class="v">{n(NEW_M_Y1)}</div><div class="l">nouveaux clients par mois à partir d'avril 2027 : {n(CANAL)} par les fiduciaires, {n(DIRECT)} en direct.</div></div>
<div class="kpi"><div class="v">{n(clients(12))}</div><div class="l">clients actifs en décembre 2027, après attrition.</div></div>
<div class="kpi"><div class="v acc">{n(ROWS['ca'][11])}</div><div class="l">MAD HT de revenu mensuel récurrent visé en décembre 2027.</div></div>
</div>
<div class="cols">
<p><b>Le contexte aide, sans rien garantir.</b> Bank Al-Maghrib prévoit 4,4 % de croissance en 2026 puis 2,9 % en 2027, avec une inflation de 0,7 % puis 1,5 % ; les défaillances d'entreprises ont reculé de 3,3 % en 2025 mais restent à 15 307. Les dirigeants de TPE surveilleront leurs dépenses : l'offre doit être mensuelle, sans engagement, et son retour sur investissement doit tenir en une phrase.</p>
<p><b>Ce retour tient en une phrase.</b> Selon Kaspersky, une victime d'arnaque par messagerie au Maroc perd en moyenne {n(LOSS_USD, 2)} $, soit environ {n(round(LOSS_MAD, -2))} MAD au cours du 07/12/2026 : {n(LOSS_MAD / H['prix_E'])} mois d'offre Essentiel. Une seule arnaque évitée paie deux ans d'abonnement.</p>
<p><b>Trois canaux, dans cet ordre.</b> Les fiduciaires d'abord : elles connaissent les TPE, gèrent leurs virements et touchent 20 % du chiffre d'affaires apporté. Le scan gratuit ensuite, qui transforme une inquiétude en rapport chiffré. Les assureurs enfin, qui lancent leurs contrats cyber et ont intérêt à des assurés formés.</p>
<p><b>Un budget serré, piloté chaque semaine.</b> Le modèle prévoit {n(MKT_Y1)} MAD de marketing par mois en 2027, soit {n(CAC_Y1)} MAD par client acquis. Chaque dépense est rattachée à un indicateur ; un canal qui ne produit pas de rendez-vous en quatre semaines perd son budget.</p>
</div>
<div class="pull"><div class="big">Aucun plan ne garantit <em>100 %</em> de réussite.</div><p>Celui-ci transforme chaque hypothèse du dossier en un chiffre mesuré chaque lundi, et dit d'avance ce que l'équipe fera si le chiffre manque : c'est la meilleure protection contre l'échec silencieux.</p></div>
""")

    # ============================================================ PARTIE I : CONTEXTE
    d.add(d.h2("01", "L'économie marocaine en 2026 : ce qui compte pour DARQA", kicker="Partie I · Contexte · 01"))
    d.add(table(["Indicateur", "Valeur", "Source et date", "Conséquence pour DARQA"], [
        ["Croissance du PIB", "4,4 % en 2026 ; 2,9 % en 2027", "Bank Al-Maghrib, conseil du 22/09/2026", "Ralentissement en 2027 : vendre une économie, pas une dépense"],
        ["Croissance du PIB (HCP)", "4,8 % en 2026 ; 3 % en 2027", "HCP, budget économique exploratoire 2027", "Les deux institutions convergent sur un ralentissement"],
        ["Activités non agricoles", "3 % en 2026, après 3,9 % en 2025", "HCP, même publication", "Les services et le commerce, nos cibles, ralentissent"],
        ["Inflation", "0,7 % en 2026 ; 1,5 % en 2027", "Bank Al-Maghrib, 22/09/2026", "Prix stables : pas de pression à la baisse ni de hausse justifiable"],
        ["Taux directeur", "2,25 %, inchangé", "Bank Al-Maghrib, 22/09/2026", "Crédit stable ; le seed reste plus accessible qu'en 2023"],
        ["Défaillances d'entreprises", "15 307 en 2025, en baisse de 3,3 %", "Inforisk, via Finances News Hebdo", "Les TPE restent fragiles : une fraude peut être fatale"],
        ["Cause des défaillances", "Environ 40 % liées aux impayés", "Inforisk, via Finances News Hebdo", "La trésorerie est le premier souci du dirigeant"],
        ["Impôt sur les sociétés", "20 % sous 100 M MAD de bénéfice", "DGI, circulaire n° 737 (loi de finances 2026)", "Taux applicable à DARQA ; TVA facturée en sus des prix HT"],
    ], cls="small", widths=["19%", "22%", "25%", "34%"]))
    d.add("""
<div class="cols">
<p>La croissance de 2026 tient surtout à l'agriculture, dont la valeur ajoutée progresserait de 19,1 % selon le HCP ; les activités non agricoles ralentissent. Les deux institutions annoncent un ralentissement net en 2027. Pour une TPE de commerce ou de services, cela signifie des marges sous pression et une attention accrue à chaque dépense récurrente.</p>
<p>Le recul des défaillances en 2025 est le premier hors période Covid depuis une dizaine d'années, selon Inforisk, mais le niveau reste élevé. Quand 40 % des défaillances viennent des impayés, un virement détourné par un faux RIB ou un faux fournisseur frappe exactement là où l'entreprise est la plus fragile : la trésorerie.</p>
</div>
<h3>Ce que le contexte impose au discours commercial</h3>
<ul>
<li><b>Parler en mois d'abonnement, pas en risque abstrait.</b> Une arnaque coûte en moyenne l'équivalent de deux ans d'offre Essentiel (chapitre 02).</li>
<li><b>Rester mensuel et sans engagement.</b> Dans un ralentissement, un dirigeant de TPE refuse un contrat annuel pour un service qu'il n'a jamais utilisé.</li>
<li><b>Garder les prix du dossier.</b> Avec une inflation sous 2 %, aucune remise de lancement n'est nécessaire pour paraître accessible ; le levier est la garantie de prix (chapitre 05).</li>
</ul>""")

    d.add(d.h2("02", "Usages numériques et menace : où sont les clients, ce qui les touche", kicker="Partie I · Contexte · 02"))
    d.add(f"""
<div class="kpis k4">
<div class="kpi"><div class="v">35,8 M</div><div class="l">internautes fin 2026, soit 92,3 % de la population (DataReportal, Digital 2027).</div></div>
<div class="kpi"><div class="v">21,8 M</div><div class="l">personnes joignables par la publicité Facebook ; 16,2 M sur Instagram.</div></div>
<div class="kpi"><div class="v acc">{n(LOSS_USD, 2)} $</div><div class="l">perte moyenne d'une victime d'arnaque par messagerie (Kaspersky, juin 2026).</div></div>
<div class="kpi"><div class="v">54 %</div><div class="l">des arnaques recensées sont des faux investissements ; 45,6 % des usurpations de marque.</div></div>
</div>
<div class="cols">
<p>Presque toute la population est en ligne : la question n'est plus l'accès mais l'attention. Les réseaux sociaux comptent 22,9 millions d'identités en octobre 2026, avec la réserve, rappelée par DataReportal, que ces identités ne sont pas toutes des personnes uniques. Facebook et Instagram touchent les gérants de TPE là où ils passent leur temps ; LinkedIn reste le canal des fiduciaires, des courtiers et des cadres de PME.</p>
<p>L'enquête Kaspersky publiée par Le Matin le 28 juin 2026 décrit une fraude rapide et coûteuse : près de la moitié des fraudes signalées aboutissent en moins de 30 minutes, environ 8 % des victimes perdent plus de 1 350 $, et seules 18,4 % portent plainte, 16,8 % contactent leur banque. Les trois scénarios dominants sont l'investissement frauduleux (54 %), l'usurpation de marque (45,6 %) et la fausse livraison (31,6 %).</p>
</div>
<h3>Conséquences pour le produit et le message</h3>
{table(["Constat", "Réponse de DARQA", "Où elle se voit"], [
    ["La fraude aboutit en moins de 30 minutes", "Avis immédiat sur un message suspect, avant de cliquer ou de payer", "Coach, démonstration en rendez-vous"],
    ["L'usurpation de marque touche près d'une arnaque sur deux", "Audit DMARC du domaine : l'entreprise empêche qu'on écrive en son nom", "Scan gratuit, rapport de 3 correctifs"],
    ["Faux colis et faux paiements dominent le commerce", "Micro-formations ciblées sur les scénarios du secteur, en darija", "WhatsApp, 10 minutes par mois"],
    ["Les victimes signalent peu", "Procédure « que faire en 15 minutes » remise au dirigeant", "Kit de bienvenue, rapport mensuel"],
], cls="small", widths=["30%", "44%", "26%"])}
<p class="small muted">Les chiffres Kaspersky viennent d'une enquête déclarative et d'un article de presse ; un autre média donne un montant différent que nous n'avons pas pu vérifier, d'où le choix du chiffre publié par Le Matin.</p>""")

    d.add(d.h2("03", "Écosystème : qui finance, qui prescrit, qui encadre", kicker="Partie I · Contexte · 03"))
    d.add(d.h3("Financement public et programmes d'accompagnement", toc=True))
    d.add(table(["Dispositif", "Ce qu'il apporte", "Dernière édition observée", "Action DARQA"], [
        ["StartUp Maroc 2030", "Incubation, aide Tech Start (Innov Invest, Tamwilcom) jusqu'à 400 000 DH, accompagnement à la mise sur le marché", "2e édition, candidatures jusqu'au 19/04/2026", "Préparer le dossier en janvier ; candidater à la prochaine édition"],
        ["TechnoVentures (Technopark)", "Incubation de 7 mois pour 20 startups au-delà de la preuve de concept", "Appel du 16/06 au 16/07/2026", "Candidater à l'édition 2027 avec les résultats du pilote"],
        ["Morocco 300 (GITEX Africa)", "300 startups exposées, mentorat, rendez-vous B2B, investisseurs", "Édition 2026 : plus de 930 candidatures", "Candidater pour GITEX Africa 2027 (26-28 avril, dates à confirmer)"],
        ["Fonds Innov Invest", "Tech Start, Innov Risk (avance remboursable)", "Voir dossier, partie L4", "Plan financier : 200 000 MAD retenus, hypothèse prudente"],
        ["DirectEntreprise", "Création de société en ligne ; délai moyen annoncé de trois jours", "Plus de 50 300 sociétés créées depuis mars 2025", "Créer la SARL en semaine 1"],
    ], cls="small", widths=["18%", "33%", "22%", "27%"]))
    d.add("""<p class="small muted">Le plafond de Tech Start varie selon les sources (200 000 ou 400 000 DH) ; le modèle financier garde 200 000 MAD. Les avantages exacts du label startup prévu par Maroc Digital 2030 ne sont pas publiés sous une forme officielle que nous ayons trouvée : ils ne sont pas comptés dans le plan.</p>""")
    d.add(d.h3("Prescripteurs et organisations professionnelles", toc=True))
    d.add(table(["Organisation", "Fait vérifié", "Rôle pour DARQA"], [
        ["Ordre des experts-comptables", "887 experts-comptables inscrits au 30/03/2026, exerçant dans 609 personnes morales (Médias24)", "Segment de tête des prescripteurs ; congrès annuel de l'Ordre"],
        ["Comptables agréés et fiduciaires", "Effectif non trouvé dans nos sources", "Gros du réseau qui tient la comptabilité des TPE ; à recenser par ville"],
        ["Assureurs", "AXA Maroc, Wafa Assurance, AtlantaSanad et Allianz sont cités pour des contrats cyber par un comparateur en ligne ; non confirmé par les assureurs", "Partenaires de prévention : DARQA réduit le risque assuré"],
        ["CGEM, APEBI", "Organisations patronale et du numérique", "Événements, crédibilité, accès aux PME membres"],
        ["Technopark, incubateurs", "Programmes ci-dessus", "Hébergement, mentorat, premiers clients startups"],
    ], cls="small", widths=["24%", "44%", "32%"]))
    d.add("""
<div class="cols">
<p>Les experts-comptables inscrits à l'Ordre sont peu nombreux et concentrés sur l'audit et la certification ; la tenue de la comptabilité des TPE passe aussi par les comptables agréés et des cabinets de toutes tailles. La cible commerciale est donc la <b>fiduciaire de quartier</b> qui suit des dizaines de TPE, pas seulement les grands cabinets.</p>
<p>En avril 2025, la ministre de l'Économie et des Finances annonçait qu'une offre d'assurance contre les risques cyber était en cours de développement (TelQuel). Si les contrats cités en 2026 se confirment, les assureurs auront besoin de prévention chez leurs assurés : c'est l'ouverture pour un partenariat, à vérifier en rendez-vous.</p>
</div>""")

    # ============================================================ PARTIE II : MARKETING
    d.add(d.h2("04", "Cibles et positionnement", kicker="Partie II · Marketing · 04"))
    d.add(d.h3("Trois profils à convaincre", toc=True))
    d.add(table(["Profil", "Ce qui l'inquiète", "Ce qu'il veut entendre", "Où le trouver", "Rôle"], [
        ["Dirigeant de TPE (commerce, e-commerce, agence, cabinet), 1 à 10 postes", "Un virement détourné, un compte WhatsApp volé, une fuite de fichiers clients", "« Vous saurez en une minute si votre nom peut être usurpé ; vos salariés apprendront à reconnaître une arnaque, en darija »", "Facebook, Instagram, WhatsApp, sa fiduciaire", "Acheteur"],
        ["Gérant de fiduciaire, comptable agréé", "Les fraudes de ses clients retombent sur son cabinet (faux RIB, faux ordre)", "« Un service de plus pour vos clients, 20 % du chiffre d'affaires, sans travail de support »", "LinkedIn, congrès de l'Ordre, bouche-à-oreille", "Prescripteur"],
        ["Assureur ou courtier avec une offre cyber", "Le coût des sinistres sur les petites entreprises", "« Des assurés formés et un domaine protégé, mesurés chaque mois »", "LinkedIn, rendez-vous directs", "Partenaire"],
    ], cls="small", widths=["20%", "21%", "27%", "18%", "14%"]))
    d.add(d.h3("Positionnement et maison des messages", toc=True))
    house = f"""<div class="house">
<div class="roof">Une arnaque évitée paie deux ans de DARQA. Votre équipe apprend à les reconnaître, en darija, sur WhatsApp, sans installation.</div>
<div class="pillars">
<div><b>La menace est quotidienne</b>Près de la moitié des fraudes aboutissent en moins de 30 minutes. Le réflexe doit précéder le clic.<span class="p">Kaspersky via Le Matin, 28/06/2026</span></div>
<div><b>Votre nom peut servir contre vous</b>Sur 57 grandes organisations marocaines étudiées, 56,1 % restent usurpables par e-mail.<span class="p">Étude DMARC DARQA, décembre 2026</span></div>
<div><b>Fait pour une TPE</b>Darija et français, WhatsApp, 10 minutes par mois, 199 MAD HT, sans informaticien.<span class="p">Offre Essentiel</span></div>
<div><b>Vérifiable avant de payer</b>Le scan gratuit donne une note sur 100 et trois correctifs. Vous jugez sur pièce.<span class="p">MVP fonctionnel, 10 tests automatisés</span></div>
</div></div>"""
    d.add(d.figure("house", "Maison des messages : la promesse, quatre piliers et leur preuve", house, "Équipe DARQA"))
    d.add("""<p>La promesse ne dit pas « sécurité » ni « cybersécurité » : ces mots évoquent un coût et un informaticien. Elle parle d'argent perdu et de réflexes. Chaque pilier porte une preuve publiable ; aucune affirmation n'est faite sans elle.</p>""")
    d.add(d.h3("Face aux alternatives", toc=True))
    d.add(table(["Le prospect dit", "Réponse"], [
        ["« Je ne suis pas une cible, je suis trop petit. »", "Les arnaques par messagerie visent tout le monde, et les TPE n'ont pas de service informatique pour les arrêter. Faites le scan : vous verrez si votre nom peut être usurpé."],
        ["« Mon informaticien s'en occupe. »", "Il protège les machines. DARQA forme les personnes, qui reçoivent les SMS et les appels. Les deux se complètent."],
        ["« KnowBe4 existe déjà. »", "Prix comparable par utilisateur, mais en anglais ou en français, par e-mail, pour de grandes entreprises. DARQA est en darija, sur WhatsApp, avec l'audit du domaine et le kit 09-08."],
        ["« C'est encore un abonnement. »", "Mensuel, sans engagement, et une seule arnaque évitée paie environ deux ans. Le prix est garanti 24 mois pour les premiers clients."],
        ["« Les avis de la DGSSI sont gratuits. »", "Ils sont utiles et nous les relayons. Ils informent ; DARQA entraîne chaque salarié et mesure ses réflexes chaque mois."],
    ], cls="small", widths=["30%", "70%"]))

    d.add(d.h2("05", "Offre de lancement et canaux", new_page=False, kicker="Partie II · Marketing · 05"))
    d.add(d.h3("L'offre de lancement, sans remise", toc=True))
    d.add(f"""
<div class="cols">
<p><b>Pilote gratuit de trois mois</b> pour cinq PME en janvier-mars 2027, contre un engagement écrit : un entretien de 30 minutes au début et à la fin, l'accès aux indicateurs de réflexe, et l'autorisation de citer le résultat sans nom si elles le souhaitent.</p>
<p><b>Membres fondateurs</b> pour les clients signés d'avril à juin 2027 : prix du dossier garanti 24 mois ({n(H['prix_E'])} MAD HT par mois pour Essentiel, {n(H['prix_P'])} MAD par utilisateur pour PME), mise en service offerte, ligne WhatsApp directe avec l'équipe. Aucune remise : le modèle financier reste exact.</p>
<p><b>Fiduciaires partenaires</b> : 20 % du chiffre d'affaires apporté, pendant toute la durée du contrat client, comme dans le modèle. Kit de vente, webinaire mensuel, rapport trimestriel des clients apportés.</p>
<p><b>Assureurs</b> : DARQA en service de prévention inclus ou remisé dans le contrat cyber ; conditions à négocier, non comptées dans le modèle.</p>
</div>""")
    d.add(d.h3("Canaux, effort et budget de 2027", toc=True))
    d.add(table(["Canal", "Pourquoi", "Format", "Effort", "Budget mensuel (MAD)", "Indicateur"], [
        ["Fiduciaires", "Accès direct aux TPE, confiance déjà établie", "Rendez-vous, kit, webinaire", "Élevé", "1 000 (kits, déplacements)", "Fiduciaires actives ; clients apportés"],
        ["Scan gratuit (produit)", "Transforme l'inquiétude en rapport chiffré", "Page d'accueil, rapport, relances", "Moyen", "0 (déjà construit)", "Scans ; comptes créés"],
        ["LinkedIn", "Fiduciaires, courtiers, cadres de PME", "2 publications par semaine, sponsorisation ciblée", "Moyen", "1 200", "Rendez-vous obtenus"],
        ["Facebook et Instagram", "Gérants de TPE, en darija", "Vidéos courtes « arnaque du mois », reciblage des visiteurs", "Moyen", "800", "Coût par scan"],
        ["Contenus et outils", "Matière de tous les canaux", "Visuels, vidéos, emailing, CRM", "Moyen", "1 000", "Contenus publiés"],
        ["Assureurs", "Partenariat de prévention", "Rendez-vous de direction", "Élevé", "0", "Accords signés"],
    ], cls="small", widths=["15%", "22%", "21%", "8%", "15%", "19%"]))
    d.add(f"""<p class="small">Total : {n(MKT_Y1)} MAD par mois, soit le budget marketing de 2027 du modèle. Répartition proposée, à réallouer chaque mois selon le coût par rendez-vous et par client. Les événements de 2027 (congrès de l'Ordre, GITEX Africa) sont financés sur cette enveloppe ou par les programmes d'accompagnement.</p>""")
    wa_title = d.h3("Coût réel de WhatsApp : la limite du dossier précisée", toc=True)
    wa_m = WA_N * WA_MKT * USD
    wa_u = WA_N * WA_UTIL * USD
    d.add(f"""<div class="keep">{wa_title}
<div class="cols">
<p>Le dossier signalait que le tarif de WhatsApp Business pour le Maroc n'était pas vérifié. Plusieurs prestataires publient la grille de Meta applicable au Maroc à partir du 1er octobre 2026 : {n(WA_MKT, 4)} $ par message marketing et {n(WA_UTIL, 4)} $ par message utilitaire, avec 1 000 messages de service gratuits par mois et par numéro.</p>
<p>À {WA_N} messages de micro-formation par salarié et par mois, le coût est de {n(wa_u, 2)} MAD s'ils sont facturés comme utilitaires, et de {n(wa_m, 2)} MAD s'ils le sont comme marketing (1 $ = {n(USD, 4)} MAD). Dans les deux cas, il reste sous l'enveloppe de {n(H['cout_poste'], 1)} MAD par poste du modèle. La grille doit être confirmée sur la page officielle de Meta avant le lancement.</p>
</div></div>""")

    d.add(d.h2("06", "Contenus et conformité de la prospection", new_page=False, kicker="Partie II · Marketing · 06"))
    d.add(d.h3("La règle : pas de message commercial sans consentement", toc=True))
    d.add("""
<div class="box"><p style="margin:0">La loi 09-08 (article 10) interdit la prospection directe sans le consentement préalable de la personne ; la CNDP rappelle que le traitement doit aussi être déclaré avant sa mise en œuvre. L'article 59 punit le manquement d'une amende de 20 000 à 200 000 DH et d'une peine d'emprisonnement de trois mois à un an, ou de l'une des deux. DARQA, qui vend la conformité, ne peut pas se permettre l'inverse.</p></div>
<ul>
<li><b>E-mail, SMS, WhatsApp</b> : uniquement aux personnes qui ont coché une case non pré-remplie lors du scan ou d'un événement. Lien de désinscription dans chaque message.</li>
<li><b>LinkedIn et téléphone</b> : prise de contact individuelle et personnalisée, sans automate ; aucune liste achetée.</li>
<li><b>Fiduciaires</b> : elles présentent DARQA à leurs clients ; DARQA ne reçoit les coordonnées qu'avec l'accord du client.</li>
<li><b>Déclaration CNDP</b> du fichier de prospects en semaine 3, avec celle de la plateforme.</li>
</ul>
<p class="small muted">La fiche de la CNDP sur la prospection prévoit des cas où le consentement préalable n'est pas exigé ; nous n'avons pas pu lire ces conditions dans le texte, et le plan s'en tient donc à la règle stricte.</p>""")
    d.add(d.h3("Calendrier éditorial des 12 premières semaines", toc=True))
    d.add(table(["Semaines", "Thème", "LinkedIn (FR)", "Facebook, Instagram (darija et FR)", "E-mail aux inscrits"], [
        ["1-2", "Lancement du scan", "Annonce de DARQA ; l'étude DMARC en 3 chiffres", "« Wach domaine dyalek y9der ytsre9 ? » vidéo de 30 s", "Bienvenue et rapport de scan"],
        ["3-4", "Faux RIB et faux fournisseur", "Cas type expliqué à une fiduciaire", "Mise en scène d'un faux changement de RIB", "Les 3 correctifs du domaine"],
        ["5-6", "Faux colis, faux paiement", "Ce que les commerçants en ligne doivent vérifier", "« Colis bloqué ? Tsenna 30 secondes 9bel ma tkliki »", "Essayer le coach sur un vrai message"],
        ["7-8", "Usurpation d'institution", "DGI, CNSS, banque : les signaux communs", "Quiz : vrai ou faux message de la CNSS", "Témoignage anonyme d'un pilote"],
        ["9-10", "Faux investissements", "Pourquoi 54 % des arnaques passent par là", "Vidéo : « rbe7 sari3 » = alerte", "Invitation au webinaire fiduciaires"],
        ["11-12", "Résultats du pilote", "Ce que 5 PME ont appris en 3 mois", "Avant/après : les réflexes mesurés", "Offre membres fondateurs"],
    ], cls="small", widths=["9%", "17%", "26%", "28%", "20%"]))
    d.add('<p class="small">Cadence : deux publications LinkedIn et trois publications Facebook ou Instagram par semaine ; 20 % des créneaux laissés libres pour l\'arnaque du moment, relevée dans les alertes publiques. Chaque contenu renvoie vers le scan gratuit.</p>')
    d.add(d.h3("Séquence e-mail après un scan", toc=True))
    d.add(table(["N°", "Délai", "Objet proposé", "But", "Appel à l'action"], [
        ["1", "Immédiat", "Votre note DARQA : {note}/100", "Remettre le rapport et les 3 correctifs", "Voir le rapport"],
        ["2", "J+2", "Le correctif qui prend 10 minutes", "Faire appliquer le premier correctif DMARC ou SPF", "Guide pas à pas"],
        ["3", "J+5", "Ce message, vous l'auriez ouvert ?", "Faire essayer le coach sur un exemple réel", "Tester un message"],
        ["4", "J+9", "Combien coûte une arnaque à une TPE", "Le calcul : environ deux ans d'abonnement", "Découvrir l'offre Essentiel"],
        ["5", "J+14", "On refait le scan ensemble ?", "Proposer 15 minutes d'appel, mesurer le progrès", "Réserver un créneau"],
    ], cls="small", widths=["5%", "10%", "33%", "32%", "20%"]))
    d.add('<p class="small">Sortie de la séquence dès qu\'un compte payant est ouvert ou qu\'un rendez-vous est pris. Objectifs de départ, à recaler après un mois : 25 à 30 % d\'ouverture, 3 à 7 % de clics, 2 à 5 % de conversion sur la séquence (repères usuels d\'une séquence de nurturing).</p>')

    # ============================================================ PARTIE III : VENTE ET EXECUTION
    d.add(d.h2("07", "Vente : de l'objectif au nombre de rendez-vous", kicker="Partie III · Exécution · 07"))
    d.add(d.figure("funnel", f"Entonnoir direct nécessaire pour {n(DIRECT)} clients payants par mois, aux taux de conversion du dossier", funnel_svg(),
                   "Modèle DARQA ; taux de 25 % et 3 % repris du dossier, à mesurer"))
    d.add(f"""
<div class="cols">
<p><b>Direct.</b> Le modèle demande {n(NEW_M_Y1)} nouveaux clients par mois en 2027, dont la moitié en direct, soit {n(DIRECT)}. Aux taux du dossier ({n(100 * TX_CONTACT)} % des scans deviennent des comptes actifs, {n(100 * TX_CONV)} % de ces comptes deviennent payants), il faut environ {n(SCANS_DIRECT)} scans par mois ({d.ref("funnel")}). C'est l'objectif des contenus et de la publicité.</p>
<p><b>Fiduciaires.</b> L'autre moitié, {n(CANAL)} clients par mois, vient du canal. Règle de pilotage, à vérifier pendant le pilote : si une fiduciaire active apporte un client par trimestre, il faut {n(CANAL * 3)} fiduciaires actives. Pour en activer {n(CANAL * 3)}, compter trois fois plus de premiers rendez-vous, soit une trentaine sur le premier semestre.</p>
</div>""")
    d.add(table(["Étape du pipeline", "Définition", "Par semaine, dès avril 2027"], [
        ["Contact", "Fiduciaire ou dirigeant joint personnellement", "15 contacts"],
        ["Rendez-vous", "Démonstration de 20 minutes réalisée (scan en direct)", "5 rendez-vous"],
        ["Essai", "Compte créé, premier module envoyé aux salariés", "3 essais"],
        ["Client", "Premier mois payé", f"{n(NEW_M_Y1 / 4.33, 1)} clients"],
    ], cls="small", widths=["20%", "50%", "30%"]))
    d.add(d.h3("Script du premier rendez-vous (20 minutes)", toc=True))
    d.add("""
<div class="script"><span class="cap">1 · Faits passés (5 min), selon The Mom Test</span>« La dernière fois qu'un salarié a reçu un message suspect, que s'est-il passé ? Qui l'a vu, qu'avez-vous fait ? » On écoute ; on ne présente rien.</div>
<div class="script"><span class="cap">2 · Scan en direct (5 min)</span>On lance le scan sur le domaine de l'entreprise, avec son accord. La note et les trois correctifs s'affichent devant le dirigeant.</div>
<div class="script"><span class="cap">3 · Le coach sur son propre message (5 min)</span>« Avez-vous gardé un message douteux ? » On le colle dans le coach ; le verdict et la conduite à tenir s'affichent en français et en darija.<br><span class="dj">« Ila wslek message bhal hada, ma tkliki 3la lien, w ttasel b numero rasmi. »</span></div>
<div class="script"><span class="cap">4 · Proposition et prochaine étape (5 min)</span>Offre adaptée au nombre de postes, prix mensuel, sans engagement. Prochaine étape datée : création du compte ou second rendez-vous avec la fiduciaire.</div>""")

    d.add(d.h2("08", "Organisation et management du lancement", kicker="Partie III · Exécution · 08"))
    d.add(d.h3("Objectifs et résultats clés, premier semestre 2027", toc=True))
    d.add(table(["Objectif", "Résultat clé", "Cible", "Responsable"], [
        ["Prouver la valeur", "PME pilotes actives à la fin de mars 2027", "5 sur 5", "D"],
        ["", "Taux de signalement des simulations, fin de pilote contre début", "En hausse", "B"],
        ["Ouvrir le canal", "Fiduciaires partenaires signées au 30 juin 2027", f"{n(CANAL * 3)}", "D"],
        ["", "Rendez-vous assureurs tenus", "3", "A"],
        ["Vendre", "Clients payants au 30 juin 2027", f"{n(clients(6))}", "A"],
        ["", "Revenu mensuel récurrent en juin 2027 (MAD HT)", f"{n(ROWS['ca'][5])}", "A"],
        ["Rester conforme", "Récépissés CNDP (plateforme et prospects)", "2", "C"],
        ["Financer", "Dossier Tech Start déposé ; candidatures StartUp Maroc 2030 et GITEX 2027", "3", "A"],
    ], cls="small", widths=["18%", "52%", "14%", "16%"]))
    d.add(d.figure("gantt", "Les 13 premières semaines, du 15 décembre 2026 au 14 mars 2027, par chantier et responsable", gantt_svg(), "Équipe DARQA"))
    d.add(table(["Rituel", "Quand", "Durée", "Ce qui en sort"], [
        ["Revue des chiffres", "Lundi, 9 h", "30 min", "Tableau de bord ; un canal à renforcer, un à couper"],
        ["Revue du pipeline", "Mercredi", "30 min", "Prochaine étape datée pour chaque prospect"],
        ["Démonstration interne", "Vendredi", "20 min", "Ce que le produit fait de nouveau ; retour des pilotes"],
        ["Revue des hypothèses H1 à H7", "Toutes les deux semaines", "45 min", "Valider, invalider ou retester ; règle de pivot du dossier"],
    ], cls="small", widths=["26%", "20%", "12%", "42%"]))
    d.add(table(["Indicateur du tableau de bord", "Source", "Seuil d'alerte"], [
        ["Scans par semaine", "Journal du serveur (sans contenu des messages)", f"Moins de {n(SCANS_DIRECT / 4.33 / 2)} pendant 2 semaines"],
        ["Comptes actifs / scans", "Plateforme", f"Moins de {n(100 * TX_CONTACT / 2)} %"],
        ["Rendez-vous tenus par semaine", "CRM", "Moins de 3"],
        ["Fiduciaires actives", "CRM", "Aucune nouvelle en 4 semaines"],
        ["Clients payants, attrition mensuelle", "Facturation", f"Attrition au-dessus de {n(100 * H['churn_E'] * 2, 0)} %"],
        ["Coût marketing par client", "Comptabilité", f"Au-dessus de {n(CAC_Y1 * 1.5)} MAD"],
        ["Trésorerie", "Banque", "Écart de plus de 20 % avec le classeur"],
    ], cls="small", widths=["36%", "34%", "30%"]))

    d.add(d.h2("09", "Les 90 premiers jours, semaine par semaine", kicker="Partie III · Exécution · 09"))
    d.add(table(["Semaine", "Dates", "Actions", "Résultat attendu", "Qui"], [
        ["1", "15-21 déc. 2026", "Création de la SARL sur DirectEntreprise ; dépôt de marque ; nom de domaine et adresses", "Dossier déposé, marque déposée", "A, C"],
        ["1-2", "15-28 déc.", "Liste de 30 fiduciaires (réseau des membres, annuaires) ; 10 premiers appels", "10 rendez-vous fixés", "D"],
        ["2", "22-28 déc.", "Page d'accueil publique, case de consentement, mentions 09-08", "Scan ouvert au public", "B, C"],
        ["3", "29 déc.-4 janv. 2027", "Déclarations CNDP ; contrats de sous-traitance ; charte des simulations", "Dossiers déposés", "C"],
        ["3-4", "29 déc.-11 janv.", "Rendez-vous fiduciaires ; signature des conventions de pilote", "5 PME pilotes, 3 fiduciaires", "D"],
        ["4", "5-11 janv.", "Premières publications LinkedIn et Facebook ; séquence e-mail active", "100 scans cumulés", "D"],
        ["5-6", "12-25 janv.", "Démarrage des pilotes : entretien initial, premier module WhatsApp ; dossier Tech Start", "5 pilotes actifs ; dossier déposé", "B, D, A"],
        ["6-8", "19 janv.-8 févr.", "Intégration WhatsApp, tableau de bord, masquage des données (v0.2)", "Version 0.2 chez les pilotes", "B"],
        ["7-9", "26 janv.-1er mars", "Rendez-vous assureurs et courtiers ; webinaire fiduciaires n° 1", "3 rendez-vous ; 15 inscrits", "A, D"],
        ["9-12", "23 févr.-22 mars", "Mesure de H2 à H7 ; candidatures StartUp Maroc 2030 et GITEX 2027 si ouvertes", "Rapport d'apprentissage", "Tous"],
        ["13", "à partir du 9 mars", "Entretiens de fin de pilote ; décision persévérer ou pivoter ; préparation des ventes d'avril", "Décision écrite ; offre membres fondateurs", "Tous"],
    ], cls="small", widths=["8%", "16%", "42%", "22%", "12%"]))

    d.add(d.h2("10", "Risques et limites", kicker="Partie III · Exécution · 10"))
    d.add(table(["Risque", "Signal", "Réponse prévue"], [
        ["Les fiduciaires écoutent mais ne prescrivent pas", "Aucun client apporté après 6 semaines de partenariat", "Augmenter l'accompagnement (webinaire client commun) ; tester un forfait cabinet ; renforcer le direct"],
        ["Le scan attire des curieux, pas des acheteurs", "Comptes actifs sous 12 % des scans", "Cibler la publicité sur les gérants ; rendre le rapport complet conditionnel à un compte"],
        ["Prix jugé trop élevé par les plus petites TPE", "Objection prix dans plus de la moitié des rendez-vous", "Montrer le coût par poste (19,90 MAD à 10 postes) et le coût moyen d'une arnaque ; ne pas changer le prix avant 3 mois de données"],
        ["Changement de grille WhatsApp", "Facture Meta au-dessus de l'enveloppe", "Regrouper les envois ; basculer une partie sur le web"],
        ["Retard du financement public", "Pas de réponse Tech Start à la fin du mois 4", "Report des salaires des fondateurs, comme prévu au dossier ; avancer la recherche du seed"],
    ], cls="small", widths=["28%", "30%", "42%"]))
    d.add("""
<h3>Limites de ce plan</h3>
<ul>
<li>L'analyse des publicités des concurrents (bibliothèques publicitaires de Meta et de LinkedIn) n'a pas pu être faite : elle demande un navigateur, et l'extension de navigation n'a pas fonctionné le 8 décembre 2026. Elle est à mener avant de lancer la publicité payante.</li>
<li>Plusieurs faits viennent de sources secondaires : grille WhatsApp, contrats cyber des assureurs, plafond Tech Start, dates de GITEX Africa 2027. Ils sont signalés comme tels et doivent être confirmés à la source.</li>
<li>Les taux de conversion (scan, compte, client, fiduciaire) sont des hypothèses du dossier, pas des mesures. Le pilote sert à les remplacer par des chiffres observés ; le plan sera recalé en avril 2027.</li>
<li>Le nombre de comptables agréés et de fiduciaires n'a pas été trouvé ; le marché des prescripteurs est donc estimé par le bas.</li>
</ul>""")

    # ============================================================ ANNEXES
    d.add(d.h2("A", "Annexe A · Textes prêts à l'emploi", kicker="Annexes · A"))
    d.add("""
<div class="script"><span class="cap">Premier message LinkedIn à une fiduciaire</span>Bonjour [Prénom], vous suivez des TPE qui reçoivent chaque semaine de faux messages de la CNSS, de la DGI ou de leur banque. Nous avons créé DARQA, qui forme leurs salariés en darija sur WhatsApp et vérifie que leur domaine ne peut pas être usurpé. Je vous propose 20 minutes pour faire le scan d'un de vos clients devant vous. Le cabinet partenaire reçoit 20 % du chiffre d'affaires apporté.</div>
<div class="script"><span class="cap">Publication LinkedIn de lancement</span>Sur 57 grandes organisations marocaines que nous avons étudiées, 56,1 % peuvent encore voir leur nom usurpé par e-mail. Si les grandes structures en sont là, qu'en est-il des TPE ? Nous lançons DARQA : un scan gratuit qui dit en une minute si votre domaine est protégé, et un coach qui analyse un message suspect avant que vous ne cliquiez. Essayez-le sur votre propre domaine.</div>
<div class="script"><span class="cap">Message WhatsApp aux inscrits (avec consentement)</span>Salam [Prénom], hadi DARQA. Had simana, kayn bzaf dyal messages « colis bloqué, khlles 12 DH ». Ma tkliki 3la lien : la poste ma katsiftch lien dyal khlas f SMS. Bghiti t3ref wach message dyalek mzyan ? Siftou lina hna. Pour ne plus recevoir nos messages, répondez STOP.</div>
<div class="script"><span class="cap">Page d'accueil : titre et sous-titre</span>Une arnaque évitée paie deux ans de protection.<br>Vérifiez gratuitement si votre domaine peut être usurpé, et apprenez à votre équipe à reconnaître les arnaques, en darija, sur WhatsApp. Sans installation, à partir de 199 MAD HT par mois.</div>
<div class="script"><span class="cap">Communiqué de presse : chapeau</span>Casablanca, [date]. DARQA, jeune entreprise fondée par quatre ingénieurs en intelligence artificielle et cybersécurité, lance un service de protection contre les arnaques destiné aux TPE et PME marocaines. Après un pilote de trois mois avec cinq entreprises, [résultat mesuré]. Le service combine un audit gratuit du domaine, un coach qui analyse les messages suspects et des micro-formations en darija sur WhatsApp.</div>
<p class="small muted">Les textes en darija sont écrits en caractères latins, comme les messages du coach ; ils seront relus par des locuteurs natifs pendant le pilote, comme le prévoit l'hypothèse H5 du dossier.</p>""")

    d.add(d.h2("B", "Annexe B · Sources", kicker="Annexes · B"))
    srcs = [
        ("Conjoncture et entreprises", [
            "Bank Al-Maghrib, conseil du 22/09/2026, via Finances News Hebdo : fnh.ma/articles/bank-al-maghrib-taux-directeur-croissance-inflation-2026",
            "HCP, budget économique exploratoire 2027, via Le Matin : lematin.ma/economie/hcp-une-croissance-de-48-en-2026-avant-un-ralentissement-a-3-en-2027/356872 ; Finances News Hebdo : fnh.ma/article/actualite-economique/hcp-croissance-maroc-2026-2027",
            "Inforisk, défaillances 2025, via Finances News Hebdo : fnh.ma/article/actualite-economique/defaillances-entreprises-baisse-faillites",
            "DGI, circulaire n° 737 (loi de finances 2026), via Bladi.net : bladi.net/reforme-fiscale-maroc-change-circulaire-dgi-entreprises,119791.html ; Challenge.ma, nouveaux taux de l'IS en 2026",
            "DirectEntreprise, bilan de la création en ligne : maroc.ma (plus de 50 300 entreprises) ; Le360",
            "Bank Al-Maghrib, cours de référence du 07/12/2026 : bkam.ma",
        ]),
        ("Usages et menace", [
            "DataReportal, Digital 2027: Morocco : datareportal.com/reports/digital-2027-morocco",
            "Kaspersky, enquête sur les arnaques par messagerie, via Le Matin, 28/06/2026 : lematin.ma/economie/arnaques-par-messagerie-les-marocains-perdent-plus-de-500-en-moyenne/352769",
            "Étude DMARC DARQA, décembre 2026 : donnees/etude_dmarc_agregats.csv",
        ]),
        ("Écosystème, prescripteurs et assureurs", [
            "StartUp Maroc 2030 : LesEco.ma, startupmaroc.org ; TechnoVentures : LesEco.ma ; Morocco 300 : Maroc Hebdo, Médias24",
            "GITEX Africa 2027 : Financial Afrik, Telecontact (dates à confirmer sur le site officiel)",
            "Ordre des experts-comptables : Médias24, 23/04/2026 et 24/04/2026 ; Le Matin (10e congrès)",
            "Assurance cyber : wafir.ma (comparateur, non confirmé par les assureurs) ; TelQuel, 17/04/2025 (annonce de la ministre)",
        ]),
        ("Prospection, messagerie et méthodes", [
            "Loi 09-08, articles 10 et 59 : adala.justice.gov.ma ; fiche CNDP sur la prospection : cndp.ma (fiche_CNDP_Prospection_RT_fr.pdf)",
            "Grille WhatsApp Business pour le Maroc au 01/10/2026 : nonito.io, webotic.ma, egrow.com (sources secondaires, à confirmer auprès de Meta)",
            "Fitzpatrick, The Mom Test, 2013 ; Moore, Crossing the Chasm, 1991 (voir dossier, chapitre 06)",
        ]),
    ]
    for title, items in srcs:
        d.add(f"<h4>{title}</h4><ol class='refs'>" + "".join(f"<li class='src'>{esc(s)}</li>" for s in items) + "</ol>")
    d.add('<p class="small">Pages consultées le 8 décembre 2026. Les chiffres d\'activité (clients, revenu, budget) viennent du modèle financier, sources/modele.py, identique au classeur Excel.</p>')

    d.add('<div class="section"></div><h2><span class="num">Colophon</span>Colophon</h2>')
    d.add("""<dl class="colophon">
<dt>Titre</dt><dd>DARQA · Plan de lancement et de commercialisation, version 1.0</dd>
<dt>Date</dt><dd>8 décembre 2026</dd>
<dt>Auteurs</dt><dd>Équipe DARQA, Ingénierie IA et cybersécurité, 5e année ; encadrement Pr. A. ABOUHILAL</dd>
<dt>Polices</dt><dd>Georgia (titres), Segoe UI (texte), IBM Plex Mono (données, légendes)</dd>
<dt>Couleurs</dt><dd>Palette OKLCH ; un seul accent, oklch(72 % 0,18 38)</dd>
<dt>Fabrication</dt><dd>HTML et CSS imprimés par Chromium (Playwright), en-têtes et pagination par PyMuPDF ; chiffres d'activité tirés du modèle financier Python</dd>
<dt>Licence</dt><dd>Document remis dans le cadre d'un exercice pédagogique ; tous droits réservés à l'équipe</dd>
</dl>""")
    return d


if __name__ == "__main__":
    doc = build()
    doc.render(OUT)
    import fitz
    print("pages", len(fitz.open(OUT)), "figures", len(doc.figs), "sections", len(doc.sections))
