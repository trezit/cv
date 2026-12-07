#!/usr/bin/env python3
"""Construit le site du CV à partir des fichiers Markdown du dépôt.

    python3 outils/generer.py              # écrit le site dans _site/
    python3 outils/generer.py --sortie X   # ailleurs

Sans dépendance : Python 3.10 ou plus, bibliothèque standard seulement.
Une langue = un dossier (fr/, en/) : profil.md, competences.md, formation.md
et experiences/*.md. Le français est servi à la racine, les autres langues
dans leur dossier (/en/).
"""
import argparse
import datetime
import html
import re
import shutil
import string
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOMAINE = "renaud.trezit.com"
URL = f"https://{DOMAINE}"
DEPOT = "https://github.com/trezit/cv"
LANGUES = ["fr", "en"]  # la première est servie à la racine

TEXTES = {
    "fr": {
        "locale": "fr_FR",
        "mois": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août",
                 "sept.", "oct.", "nov.", "déc."],
        "mois_long": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
                      "août", "septembre", "octobre", "novembre", "décembre"],
        "aujourdhui": "aujourd'hui",
        "nav": ["Parcours", "Profil", "Compétences", "Expériences", "Formation et langues"],
        "pdf": "Télécharger le CV (PDF)",
        "pdf_court": "renaud-zert-cv.pdf",
        "pdf_long": "renaud-zert-cv-complet.pdf",
        "faits": {"base": "Basé", "mobilite": "Mobilité", "langues": "Langues",
                  "statut": "Statut", "disponible": "Disponible"},
        "statuts": {"stage": "Stage", "employeur": "Employeur (ESN)",
                    "mission": "Mission pour l'ESN", "independant": "Indépendant"},
        "champs": {"client": "Client", "mission": "Mission", "enjeu": "Enjeu",
                   "role": "Rôle", "technos": "Technos", "plu": "Ce qui m'a plu"},
        "courte": "Version courte",
        "longue": "Version longue",
        "historique": "Ce CV est un dépôt git : son historique raconte mon parcours.",
        "historique_lien": "Voir l'historique",
        "sources": "Sources du site",
        "maj": "Mis à jour le {date}.",
        "autre_langue": "English",
    },
    "en": {
        "locale": "en_US",
        "mois": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct",
                 "Nov", "Dec"],
        "mois_long": ["January", "February", "March", "April", "May", "June", "July",
                      "August", "September", "October", "November", "December"],
        "aujourdhui": "present",
        "nav": ["Timeline", "Profile", "Skills", "Experience", "Education and languages"],
        "pdf": "Download résumé (PDF)",
        "pdf_court": "renaud-zert-cv-en.pdf",
        "pdf_long": "renaud-zert-cv-en-full.pdf",
        "faits": {"base": "Based in", "mobilite": "Open to", "langues": "Languages",
                  "statut": "Status", "disponible": "Available"},
        "statuts": {"stage": "Internship", "employeur": "Employer (consulting firm)",
                    "mission": "Consulting assignment", "independant": "Freelance"},
        "champs": {"client": "Client", "mission": "Assignment", "enjeu": "Challenge",
                   "role": "Role", "technos": "Stack", "plu": "What I enjoyed"},
        "courte": "Short version",
        "longue": "Full version",
        "historique": "This résumé is a Git repository: its history tells my career story.",
        "historique_lien": "See the history",
        "sources": "Source code",
        "maj": "Updated on {date}.",
        "autre_langue": "Français",
    },
}
CHAMPS = ["client", "mission", "enjeu", "role", "technos", "plu"]
CLASSES_STATUT = {"stage": "st", "employeur": "emp", "mission": "sa", "independant": "in"}


def esc(texte):
    return html.escape(texte or "")


def lire(chemin):
    """En-tête « clé: valeur » entre deux lignes ---, puis le corps Markdown."""
    texte = chemin.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta, corps = {}, texte
    if texte.startswith("---\n"):
        fin = texte.index("\n---", 3)
        for ligne in texte[4:fin].splitlines():
            if ligne.strip() and not ligne.lstrip().startswith("#"):
                cle, _, valeur = ligne.partition(":")
                meta[cle.strip()] = valeur.strip()
        corps = texte[texte.index("\n", fin + 1) + 1:] if "\n" in texte[fin + 1:] else ""
    return meta, corps


def en_ligne(texte):
    """Markdown d'une ligne : **gras**, *italique*, [lien](https://…)."""
    t = esc(texte)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)

    def lien(m):
        adresse = m.group(2)
        if not re.match(r"(https?://|mailto:|#|/)", adresse):
            return m.group(0)
        return f'<a href="{adresse}">{m.group(1)}</a>'

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lien, t)


