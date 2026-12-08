"""Darqa Coach : analyse d'un message suspect (SMS, WhatsApp, e-mail) en francais, darija ou arabe.

Deux moteurs :
- regles (par defaut, hors ligne, explicables) : indicateurs d'ingenierie sociale ponderes ;
- IA (optionnel) : modele de langage appele par son SDK, active si le SDK est installe et
  que des identifiants d'API sont disponibles (variable d'environnement de la cle).
Le message n'est jamais stocke par le MVP.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata

URL_RE = re.compile(r"(?i)\b((?:https?://|www\.)[^\s<>\"']+|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:ma|com|net|org|info|xyz|top|click|link|live|shop|online|site|ly|cc|me|io)(?:/[^\s<>\"']*)?)")
SHORTENERS = {"bit.ly", "tinyurl.com", "cutt.ly", "t.ly", "is.gd", "rb.gy", "shorturl.at", "goo.su", "s.id"}
RISKY_TLDS = (".xyz", ".top", ".click", ".link", ".live", ".shop", ".online", ".site", ".cc", ".info")
# Marques souvent usurpees au Maroc et leurs domaines officiels (liste courte, a enrichir).
BRANDS = {
    "cnss": ("cnss.ma",), "barid": ("barid.ma", "albaridbank.ma", "poste.ma"), "amana": ("amana.ma", "poste.ma"),
    "attijari": ("attijariwafabank.com", "attijarinet.com"), "cih": ("cihbank.ma",), "bankofafrica": ("bankofafrica.ma",),
    "chaabi": ("groupebcp.com", "chaabibank.ma"), "inwi": ("inwi.ma",), "orange": ("orange.ma",),
    "iam": ("iam.ma",), "dgi": ("tax.gov.ma",), "cashplus": ("cashplus.ma",), "wafacash": ("wafacash.ma",),
    "onee": ("one.org.ma",), "lydec": ("lydec.ma",), "marsa": ("marsamaroc.co.ma",),
}

# (cle, libelle, poids, motifs). Motifs en francais, darija latine (arabizi) et arabe.
SIGNALS = [
    ("urgence", "Urgence ou menace de blocage", 20, [
        r"urgent", r"imm[ée]diat", r"dernier d[ée]lai", r"sous 24 ?h", r"bloqu[ée]", r"suspendu", r"expir",
        r"\bdaba\b", r"\bdghya\b", r"bsr[3a]a", r"\bfisa3\b", r"tbloka", r"ytsedd",
        r"عاجل", r"فورا", r"دابا", r"دغيا", r"بسرعة", r"تبلوكا", r"موقوف", r"غادي يتسد"]),
    ("code", "Demande de code, mot de passe ou OTP", 35, [
        r"\bcode\b", r"\botp\b", r"mot de passe", r"password", r"code (de )?confirmation", r"code re[çc]u",
        r"\bl ?code\b", r"\bcode li\b", r"seft(i|li) ?l ?code", r"3tini l ?code",
        r"الكود", r"رمز", r"كلمة السر", r"كود التأكيد", r"صيفط ليا الكود"]),
    ("argent", "Gain, cadeau ou remboursement inattendu", 15, [
        r"gagn[ée]", r"cadeau", r"\bprime\b", r"rembours", r"loterie", r"f[ée]licitations",
        r"rb[e7]ti", r"hdiya", r"jaiza", r"mbrouk",
        r"ربحتي", r"هدية", r"جائزة", r"مبروك", r"تعويض"]),
    ("paiement", "Demande de paiement, frais ou transfert", 20, [
        r"\bfrais\b", r"payer", r"paiement", r"virement", r"transf[ée]r", r"recharge", r"carte bancaire",
        r"khll?es", r"seft(i)? l ?flous", r"\bflous\b", r"\brecharge\b",
        r"خلص", r"الفلوس", r"تحويل", r"تعبئة", r"البطاقة البنكية", r"رسوم"]),
    ("usurpation", "Se présente comme une institution (banque, CNSS, poste, DGI...)", 15, [
        r"\bcnss\b", r"barid", r"\bamana\b", r"colis", r"livraison", r"douane", r"\bdgi\b", r"imp[ôo]ts",
        r"attijari", r"\bcih\b", r"chaabi", r"bank of africa", r"service client", r"\binwi\b", r"orange", r"maroc telecom",
        r"الضمان الاجتماعي", r"البريد", r"الطرد", r"الجمارك", r"الضرائب", r"البنك"]),
    ("secret", "Demande de discrétion ou contournement des procédures", 15, [
        r"ne (le )?dis (à|a) personne", r"confidentiel", r"discr[ée]tion", r"changement de (rib|compte)",
        r"nouveau (rib|compte)", r"ma tgoul l 7ta wa7ed", r"ما تقول لحتى واحد", r"سري"]),
]


def _norm(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "").lower()


def _domain_of(url: str) -> str:
    u = re.sub(r"(?i)^https?://", "", url).split("/")[0].split("?")[0]
    return u[4:] if u.startswith("www.") else u


def analyze_rules(message: str) -> dict:
    text = _norm(message)
    hits = []
    score = 0
    for key, label, weight, patterns in SIGNALS:
        found = [p for p in patterns if re.search(p, text)]
        if found:
            hits.append({"key": key, "label": label, "weight": weight})
            score += weight

    urls = [_domain_of(u) for u in URL_RE.findall(message or "")]
    for d in dict.fromkeys(urls):
        reasons = []
        if d in SHORTENERS:
            reasons.append("lien raccourci qui masque la destination")
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", d):
            reasons.append("adresse IP au lieu d'un nom de domaine")
        if d.endswith(RISKY_TLDS):
            reasons.append("extension de domaine souvent utilisée par les fraudeurs")
        for brand, official in BRANDS.items():
            if brand in d.replace("-", "") and not any(d == o or d.endswith("." + o) for o in official):
                reasons.append(f"imite la marque '{brand}' sans être son domaine officiel")
        if "xn--" in d:
            reasons.append("domaine internationalisé (risque d'homoglyphes)")
        w = 30 if reasons else 10
        hits.append({"key": "lien", "label": f"Lien vers {d}" + (" : " + "; ".join(reasons) if reasons else ""), "weight": w})
        score += w

    score = min(score, 100)
    level = "eleve" if score >= 50 else "moyen" if score >= 25 else "faible"
    advice = {
        "eleve": ("Ne cliquez pas, ne répondez pas, ne communiquez aucun code. Vérifiez par le numéro officiel.",
                  "Ma tclikich, ma tjawebch, w ma t3ti 7ta code. Ttasel b numero rasmi dyal l'organisme."),
        "moyen": ("Prudence : vérifiez l'expéditeur par un autre canal avant toute action.",
                  "3end balek : t2eked men lmersel b tariqa okhra 9bel ma dir chi 7aja."),
        "faible": ("Peu d'indicateurs de fraude détectés. Restez vigilant sur les liens et les codes.",
                   "Ma bantch 3alamat dyal nasb, walakin dima 3end balek mn liens w codes."),
    }[level]
    return {"engine": "regles", "score": score, "level": level, "signals": hits,
            "advice_fr": advice[0], "advice_darija": advice[1]}


SYSTEM_PROMPT = (
    "Tu es Darqa Coach, un assistant de sensibilisation a la fraude pour des employes de PME marocaines. "
    "On te donne un message recu (SMS, WhatsApp ou e-mail), en francais, en darija (ecriture arabe ou latine) "
    "ou en arabe. Evalue le risque d'arnaque ou d'hameconnage. Reponds uniquement avec un objet JSON : "
    '{"score": entier 0-100, "level": "faible"|"moyen"|"eleve", "signals": [phrases courtes en francais], '
    '"advice_fr": une phrase, "advice_darija": une phrase en darija ecrite en lettres latines}. '
    "Ne recopie aucune donnee personnelle du message dans ta reponse."
)


def analyze_llm(message: str) -> dict | None:
    """Retourne l'analyse IA, ou None si le SDK ou les identifiants sont indisponibles."""
    try:
        import anthropic  # dependance optionnelle
    except ImportError:
        return None
    try:
        client = anthropic.Anthropic()
        resp = client.messages.create(
            model=os.environ.get("DARQA_MODEL", "claude-opus-5-5"),
            max_tokens=1024,
            output_config={"effort": "low"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": message[:4000]}],
        )
    except Exception:
        return None
    if resp.stop_reason == "refusal":
        return None
    text = "".join(b.text for b in resp.content if b.type == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        data["score"] = max(0, min(100, int(data.get("score", 0))))
    except (ValueError, TypeError):
        return None
    data["engine"] = "ia"
    return data


def analyze(message: str, use_llm: bool = True) -> dict:
    rules = analyze_rules(message)
    if use_llm and os.environ.get("DARQA_DISABLE_LLM") != "1":
        llm = analyze_llm(message)
        if llm:
            llm["rules"] = rules  # garde l'explication par regles a cote de l'avis IA
            return llm
    return rules
