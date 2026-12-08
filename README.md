# DARQA

Le bouclier anti-arnaque des TPE et PME marocaines, en darija.

Projet de l'atelier « Imaginez votre startup » (Ingénierie IA et cybersécurité, 5e année, recherche et innovation).

## Contenu du dépôt

| Chemin | Contenu |
|---|---|
| `01_Dossier_DARQA.pdf` | Dossier unique : analyse, six livrables, annexes |
| `02_Presentation_DARQA.pptx` et `.pdf` | Support de soutenance, 12 diapositives |
| `05_Plan_financier_DARQA.xlsx` | Plan financier sur 36 mois, hypothèses modifiables |
| `06_Plan_de_lancement_DARQA.pdf` | Plan de lancement et de commercialisation : contexte marocain, cibles, canaux, vente, 90 premiers jours |
| `MVP_Darqa/` | MVP : Darqa Scan, Darqa Coach, micro-formation |
| `donnees/` | Agrégats de l'étude DMARC (aucun nom d'organisation) |
| `sources/` | Scripts qui génèrent le dossier, le classeur, les graphiques et la présentation |
| `assets/` | Graphiques et captures du MVP |

Les documents (PDF, PPTX, XLSX) s'ouvrent directement : aucune installation n'est nécessaire pour les lire.

---

## 1. Installation du MVP

### Prérequis

| Outil | Version | Obligatoire | Vérifier |
|---|---|---|---|
| Python | 3.10 ou plus récent | Oui | `python --version` |
| Git | toute version récente | Oui, pour cloner | `git --version` |
| Accès Internet | | Oui, pour l'audit de domaine (requêtes DNS publiques) | |
| Docker | toute version récente | Non, alternative à Python | `docker --version` |

Le MVP n'utilise que la bibliothèque standard de Python : aucun `pip install` n'est nécessaire pour le lancer.

Python manquant : sous Windows, `winget install Python.Python.3.12`, puis ouvrir un nouveau terminal ; sous macOS, `brew install python` ; sous Linux, le paquet `python3` de la distribution.

### Récupérer le projet

Le dépôt est privé : acceptez d'abord l'invitation reçue par e-mail ou sur https://github.com/notifications.

```bash
git clone https://github.com/IsmailLalaoui42/darqa.git
cd darqa
```

