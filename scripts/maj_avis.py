#!/usr/bin/env python3
"""Met a jour la note et le nombre d'avis Google affiches sur le site.

Utilisation :
  python3 scripts/maj_avis.py 82 5.0        valeurs donnees a la main
  python3 scripts/maj_avis.py               valeurs lues sur Google (Places API)

Pour la lecture automatique, definir la variable GOOGLE_PLACES_API_KEY
(et si possible GOOGLE_PLACE_ID). Sans cle, ou si Google ne repond pas,
le script ne change rien et le site garde les derniers chiffres connus.
"""
import glob
import json
import os
import re
import sys
import urllib.request
from datetime import date

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECHERCHE = "Orezia group Tanger"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def lire_google():
    cle = os.environ.get("GOOGLE_PLACES_API_KEY", "").strip()
    if not cle:
        print("Pas de cle GOOGLE_PLACES_API_KEY, aucun changement.")
        return None
    place_id = os.environ.get("GOOGLE_PLACE_ID", "").strip()
    entetes = {"X-Goog-Api-Key": cle, "Content-Type": "application/json"}
    if place_id:
        req = urllib.request.Request(
            "https://places.googleapis.com/v1/places/" + place_id,
            headers=dict(entetes, **{"X-Goog-FieldMask": "id,displayName,rating,userRatingCount"}))
        lieu = json.load(urllib.request.urlopen(req, timeout=30))
    else:
        corps = json.dumps({"textQuery": RECHERCHE}).encode()
        req = urllib.request.Request(
            "https://places.googleapis.com/v1/places:searchText", data=corps,
            headers=dict(entetes, **{"X-Goog-FieldMask": "places.id,places.displayName,places.rating,places.userRatingCount"}))
        lieux = json.load(urllib.request.urlopen(req, timeout=30)).get("places", [])
        lieux = [p for p in lieux if "orezia" in p.get("displayName", {}).get("text", "").lower()]
        if not lieux:
            print("Fiche Orezia introuvable, aucun changement.")
            return None
        lieu = lieux[0]
        print("Place ID trouve :", lieu.get("id"))
    nb, note = lieu.get("userRatingCount"), lieu.get("rating")
    if not isinstance(nb, int) or nb <= 0 or not isinstance(note, (int, float)):
        print("Reponse Google incomplete, aucun changement.")
        return None
    return nb, float(note)


def tamyiz_ar(nb):
    """Accord du mot تقييم apres un nombre."""
    r = nb % 100
    if 3 <= r <= 10:
        return "تقييمات"
    if r >= 11:
        return "تقييماً"
    return "تقييم"


def appliquer(nb, note):
    note_txt = f"{note:.1f}".replace(".", ",")            # 5,0
    note_court = note_txt[:-2] if note_txt.endswith(",0") else note_txt  # 5 ou 4,9
    mot_ar = tamyiz_ar(nb)
    mois = f"{MOIS[date.today().month - 1]} {date.today().year}"
    regles = [
        # Badge francais : etiquette lue par les lecteurs d'ecran puis texte visible
        (r"Note de [\d,]+ sur 5 sur Google, (?:plus de )?\d+ avis",
         f"Note de {note_court} sur 5 sur Google, {nb} avis"),
        (r"[\d,]+ sur Google · (?:plus de )?\d+ avis clients",
         f"{note_txt} sur Google · {nb} avis clients"),
        # Badge arabe
        (r"تقييم [\d,]+ من 5 على Google، (?:أكثر من )?\d+ (?:تقييماً|تقييمات|تقييم)",
         f"تقييم {note_court} من 5 على Google، {nb} {mot_ar}"),
        (r"[\d,]+ على Google · (?:أكثر من )?\d+ (?:تقييماً|تقييمات|تقييم)",
         f"{note_txt} على Google · {nb} {mot_ar}"),
        # Badge anglais (en.html)
        (r"rated [\d.]+ out of 5 on Google, \d+ reviews",
         f"rated {note_court.replace(',', '.')} out of 5 on Google, {nb} reviews"),
        (r"[\d.]+ on Google · \d+ customer reviews",
         f"{note_txt.replace(',', '.')} on Google · {nb} customer reviews"),
        # llms.txt
        (r"note [\d,]+ sur (?:plus de )?\d+ avis \([^)]*\)",
         f"note {note_txt} sur {nb} avis ({mois})"),
    ]
    fichiers = glob.glob(os.path.join(RACINE, "*.html")) + glob.glob(os.path.join(RACINE, "**", "*.html"), recursive=True)
    fichiers = sorted(set(fichiers)) + [os.path.join(RACINE, "llms.txt")]
    modifies = 0
    for f in fichiers:
        if not os.path.exists(f):
            continue
        texte = open(f, encoding="utf-8").read()
        nouveau = texte
        for motif, rempl in regles:
            nouveau = re.sub(motif, rempl, nouveau)
        if nouveau != texte:
            open(f, "w", encoding="utf-8").write(nouveau)
            modifies += 1
    print(f"{nb} avis, note {note_txt} : {modifies} fichier(s) mis a jour.")


def main():
    if len(sys.argv) >= 2:
        nb = int(sys.argv[1])
        note = float(sys.argv[2].replace(",", ".")) if len(sys.argv) >= 3 else 5.0
    else:
        try:
            res = lire_google()
        except Exception as e:  # le site ne doit jamais casser a cause de Google
            print("Erreur Google :", e, "- aucun changement.")
            return
        if not res:
            return
        nb, note = res
    appliquer(nb, note)


if __name__ == "__main__":
    main()
