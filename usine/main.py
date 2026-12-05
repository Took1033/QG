#!/usr/bin/env python3
"""Usine à Reels : scénario (Claude) → plans (Pexels ou Runway) → contrôle qualité (Claude vision) → montage ffmpeg
→ sorties/ : <id>.mp4, <id>.jpg (aperçu Studio), <id>.json (fiche pour le Studio d'Echo et Metricool).
Usage : python usine/main.py --marque pollenrare --nombre 2 --mode stock --sujet "semis d'hiver"
"""
import argparse, datetime as dt, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import scenario, sources, qualite, montage

ICI = os.path.dirname(__file__)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

def prochains_creneaux(horaires, n, depuis=None):
    depuis = depuis or dt.datetime.now()
    res, d = [], depuis.date() + dt.timedelta(days=1)
    while len(res) < n:
        for h in horaires:
            j, hh = h.split()
            if JOURS[d.weekday()] == j:
                res.append(f"{d.isoformat()}T{hh}:00+01:00")
        d += dt.timedelta(days=1)
    return res[:n]

def produire(marque, cfg, sujet, mode, refus, date_prevue, num, sortie, budget_ia):
    sc = scenario.ecrire(marque, cfg, sujet, refus, mode)
    tmp = os.path.join(sortie, "tmp"); os.makedirs(tmp, exist_ok=True)
    rid = f"{cfg.get('prefixe', marque[:2])}-usine-{dt.date.today().strftime('%Y%m%d')}-{num}"
    plans, credits, controles, deja = [], [], [], set()
    for i, p in enumerate(sc["plans"]):
        dst = os.path.join(tmp, f"{rid}-{i}.mp4")
        for essai in range(2):  # 1 nouveau rendu maximum
            if p.get("source") == "ia" and mode == "ia" and budget_ia[0] > 0:
                sources.runway(p["prompt"], dst); budget_ia[0] -= 1; origine = "Runway " + os.environ.get("RUNWAY_MODELE", "kling3.0_pro")
            else:
                req = p.get("requete") or cfg["requetes_stock"][i % len(cfg["requetes_stock"])]
                _, vid, page = sources.pexels(req, dst, deja); deja.add(vid); origine = page
            verdict = qualite.juger(dst, cfg["nom"], cfg["style"]) if os.environ.get("ANTHROPIC_API_KEY") else {"ok": True}
            controles.append({"plan": i, "essai": essai, **verdict})
            if verdict.get("ok"): break
        credits.append(origine)
        plans.append({"src": dst, "debut": 0.5, "duree": float(p.get("duree", 5)), "texte": p.get("texte", "")})
    mp4 = os.path.join(sortie, f"{rid}.mp4")
    pj = os.path.join(tmp, f"{rid}.plan.json")
    json.dump({"sortie": mp4, "musique": "synthe", "plans": plans, "fin": {**cfg["fin"], "duree": 3.5}}, open(pj, "w"), ensure_ascii=False)
    montage.main(pj)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-i", mp4, "-frames:v", "1", "-vf", "scale=270:480", "-q:v", "6",
                    os.path.join(sortie, f"{rid}.jpg")], check=True)
    duree = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                 capture_output=True, text=True).stdout)
    fiche = {"id": rid, "compte": cfg["compte"], "blogId": cfg["blogId"], "date_prevue": date_prevue,
             "duree_s": round(duree), "style": f"{mode} · {sc.get('titre','')}", "legende": sc["legende"],
             "statut": "a_valider", "sources": credits, "controle_qualite": controles}
    json.dump(fiche, open(os.path.join(sortie, f"{rid}.json"), "w"), ensure_ascii=False, indent=1)
    return fiche

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--marque", default="toutes"); a.add_argument("--nombre", type=int, default=2)
    a.add_argument("--mode", default="stock", choices=["stock", "ia"]); a.add_argument("--sujet", default="")
    a.add_argument("--sortie", default="sorties")
    p = a.parse_args()
    marques = json.load(open(os.path.join(ICI, "marques.json"), encoding="utf-8"))
    refus = json.load(open("refus.json", encoding="utf-8")) if os.path.exists("refus.json") else {}
    os.makedirs(p.sortie, exist_ok=True)
    budget_ia = [int(os.environ.get("MAX_PLANS_IA", "12"))]  # plafond de plans IA par exécution
    cibles = list(marques) if p.marque == "toutes" else [p.marque]
    fiches = []
    for m in cibles:
        for k, date in enumerate(prochains_creneaux(marques[m]["horaires"], p.nombre), 1):
            fiches.append(produire(m, marques[m], p.sujet, p.mode, refus.get(m, []), date, k, p.sortie, budget_ia))
    json.dump(fiches, open(os.path.join(p.sortie, "lot.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps([f["id"] for f in fiches]))