Git demande une connexion à GitHub au premier clonage (sous Windows, une fenêtre de connexion s'ouvre). Avec GitHub CLI déjà connecté, `gh repo clone IsmailLalaoui42/darqa` fonctionne aussi.

### Lancer le serveur

Windows (PowerShell) :

```powershell
cd MVP_Darqa
python app.py
```

macOS et Linux :

```bash
cd MVP_Darqa
python3 app.py
```

Ouvrir ensuite **http://127.0.0.1:8000** dans un navigateur. `Ctrl+C` dans le terminal arrête le serveur.

### Variante Docker

```bash
cd MVP_Darqa
docker build -t darqa .
docker run --rm -p 8000:8000 darqa
```

Puis ouvrir http://127.0.0.1:8000.

---

## 2. Utilisation

La page présente le service ; les trois outils se trouvent dans la section « Les trois outils, dans votre navigateur », sous trois onglets. Le champ de la première section lance directement un audit.

### 01. Audit du domaine (Darqa Scan)

1. Saisir un nom de domaine, par exemple `mon-cabinet.ma`. Une adresse complète (`https://…`) est aussi acceptée.
2. Valider. Le résultat donne un score sur 100 et un verdict (« Bonne protection », « Protection partielle » ou « Domaine exposé »), puis le détail de cinq contrôles : SPF, DMARC, DNSSEC, HTTPS et certificat, redirection HTTP vers HTTPS. Chaque point faible est accompagné de la correction à appliquer, en français et en darija.

N'auditez qu'un domaine qui vous appartient ou que vous êtes autorisé à évaluer. L'audit est passif : il lit les enregistrements DNS publics et la page d'accueil HTTPS, sans test intrusif. Limite : 6 audits par minute et par adresse IP.

### 02. Coach anti-arnaque (Darqa Coach)

1. Coller un SMS, un message WhatsApp ou un e-mail suspect, en français, en darija ou en arabe, ou cliquer sur un exemple : « Faux SMS CNSS », « Faux directeur », « Message normal ».
2. Valider. Le coach affiche un score de risque sur 100, un niveau (faible, moyen ou élevé), les signaux repérés et la conduite à tenir, en français et en darija.

Le message n'est ni enregistré ni journalisé. Taille maximale : 8 Ko. Limite : 30 analyses par minute et par adresse IP.

### 03. Micro-formation

Un quiz court sur les arnaques courantes. Chaque réponse affiche aussitôt une explication, en français et en darija ; le score s'affiche quand toutes les questions sont traitées.

### Le reste de la page

La section « Tarifs » calcule le prix selon la taille de l'équipe (curseur de 1 à 250 postes, montants hors taxes en dirhams). Les animations sont réduites si le système demande de limiter les mouvements.

### Utiliser l'API directement

| Méthode | Chemin | Paramètre | Réponse |
|---|---|---|---|
| `GET` | `/api/health` | aucun | `{"status": "ok", "version": "0.1.0"}` |
| `GET` | `/api/scan` | `domain` dans l'URL | rapport d'audit en JSON (score, note, contrôles) |
| `POST` | `/api/message` | corps JSON `{"text": "…"}` | analyse du message en JSON |

PowerShell :

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod "http://127.0.0.1:8000/api/scan?domain=example.com"
Invoke-RestMethod http://127.0.0.1:8000/api/message -Method Post -ContentType "application/json; charset=utf-8" -Body '{"text": "Votre colis est bloque, payez 12 DH ici : http://bit.ly/xyz"}'
```

macOS et Linux :

```bash
curl http://127.0.0.1:8000/api/health
curl "http://127.0.0.1:8000/api/scan?domain=example.com"
curl -X POST http://127.0.0.1:8000/api/message -H "Content-Type: application/json" -d '{"text": "Votre colis est bloqué, payez 12 DH ici : http://bit.ly/xyz"}'
```

### Configuration

| Variable | Défaut | Rôle |
|---|---|---|
| `HOST` | `127.0.0.1` | Adresse d'écoute ; `0.0.0.0` ouvre le serveur au réseau local |
| `PORT` | `8000` | Port d'écoute |
| `DARQA_DISABLE_LLM` | non défini | `1` force le coach à n'utiliser que son moteur de règles |

Exemple sous PowerShell : `$env:PORT = "8080"; python app.py`. Sous macOS et Linux : `PORT=8080 python3 app.py`.

Le coach fonctionne par défaut avec son moteur de règles, sans clé ni service externe. Un second avis par IA est possible en option : installer le SDK listé dans `requirements.txt` (`pip install -r requirements.txt`) et définir la clé d'API attendue par ce SDK. Sans ces deux conditions, seul le moteur de règles répond.

---

## 3. Tests

```bash
cd MVP_Darqa
python -m unittest discover -s tests -v
```

Résultat attendu : `Ran 10 tests` puis `OK`.

---

## 4. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `python` n'est pas reconnu | Python absent ou hors du PATH | Installer Python et ouvrir un nouveau terminal ; essayer `py app.py` sous Windows ou `python3 app.py` |
| Erreur `Address already in use` ou 10048 | Le port 8000 est déjà occupé | Choisir un autre port : `$env:PORT = "8080"` (PowerShell) ou `PORT=8080` |
| « Analyse impossible pour le moment (DNS ou réseau). » | Pas d'accès Internet, ou réseau qui bloque les requêtes DNS | Vérifier la connexion ; un réseau d'entreprise ou un proxy peut bloquer l'audit |
| « Trop de requêtes, réessayez dans une minute. » | Limite de requêtes atteinte | Attendre une minute |
| Page sans mise en forme | Dossier `static/` absent | Lancer `app.py` dans le dossier `MVP_Darqa` d'un clone complet |
| Clonage refusé | Invitation non acceptée | Accepter l'invitation au dépôt sur GitHub, puis réessayer |

---

## 5. Régénérer les livrables (facultatif)

Réservé à l'équipe : les fichiers générés sont déjà dans le dépôt. Les scripts ont été écrits et testés sous Windows.

Dépendances supplémentaires :

```bash
pip install matplotlib xlsxwriter pymupdf playwright
python -m playwright install chromium
npm install pptxgenjs
```

La police IBM Plex Mono doit être installée pour l'utilisateur courant : le dossier PDF l'utilise pour les en-têtes et les numéros de page.

```bash
cd sources
python modele.py          # modèle financier, référence unique des chiffres
python charts.py          # graphiques
python build_xlsx.py      # classeur Excel
python build_dossier.py   # dossier PDF
python build_lancement.py # plan de lancement PDF
python deck_data.py && node build_deck.js   # présentation PPTX
```

La version PDF de la présentation s'exporte depuis PowerPoint (Fichier, Exporter, PDF).