def blocs(corps):
    """Découpe le Markdown en titres (##), paragraphes et listes (- )."""
    sortie, para, liste = [], [], []

    def fermer_para():
        if para:
            sortie.append(("p", " ".join(para)))
            para.clear()

    def fermer_liste():
        if liste:
            sortie.append(("ul", list(liste)))
            liste.clear()

    for ligne in corps.splitlines():
        s = ligne.strip()
        if not s:
            fermer_para()
            fermer_liste()
        elif s.startswith("## "):
            fermer_para()
            fermer_liste()
            sortie.append(("h", s[3:].strip()))
        elif s.startswith(("- ", "* ", "• ")):
            fermer_para()
            liste.append(s[2:].strip())
        elif liste and ligne[:1] in (" ", "\t"):
            liste[-1] += " " + s
        else:
            fermer_liste()
            para.append(s)
    fermer_para()
    fermer_liste()
    return sortie


def rendu(liste_blocs, premiere_classe=None):
    morceaux, premier = [], True
    for genre, contenu in liste_blocs:
        if genre == "h":
            morceaux.append(f"<h3>{en_ligne(contenu)}</h3>")
        elif genre == "ul":
            morceaux.append("<ul>" + "".join(f"<li>{en_ligne(x)}</li>" for x in contenu) + "</ul>")
        else:
            classe = ""
            if premier and premiere_classe:
                classe = f' class="{premiere_classe}"'
            elif re.match(r"\*\*(Environnement|Environment|Stack)\b", contenu):
                classe = ' class="env"'
            morceaux.append(f"<p{classe}>{en_ligne(contenu)}</p>")
            premier = False
    return "\n".join(morceaux)


def sections(corps):
    """{titre: blocs} ; le texte avant le premier ## est rangé sous ''."""
    resultat, courant = {"": []}, ""
    for bloc in blocs(corps):
        if bloc[0] == "h":
            courant = bloc[1]
            resultat[courant] = []
        else:
            resultat[courant].append(bloc)
    return resultat


def mois(valeur):
    annee, _, m = valeur.partition("-")
    return int(annee), int(m or 1)


def periode(debut, fin, t):
    m = t["mois"]
    (a1, m1) = debut
    if fin is None:
        return f"{m[m1 - 1]} {a1} – {t['aujourdhui']}"
    (a2, m2) = fin
    if a1 == a2:
        return f"{m[m1 - 1]} {a1}" if m1 == m2 else f"{m[m1 - 1]} – {m[m2 - 1]} {a2}"
    return f"{m[m1 - 1]} {a1} – {m[m2 - 1]} {a2}"


def charger_experiences(dossier, t):
    xps = []
    for chemin in sorted((dossier / "experiences").glob("*.md")):
        meta, corps = lire(chemin)
        x = dict(meta)
        x["id"] = chemin.stem
        x["corps"] = corps
        x["debut"] = mois(meta["debut"])
        x["fin"] = mois(meta["fin"]) if meta.get("fin") else None
        x["ligne"] = meta.get("ligne") or meta["entreprise"]
        x["periode"] = periode(x["debut"], x["fin"], t)
        xps.append(x)
    return xps


def index_mois(a, m, origine):
    return (a - origine) * 12 + (m - 1)


