#!/usr/bin/env python3
"""Montage d'un Reel 9:16 (1080x1920, 30 i/s) à partir d'un plan JSON.

Plan JSON :
{
  "sortie": "reel.mp4",
  "plans": [ {"src": "a.mp4", "debut": 0, "duree": 5, "vitesse": 1.0,
              "texte": "Une graine rare", "luminosite": 0.0} , ... ],
  "fin": {"titre": "Pollen Rare", "sous_titre": "graines rares · précommande", "duree": 3,
          "fond": "src.mp4", "fond_debut": 0},
  "musique": "musique.mp3" | "synthe" | null,
  "voix": "voix.mp3" | null,
  "police": "/chemin/Inter-Bold.otf"
}
Usage : python montage.py plan.json
"""
import json, os, subprocess, sys, tempfile

W, H, FPS, XF = 1080, 1920, 30, 0.4  # XF = durée du fondu enchaîné

def run(cmd):
    subprocess.run(cmd, check=True)

def esc(t):
    return (t or "").replace("\\", "\\\\").replace(":", r"\:").replace("'", "’").replace("%", r"\%")

def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    w, h = o.strip().split(",")[:2]
    return int(w), int(h)

def cadre():
    # recadrage centre en 9:16 quel que soit le format source
    return (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1")

def texte_filtre(txt, police, y="h*0.60", taille=72, debut=0.35, d=None):
    if not txt: return ""
    lignes = txt.split("\n")
    f = []
    for i, l in enumerate(lignes):
        yy = f"({y})+{i}*{int(taille*1.25)}"
        f.append(f"drawtext=fontfile='{police}':text='{esc(l)}':fontsize={taille}:fontcolor=white:"
                 f"shadowcolor=black@0.5:shadowx=0:shadowy=2:box=1:boxcolor=black@0.38:boxborderw=22:x=(w-text_w)/2:y={yy}:"
                 f"alpha='if(lt(t,{debut}),0,if(lt(t,{debut}+0.4),(t-{debut})/0.4,1))'")
    return "," + ",".join(f)

def plan_clip(p, police, dst):
    v = float(p.get("vitesse", 1.0))
    src_d = float(p["duree"]) * v
    lum = float(p.get("luminosite", 0.0))
    vf = f"setpts=PTS/{v}," + cadre() + f",fps={FPS}"
    if lum: vf += f",eq=brightness={lum}:contrast={1+abs(lum)}"
    vf += ",format=yuv420p" + texte_filtre(p.get("texte"), police, y=p.get("y", "h*0.60"))
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(p.get("debut", 0)), "-t", str(src_d), "-i", p["src"],
         "-vf", vf, "-an", "-t", str(p["duree"]), "-c:v", "libx264", "-preset", "medium", "-crf", "19", dst])

def carte_fin(fin, police, dst):
    d = float(fin.get("duree", 3))
    t1 = esc(fin.get("titre", "")); t2 = esc(fin.get("sous_titre", "")); t3 = esc(fin.get("ligne3", ""))
    base = (f"drawtext=fontfile='{police}':text='{t1}':fontsize=110:fontcolor=white:x=(w-text_w)/2:y=h*0.42,"
            f"drawtext=fontfile='{police}':text='{t2}':fontsize=54:fontcolor=white@0.9:x=(w-text_w)/2:y=h*0.42+150,"
            f"drawtext=fontfile='{police}':text='{t3}':fontsize=48:fontcolor=white@0.8:x=(w-text_w)/2:y=h*0.42+230")
    if fin.get("fond"):
        vf = cadre() + f",fps={FPS},boxblur=18:2,eq=brightness=-0.18,format=yuv420p," + base
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(fin.get("fond_debut", 0)), "-t", str(d), "-i", fin["fond"],
             "-vf", vf, "-an", "-t", str(d), "-c:v", "libx264", "-crf", "19", dst])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x0b1d26:s={W}x{H}:r={FPS}:d={d}",
             "-vf", "format=yuv420p," + base, "-c:v", "libx264", "-crf", "19", dst])

def synthe(dst, d):
    # nappe douce (accord Do maj7 / La min7) générée localement : libre de droits par construction
    expr = ("0.06*sin(2*PI*130.81*t)+0.05*sin(2*PI*164.81*t)+0.045*sin(2*PI*196*t)+0.035*sin(2*PI*246.94*t)")
    expr2 = ("0.06*sin(2*PI*110*t)+0.05*sin(2*PI*130.81*t)+0.045*sin(2*PI*164.81*t)+0.035*sin(2*PI*196*t)")
    half = d / 2
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={half}",
         "-f", "lavfi", "-i", f"aevalsrc='{expr2}':s=44100:d={half}",
         "-filter_complex",
         f"[0][1]acrossfade=d=2[a];[a]tremolo=f=0.25:d=0.3,lowpass=f=1800,aecho=0.8:0.7:120|240:0.35|0.25,"
         f"afade=t=in:d=1.5,afade=t=out:st={d-2}:d=2,volume=1.6[o]",
         "-map", "[o]", "-ac", "2", "-c:a", "aac", "-b:a", "160k", dst])

def main(plan_path):
    P = json.load(open(plan_path, encoding="utf-8"))
    police = P.get("police", "/usr/share/fonts/opentype/inter/Inter-Bold.otf")
    tmp = tempfile.mkdtemp(prefix="reel_")
    clips, durees = [], []
    for i, p in enumerate(P["plans"]):
        c = os.path.join(tmp, f"p{i:02d}.mp4"); plan_clip(p, police, c); clips.append(c); durees.append(float(p["duree"]))
    if P.get("fin"):
        c = os.path.join(tmp, "fin.mp4"); carte_fin(P["fin"], police, c); clips.append(c); durees.append(float(P["fin"].get("duree", 3)))
    # fondus enchaînés
    inputs, fc, last, off = [], [], "[0:v]", 0.0
    for c in clips: inputs += ["-i", c]
    for i in range(1, len(clips)):
        off += durees[i-1] - XF
        out = f"[v{i}]"
        fc.append(f"{last}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}{out}")
        last = out
    total = sum(durees) - XF * (len(clips) - 1)
    video = os.path.join(tmp, "video.mp4")
    if len(clips) > 1:
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", last,
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", video])
    else:
        video = clips[0]
    audio = None
    if P.get("musique") == "synthe":
        audio = os.path.join(tmp, "musique.m4a"); synthe(audio, total)
    elif P.get("musique"):
        audio = P["musique"]
    sortie = P.get("sortie", "reel.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", video]
    if audio and P.get("voix"):
        cmd += ["-i", audio, "-i", P["voix"], "-filter_complex",
                "[1:a]volume=0.35[m];[2:a]volume=1.0[v];[m][v]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]"]
    elif audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    cmd += ["-t", f"{total:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", sortie]
    run(cmd)
    print(json.dumps({"sortie": sortie, "duree_s": round(total, 1)}))

if __name__ == "__main__":
    main(sys.argv[1])
