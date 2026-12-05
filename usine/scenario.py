"""Écrit le scénario d'un Reel (25-35 s, 5-6 plans) avec Claude, en tenant compte des refus passés."""
import json
from claude_api import appel, json_de

SYSTEME = """Tu es Echo, directrice vidéo des marques de Brice. Tu écris des Reels Instagram verticaux de 25 à 35 s, en français,
qui donnent envie sans mentir. Règles absolues : aucune promesse de résultat, aucun lieu affirmé si la vidéo n'y a pas été tournée,
textes courts (6 mots max par plan), un crochet fort dans les 2 premières secondes, une carte de fin avec la marque."""

def ecrire(marque, cfg, sujet="", refus=None, mode="stock"):
    refus_txt = "\n".join(f"- {r}" for r in (refus or [])) or "aucun"
    consigne = f"""Marque : {cfg['nom']} (@{cfg['compte']})
Style imposé : {cfg['style']}
Interdits : {', '.join(cfg['interdits'])}
Refus passés de Brice (ne jamais refaire) :
{refus_txt}
Sujet souhaité : {sujet or 'au choix, de saison (décembre)'}
Mode de production : {mode} ({'vidéos réelles Pexels' if mode == 'stock' else 'plans IA générés par Runway, sauf mains en gros plan → stock'})

Réponds en JSON strict :
{{"titre": "...", "legende": "légende Instagram 2-3 phrases + 3 à 6 hashtags",
  "plans": [{{"source": "stock|ia", "requete": "recherche Pexels en anglais (si stock)",
             "prompt": "prompt vidéo en anglais, caméra, lumière, 5 s (si ia)", "duree": 4.5, "texte": "texte FR à l'écran"}}]}}
5 ou 6 plans, durées entre 4 et 6 s."""
    return json_de(appel([{"role": "user", "content": consigne}], SYSTEME))

if __name__ == "__main__":
    import sys
    cfg = json.load(open("usine/marques.json"))[sys.argv[1]]
    print(json.dumps(ecrire(sys.argv[1], cfg), ensure_ascii=False, indent=1))