def frise(xps, t):
    """La frise : une ligne par employeur (premier début d'abord), à l'échelle."""
    aujourd = datetime.date.today()
    origine = min(x["debut"][0] for x in xps)
    fins = []
    for x in xps:
        a, m = x["fin"] or (aujourd.year, aujourd.month)
        fins.append(index_mois(a, m, origine) + 1)
    annees = -(-max(fins) // 12)
    total = annees * 12
    regles = [f".tr{{background-size:calc(100% / {annees}) 100%}}"]
    graduations = []
    for i in range(annees):
        regles.append(f".k{i}{{left:{i / annees * 100:.3f}%}}")
        classes = f"k{i}" + (" ev" if i % 2 else "") + (" q4" if i % 4 else "")
        graduations.append(f'<span class="{classes}">{origine + i}</span>')
    lignes = {}
    for x in sorted(xps, key=lambda x: x["debut"]):
        lignes.setdefault(x["ligne"], []).append(x)
    rangs = []
    n = 0
    for nom, membres in lignes.items():
        barres = []
        for x in membres:
            d = index_mois(*x["debut"], origine)
            a, m = x["fin"] or (aujourd.year, aujourd.month)
            f = index_mois(a, m, origine) + 1
            regles.append(f".f{n}{{left:{d / total * 100:.3f}%;width:{(f - d) / total * 100:.3f}%}}")
            classe = CLASSES_STATUT.get(x.get("statut"), "in")
            titre = esc(f"{x['entreprise']}, {x['periode']}")
            barres.append(f'<a class="bar {classe} f{n}" href="#{x["id"]}" title="{titre}" '
                          f'aria-label="{titre}"></a>')
            n += 1
        rangs.append(f'<div class="row"><a class="n" href="#{membres[0]["id"]}">{esc(nom)}</a>'
                     f'<span class="tr">{"".join(barres)}</span></div>')
    presents = [s for s in CLASSES_STATUT if any(x.get("statut") == s for x in xps)]
    legende = "".join(f'<span><i class="{CLASSES_STATUT[s]}"></i>{esc(t["statuts"][s])}</span>'
                      for s in presents)
    html_frise = (f'<p class="key">{legende}</p>'
                  f'<div class="ticks" aria-hidden="true"><span></span><div class="t">'
                  f'{"".join(graduations)}</div></div>' + "\n".join(rangs))
    return html_frise, "\n".join(regles) + "\n"


def experience(x, t):
    court = "".join(f"<dt>{esc(t['champs'][c])}</dt><dd>{en_ligne(x[c])}</dd>"
                    for c in CHAMPS if x.get(c))
    classe = {"independant": " ind", "stage": " sta"}.get(x.get("statut"), "")
    meta = ", ".join(v for v in (x.get("intitule"), x.get("contrat"), x.get("lieu")) if v)
    return f'''<article class="xp{classe}" id="{x['id']}">
  <div class="yr"><b>{x['debut'][0]}</b><span>{esc(x['periode'])}</span></div>
  <div class="bd">
    <h3>{esc(x['entreprise'])}</h3>
    <p class="meta">{esc(meta)}</p>
    <dl class="court">{court}</dl>
    <div class="long">
{rendu(blocs(x['corps']), premiere_classe='ld')}
    </div>
  </div>
</article>'''


def profil(corps):
    parties = sections(corps)
    intro = parties.pop("")
    morceaux = []
    for i, (genre, contenu) in enumerate(intro):
        classe = ' class="lead"' if i == 0 else ""
        morceaux.append(f"<p{classe}>{en_ligne(contenu)}</p>" if genre == "p" else rendu([(genre, contenu)]))
    gauche = "\n".join(morceaux)
    droite = []
    for titre, contenu in parties.items():
        items = []
        for genre, valeur in contenu:
            if genre != "ul":
                continue
            for item in valeur:
                m = re.match(r"\*\*(.+?)\*\*\s*(.*)", item)
                items.append(f"<li><b>{en_ligne(m.group(1))}</b>{en_ligne(m.group(2))}</li>" if m
                             else f"<li>{en_ligne(item)}</li>")
        droite.append(f'<h3 class="apt">{en_ligne(titre)}</h3><ul class="apport">{"".join(items)}</ul>')
    return f'<div class="two"><div>{gauche}</div><div>{"".join(droite)}</div></div>'


def competences(meta, corps):
    principales = [p.strip() for p in meta.get("principales", "").split(",") if p.strip()]
    ligne = ' <span>/</span> '.join(esc(p) for p in principales)
    familles = []
    for titre, contenu in sections(corps).items():
        if not titre:
            continue
        texte = " ".join(en_ligne(v) for g, v in contenu if g == "p")
        familles.append(f"<div><h3>{en_ligne(titre)}</h3><p>{texte}</p></div>")
    return f'<p class="main">{ligne}</p><div class="sk">{"".join(familles)}</div>'


def formation(corps):
    colonnes = [f"<div>{f'<h3>{en_ligne(titre)}</h3>' if titre else ''}{rendu(contenu)}</div>"
                for titre, contenu in sections(corps).items() if contenu]
    return f'<div class="two">{"".join(colonnes)}</div>'


def date_longue(jour, t):
    mois = t["mois_long"][jour.month - 1]
    if t["locale"] == "en_US":
        return f"{mois} {jour.day}, {jour.year}"
    return f"{jour.day} {mois} {jour.year}"


def construire_langue(langue, sortie, gabarit, langues_presentes):
    t = TEXTES[langue]
    dossier = RACINE / langue
    racine_langue = langue == LANGUES[0]
    cible = sortie if racine_langue else sortie / langue
    cible.mkdir(parents=True, exist_ok=True)
    base = "" if racine_langue else "../"
    chemin_url = "/" if racine_langue else f"/{langue}/"

    p, corps_profil = lire(dossier / "profil.md")
    c, corps_comp = lire(dossier / "competences.md")
    _, corps_form = lire(dossier / "formation.md")
    xps = charger_experiences(dossier, t)
    html_frise, css_frise = frise(xps, t)
    (cible / "frise.css").write_text(css_frise, encoding="utf-8")

    faits = "".join(f"<dt>{esc(libelle)}</dt><dd>{en_ligne(p[cle])}</dd>"
                    for cle, libelle in t["faits"].items() if p.get(cle))
    autres = [l for l in langues_presentes if l != langue]
    lien_langue = ""
    alternates = []
    for l in langues_presentes:
        alternates.append(f'<link rel="alternate" hreflang="{l}" href="{URL}{"/" if l == LANGUES[0] else f"/{l}/"}">')
    if autres:
        autre = autres[0]
        href = f"{base}{'' if autre == LANGUES[0] else autre + '/'}" or "./"
        lien_langue = f'<a class="btn" href="{href}" hreflang="{autre}" lang="{autre}">{esc(t["autre_langue"])}</a>'

    nav = "".join(f'<a href="#{ancre}">{esc(libelle)}</a>' for ancre, libelle in
                  zip(["parcours", "profil", "competences", "experiences", "formation"], t["nav"]))
    valeurs = {
        "lang": langue,
        "base": base,
        "titre_page": esc(f"{p['nom']}, {p['titre']}"),
        "description": esc(p.get("description", "")),
        "url": f"{URL}{chemin_url}",
        "url_racine": URL,
        "locale": t["locale"],
        "alternates": "\n".join(alternates),
        "nom": esc(p["nom"]),
        "titre": esc(p["titre"]),
        "faits": faits,
        "pdf": esc(t["pdf"]),
        "pdf_court": t["pdf_court"],
        "pdf_long": t["pdf_long"],
        "linkedin": esc(p["linkedin"]),
        "github": esc(p["github"]),
        "email": esc(p["email"]),
        "contact_imprime": esc(f"{p['email']}   {DOMAINE}   "
                               f"{p['linkedin'].split('://')[-1].removeprefix('www.').rstrip('/')}   "
                               f"{p['github'].split('://')[-1]}"),
        "lien_langue": lien_langue,
        "nav": nav,
        "titre_frise": esc(p.get("frise", "")),
        "frise": html_frise,
        "t_profil": esc(t["nav"][1]),
        "profil": profil(corps_profil),
        "t_competences": esc(t["nav"][2]),
        "competences": competences(c, corps_comp),
        "t_experiences": esc(t["nav"][3]),
        "courte": esc(t["courte"]),
        "longue": esc(t["longue"]),
        "experiences": "\n".join(experience(x, t) for x in
                                 sorted(xps, key=lambda x: x["debut"], reverse=True)),
        "t_formation": esc(t["nav"][4]),
        "formation": formation(corps_form),
        "historique": esc(t["historique"]),
        "historique_lien": esc(t["historique_lien"]),
        "depot": DEPOT,
        "sources": esc(t["sources"]),
        "maj": esc(t["maj"].format(date=date_longue(datetime.date.today(), t))),
    }
    (cible / "index.html").write_text(gabarit.substitute(valeurs), encoding="utf-8")
    prefixe = "" if racine_langue else f"{langue}/"
    return [(f"{prefixe}index.html", f"{prefixe}{t['pdf_court']}"),
            (f"{prefixe}index.html?version=longue", f"{prefixe}{t['pdf_long']}")]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sortie", default=str(RACINE / "_site"))
    sortie = Path(parser.parse_args().sortie).resolve()
    if sortie.exists():
        shutil.rmtree(sortie)
    shutil.copytree(RACINE / "site", sortie, ignore=shutil.ignore_patterns("gabarit.html"))
    gabarit = string.Template((RACINE / "site" / "gabarit.html").read_text(encoding="utf-8"))
    presentes = [l for l in LANGUES if (RACINE / l / "profil.md").exists()]
    a_imprimer = []
    for langue in presentes:
        a_imprimer += construire_langue(langue, sortie, gabarit, presentes)
    (sortie / "CNAME").write_text(DOMAINE + "\n", encoding="utf-8")
    (sortie / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\n",
                                       encoding="utf-8")
    adresses = "".join(f"<url><loc>{URL}{'/' if l == LANGUES[0] else f'/{l}/'}</loc></url>"
                       for l in presentes)
    (sortie / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{adresses}</urlset>\n',
        encoding="utf-8")
    # Liste lue par outils/pdf.sh, puis supprimée par lui.
    (sortie / ".a-imprimer").write_text("".join(f"{a}\t{b}\n" for a, b in a_imprimer), encoding="utf-8")
    print(f"Site écrit dans {sortie} ({', '.join(presentes)})")


if __name__ == "__main__":
    main()
