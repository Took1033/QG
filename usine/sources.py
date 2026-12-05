"""Sources des plans : Pexels (gratuit, licence commerciale) ou Runway API (IA payante, plafonnée)."""
import json, os, time, urllib.parse, urllib.request

def _get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=120) as r:
        return json.load(r)

def _post(url, corps, headers):
    req = urllib.request.Request(url, data=json.dumps(corps).encode(), headers={**headers, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def telecharger(url, dst):
    urllib.request.urlretrieve(url, dst); return dst

# ---------- Pexels ----------
def pexels(requete, dst, deja=(), min_duree=5):
    """Cherche une vidéo verticale, prend le fichier 720x1280 (ou le plus proche). Renvoie (chemin, id, page)."""
    h = {"Authorization": os.environ["PEXELS_API_KEY"]}
    q = urllib.parse.urlencode({"query": requete, "orientation": "portrait", "per_page": 15, "size": "medium"})
    for v in _get(f"https://api.pexels.com/videos/search?{q}", h).get("videos", []):
        if v["id"] in deja or v.get("duration", 0) < min_duree: continue
        fichiers = sorted([f for f in v["video_files"] if f.get("height") and f["height"] >= 1280],
                          key=lambda f: f["height"])
        if not fichiers: continue
        return telecharger(fichiers[0]["link"], dst), v["id"], v["url"]
    raise RuntimeError(f"Pexels : rien de vertical pour « {requete} »")

# ---------- Runway API (Kling 3.0 Pro, Veo 3.1 Fast, Gen-4.5…) ----------
RW = "https://api.dev.runwayml.com/v1"
def _rw_h():
    return {"Authorization": f"Bearer {os.environ['RUNWAYML_API_SECRET']}", "X-Runway-Version": "2024-11-06"}

def _attendre(tache_id, max_s=900):
    t0 = time.time()
    while time.time() - t0 < max_s:
        t = _get(f"{RW}/tasks/{tache_id}", _rw_h())
        if t["status"] == "SUCCEEDED": return t["output"][0]
        if t["status"] in ("FAILED", "CANCELLED"): raise RuntimeError(f"Runway : {t.get('failure')}")
        time.sleep(8)
    raise TimeoutError("Runway : trop long")

def runway(prompt, dst, modele=None, duree=5):
    """Image de départ (gen4_image) puis animation (image_to_video). Coût ≈ 0,12 $/s en kling3.0_pro."""
    modele = modele or os.environ.get("RUNWAY_MODELE", "kling3.0_pro")
    img = _attendre(_post(f"{RW}/text_to_image", {"model": "gen4_image", "promptText": prompt[:1000],
                                                   "ratio": "1080:1920"}, _rw_h())["id"])
    vid = _attendre(_post(f"{RW}/image_to_video", {"model": modele, "promptImage": img, "promptText": prompt[:1000],
                                                    "ratio": os.environ.get("RUNWAY_RATIO", "720:1280"),
                                                    "duration": duree}, _rw_h())["id"])
    return telecharger(vid, dst)
