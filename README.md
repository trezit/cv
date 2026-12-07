# CV de Renaud ZERT

Le site [renaud.trezit.com](https://renaud.trezit.com) : mon CV de développeur
.NET senior indépendant, en version courte et en version longue, avec son PDF.

L'historique de ce dépôt raconte mon parcours : un commit par expérience, daté
de son début. Voir [`parcours`](https://github.com/trezit/cv/commits/parcours).

## Corriger une faute, changer une phrase

Sur GitHub, ouvrir le fichier, cliquer sur le crayon, corriger, puis
« Commit changes » sur `main`. Le site et les PDF sont à jour 1 à 2 minutes
plus tard (onglet Actions pour suivre).

## Où est quoi

| Fichier | Contenu |
|---|---|
| `fr/profil.md` | En-tête (nom, titre, liens, faits) et profil |
| `fr/competences.md` | Les 5 compétences principales, puis une famille par titre `##` |
| `fr/formation.md` | Formation et langues |
| `fr/experiences/AAAA-MM-nom.md` | Une expérience par fichier |
| `en/…` | La même chose en anglais (servie sous `/en/`) |
| `site/` | Gabarit HTML, style, script, police, photo, icône |
| `outils/generer.py` | Construit le site (Python, sans dépendance) |
| `outils/pdf.sh` | Fabrique les PDF et l'image d'aperçu avec Chrome |

## Ajouter une expérience

Copier un fichier de `fr/experiences/`, le renommer `AAAA-MM-entreprise.md`
(année et mois de début), puis remplir :

```
---
entreprise: Nom affiché
ligne: Nom sur la frise (facultatif ; même nom = même ligne)
intitule: Développeur .NET senior
contrat: indépendant
lieu: Lyon
statut: independant        # stage, employeur, mission ou independant
debut: 2027-01
fin: 2027-06               # vide = en cours
client: …                  # les six lignes de la version courte
mission: …
enjeu: …
role: …
technos: …
plu: …
---
Le texte de la version longue, en Markdown : paragraphes, **gras**,
listes avec « - », liens [texte](https://…).
```

Les années, la frise et l'ordre des expériences se calculent seuls.

## Voir le site en local

```
python3 outils/generer.py && xdg-open _site/index.html
outils/pdf.sh _site            # les PDF, si Chrome ou Edge est installé
```

La version longue : `index.html?version=longue`.

## Licence

Le texte du CV m'appartient. La police Archivo est sous licence SIL OFL 1.1
(`site/polices/OFL.txt`).
