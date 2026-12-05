"""Contrôle qualité par vision Claude : 6 images par plan, rejet si mains/visages déformés, texte parasite, logo tiers."""
import glob, os, subprocess, tempfile
from claude_api import appel, json_de, image_bloc

CONSIGNE = """Tu contrôles un plan vidéo destiné à Instagram pour la marque {marque}. Voici 6 images extraites.
Rejette si : doigts en trop ou mains déformées, visage incohérent, texte ou filigrane parasite, logo d'une marque tierce lisible,
image floue ou sombre au point d'être inutilisable, contenu hors sujet ({style}).
Réponds en JSON : {{"ok": true|false, "note": 0-10, "defauts": ["..."]}}"""

def images(video, n=6):
    d = tempfile.mkdtemp()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                               capture_output=True, text=True).stdout)
    for i in range(n):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur*(i+0.5)/n:.2f}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=360:-2", f"{d}/f{i}.jpg"], check=True)
    return sorted(glob.glob(f"{d}/f*.jpg"))

def juger(video, marque, style):
    contenu = [image_bloc(p) for p in images(video)] + [{"type": "text", "text": CONSIGNE.format(marque=marque, style=style)}]
    return json_de(appel([{"role": "user", "content": contenu}], max_tokens=600))
