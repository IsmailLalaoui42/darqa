# DARQA

Le bouclier anti-arnaque des TPE et PME marocaines, en darija.

Projet de l'atelier « Imaginez votre startup » (Ingénierie IA et cybersécurité, 5e année, recherche et innovation).

## Contenu

| Chemin | Contenu |
|---|---|
| `01_Dossier_DARQA.pdf` | Dossier unique : analyse, six livrables, annexes |
| `02_Presentation_DARQA.pptx` et `.pdf` | Support de soutenance, 12 diapositives |
| `05_Plan_financier_DARQA.xlsx` | Plan financier sur 36 mois, hypothèses modifiables |
| `MVP_Darqa/` | MVP : Darqa Scan, Darqa Coach, micro-formation |
| `donnees/` | Agrégats de l'étude DMARC (aucun nom d'organisation) |
| `sources/` | Scripts qui génèrent le dossier, le classeur, les graphiques et le deck |
| `assets/` | Graphiques et captures du MVP |

## Tester le MVP

Python 3.10 ou plus récent, sans dépendance obligatoire :

```bash
cd MVP_Darqa
python app.py
```

Puis ouvrir http://127.0.0.1:8000.

- Darqa Scan : saisir un nom de domaine qui vous appartient ou que vous êtes autorisé à évaluer. L'audit est passif (DNS publics et page d'accueil HTTPS).
- Darqa Coach : coller un message suspect, ou essayer les exemples proposés. Le message n'est pas conservé.

Avec Docker :

```bash
cd MVP_Darqa
docker build -t darqa .
docker run --rm -p 8000:8000 darqa
```

Tests :

```bash
cd MVP_Darqa
python -m unittest discover -s tests
```

Le coach fonctionne par défaut avec son moteur de règles. Un second avis par IA est possible si le SDK de `requirements.txt` est installé et qu'une clé d'API est configurée ; `DARQA_DISABLE_LLM=1` force le moteur de règles seul.

## Régénérer les livrables

```bash
cd sources
python modele.py          # modèle financier, référence unique des chiffres
python charts.py          # graphiques
python build_xlsx.py      # classeur Excel
python build_dossier.py   # dossier PDF
python deck_data.py && node build_deck.js   # présentation (nécessite pptxgenjs)
```
