"""Darqa Scan : audit externe, passif et non intrusif, de l'hygiene e-mail et web d'un domaine.

Uniquement des informations publiques : enregistrements DNS (via DNS-over-HTTPS) et la page
d'accueil HTTPS telle qu'un navigateur la recoit. Aucun scan de ports, aucune tentative d'intrusion.
A utiliser sur des domaines que l'on possede ou que l'on est autorise a evaluer.
"""
from __future__ import annotations

import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DOH_SERVERS = ("https://dns.google/resolve", "https://cloudflare-dns.com/dns-query")
TYPE_CODES = {"A": 1, "MX": 15, "TXT": 16}
UA = "DarqaScan/0.1 (+audit passif)"
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?!-)([a-z0-9-]{1,63}(?<!-)\.)+[a-z]{2,63}$")


class DnsError(RuntimeError):
    pass


def normalize_domain(raw: str) -> str:
    d = (raw or "").strip().lower()
    d = re.sub(r"^[a-z]+://", "", d).split("/")[0].split(":")[0]
    if d.startswith("www."):
        d = d[4:]
    d = d.encode("idna").decode("ascii") if d else d
    if not DOMAIN_RE.match(d):
        raise ValueError("Nom de domaine invalide")
    return d


def doh(name: str, rtype: str) -> dict:
    """Interroge un resolveur DNS-over-HTTPS. Retourne {'answers': [...], 'ad': bool}."""
    last = None
    for base in DOH_SERVERS:
        url = f"{base}?name={urllib.parse.quote(name)}&type={rtype}"
        req = urllib.request.Request(url, headers={"accept": "application/dns-json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                js = json.loads(r.read())
        except Exception as e:  # reseau, JSON
            last = e
            continue
        status = js.get("Status")
        if status not in (0, 3):  # 0 = NOERROR, 3 = NXDOMAIN
            last = DnsError(f"DNS status {status}")
            continue
        ans = [a["data"] for a in js.get("Answer", []) if a.get("type") == TYPE_CODES[rtype]]
        if rtype == "TXT":
            ans = [re.sub(r'"\s*"', "", a).strip('"') for a in ans]
        return {"answers": ans, "ad": bool(js.get("AD")), "nxdomain": status == 3}
    raise DnsError(f"Resolution impossible pour {name}: {last}")


def _finding(key, label, ok, points, max_points, detail, fix_fr, fix_darija, severity):
    return {
        "key": key, "label": label, "ok": ok, "points": points, "max": max_points,
        "detail": detail, "fix_fr": None if ok else fix_fr,
        "fix_darija": None if ok else fix_darija, "severity": "ok" if ok else severity,
    }


def check_email(domain: str) -> list[dict]:
    out = []
    mx = doh(domain, "MX")["answers"]
    txt = doh(domain, "TXT")["answers"]
    spf = [t for t in txt if t.lower().startswith("v=spf1")]
    dmarc_raw = [t for t in doh("_dmarc." + domain, "TXT")["answers"] if t.lower().startswith("v=dmarc1")]

    out.append(_finding(
        "mx", "Serveur de messagerie (MX)", bool(mx), 0, 0,
        f"{len(mx)} enregistrement(s) MX" if mx else "Aucun MX : le domaine ne reçoit pas d'e-mail",
        "Sans MX, vérifier que le domaine n'envoie pas d'e-mail ; sinon publier SPF -all et DMARC p=reject pour bloquer l'usurpation.",
        "Ila ma kaynch MX, 7ett SPF -all w DMARC p=reject bach 7ta wa7d ma ysift b smiyt domaine dyalkom.",
        "info"))

    # SPF (15 points)
    if len(spf) > 1:
        out.append(_finding("spf", "SPF (expéditeurs autorisés)", False, 0, 15,
                            f"{len(spf)} enregistrements SPF : configuration invalide (RFC 7208)",
                            "Fusionner en un seul enregistrement SPF.",
                            "Khass ykoun ghir enregistrement SPF wa7ed.", "high"))
    elif not spf:
        out.append(_finding("spf", "SPF (expéditeurs autorisés)", False, 0, 15,
                            "Aucun enregistrement SPF",
                            "Publier un enregistrement TXT 'v=spf1 include:<fournisseur> -all'.",
                            "Zid enregistrement SPF f DNS, w sali b -all.", "high"))
    else:
        m = re.search(r"([~\-?+])all\b", spf[0])
        q = m.group(1) if m else None
        pts = {"-": 15, "~": 10}.get(q, 3)
        out.append(_finding("spf", "SPF (expéditeurs autorisés)", q in ("-", "~"), pts, 15,
                            f"SPF présent, terminaison {q + 'all' if q else 'absente'}",
                            "Terminer l'enregistrement SPF par '-all' (ou '~all' en transition).",
                            "Bddel l'akhir dyal SPF l '-all'.", "medium"))

    # DMARC (25 points)
    if not dmarc_raw:
        out.append(_finding("dmarc", "DMARC (anti-usurpation)", False, 0, 25,
                            "Aucune politique DMARC : n'importe qui peut envoyer des e-mails au nom du domaine",
                            "Publier _dmarc TXT 'v=DMARC1; p=none; rua=mailto:...' puis passer à quarantine puis reject.",
                            "Zid DMARC: bda b p=none bach tchouf, w men b3d p=quarantine w p=reject.", "high"))
    else:
        rec = dmarc_raw[0]
        pol = (re.search(r"\bp\s*=\s*(\w+)", rec, re.I) or [None, "invalide"])[1].lower()
        rua = "rua=" in rec.lower()
        pts = {"reject": 25, "quarantine": 20, "none": 8}.get(pol, 0)
        out.append(_finding("dmarc", "DMARC (anti-usurpation)", pol in ("reject", "quarantine"), pts, 25,
                            f"DMARC p={pol}" + (", rapports activés" if rua else ", sans rapports (rua)"),
                            "Passer la politique à p=quarantine puis p=reject après analyse des rapports rua.",
                            "Bddel p=none l p=quarantine w men b3d p=reject.", "high" if pol == "none" else "medium"))
    return out


def check_dnssec(domain: str) -> dict:
    ad = doh(domain, "A")["ad"]
    return _finding("dnssec", "DNSSEC (signature DNS)", ad, 5 if ad else 0, 5,
                    "Réponses DNS signées et validées" if ad else "Zone non signée (DNSSEC absent)",
                    "Activer DNSSEC chez le registraire / hébergeur DNS.",
                    "Fe3el DNSSEC 3nd l'hebergeur dyal DNS.", "low")


def _tls_info(host: str) -> dict:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=8) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as s:
            cert = s.getpeercert()
            exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            return {"version": s.version(), "days_left": (exp - datetime.now(timezone.utc)).days}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def check_web(domain: str) -> list[dict]:
    out = []
    host = None
    tls = None
    for h in (domain, "www." + domain):
        try:
            tls = _tls_info(h)
            host = h
            break
        except Exception:
            continue
    if not host:
        out.append(_finding("https", "HTTPS et certificat", False, 0, 15,
                            "Site HTTPS injoignable ou certificat invalide",
                            "Installer un certificat valide (ex. Let's Encrypt) et servir le site en HTTPS.",
                            "Dir certificat SSL valide l site dyalkom.", "high"))
        return out
    cert_ok = tls["days_left"] > 14 and tls["version"] in ("TLSv1.2", "TLSv1.3")
    out.append(_finding("https", "HTTPS et certificat", cert_ok, 15 if cert_ok else 7, 15,
                        f"{host} : {tls['version']}, certificat valide encore {tls['days_left']} jours",
                        "Renouveler le certificat et n'accepter que TLS 1.2 / 1.3.",
                        "Jedded certificat w khalli ghir TLS 1.2 w 1.3.", "medium"))

    # Redirection HTTP -> HTTPS (5 points)
    redir = False
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        opener.open(urllib.request.Request(f"http://{host}/", headers={"User-Agent": UA}), timeout=8)
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "") if e.code in (301, 302, 307, 308) else ""
        redir = loc.lower().startswith("https://")
    except Exception:
        redir = False
    out.append(_finding("redirect", "Redirection HTTP vers HTTPS", redir, 5 if redir else 0, 5,
                        "HTTP redirige vers HTTPS" if redir else "HTTP ne redirige pas vers HTTPS",
                        "Rediriger tout le trafic HTTP (port 80) vers HTTPS (301).",
                        "Dir redirection 301 men HTTP l HTTPS.", "medium"))

    try:
        req = urllib.request.Request(f"https://{host}/", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            hd = {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        hd = {k.lower(): v for k, v in e.headers.items()}
    except Exception:
        hd = {}

    csp = hd.get("content-security-policy", "")
    checks = [
        ("hsts", "En-tête HSTS", "strict-transport-security" in hd, 10,
         "Ajouter 'Strict-Transport-Security: max-age=31536000; includeSubDomains'.",
         "Zid header HSTS bach navigateur ykhdem ghir b HTTPS.", "medium"),
        ("csp", "Politique CSP", bool(csp), 10,
         "Définir une Content-Security-Policy restrictive (limite le XSS).",
         "Zid Content-Security-Policy bach t7ed men XSS.", "medium"),
        ("xcto", "X-Content-Type-Options", hd.get("x-content-type-options", "").lower() == "nosniff", 5,
         "Ajouter 'X-Content-Type-Options: nosniff'.", "Zid header nosniff.", "low"),
        ("frame", "Protection anti-clickjacking", "x-frame-options" in hd or "frame-ancestors" in csp, 5,
         "Ajouter 'X-Frame-Options: DENY' ou 'frame-ancestors' dans la CSP.",
         "Zid X-Frame-Options bach ma ydakhlouch site dyalkom f iframe.", "low"),
        ("referrer", "Referrer-Policy", "referrer-policy" in hd, 5,
         "Ajouter 'Referrer-Policy: strict-origin-when-cross-origin'.", "Zid Referrer-Policy.", "low"),
    ]
    for key, label, ok, mx, fr, da, sev in checks:
        out.append(_finding(key, label, ok, mx if ok else 0, mx,
                            "Présent" if ok else "Absent", fr, da, sev))
    return out


def grade(score: int) -> str:
    return "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "D" if score >= 30 else "E"


def scan(raw_domain: str) -> dict:
    domain = normalize_domain(raw_domain)
    findings = check_email(domain)
    findings.append(check_dnssec(domain))
    findings.extend(check_web(domain))
    total = sum(f["points"] for f in findings)
    maximum = sum(f["max"] for f in findings)
    score = round(100 * total / maximum) if maximum else 0
    return {
        "domain": domain,
        "scanned_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "score": score,
        "grade": grade(score),
        "findings": findings,
        "notice": "Audit passif : DNS publics et page d'accueil HTTPS uniquement.",
    }


if __name__ == "__main__":
    import sys
    print(json.dumps(scan(sys.argv[1]), ensure_ascii=False, indent=2))
