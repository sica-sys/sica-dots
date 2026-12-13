#!/usr/bin/env python3
"""✂️ Coupe les pauses (Super+Maj+*) d'une vidéo de démo : DemoCoupe.py VIDEO PAUSES.txt
PAUSES = une ligne « début fin » en secondes depuis le début de l'enregistrement. La vidéo est remplacée par la version coupée."""
import sys, os, subprocess, json
v, p = sys.argv[1:3]
try: P = sorted(tuple(map(float, l.split()[:2])) for l in open(p) if len(l.split()) >= 2)
except Exception: sys.exit(0)
if not P or not os.path.exists(v): sys.exit(0)
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", v],
                                 capture_output=True, text=True).stdout)
dur = float(info["format"]["duration"]); son = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
garder, t = [], 0.0
for a, b in P:                                         # les morceaux entre les pauses
    if a > t + 0.05: garder.append((t, min(a, dur)))
    t = max(t, b)
if t < dur - 0.05: garder.append((t, dur))
if not garder: sys.exit(0)
f, ent = [], ""
for i, (a, b) in enumerate(garder):
    f.append(f"[0:v]trim=start={a:.2f}:end={b:.2f},setpts=PTS-STARTPTS[v{i}]")
    if son: f.append(f"[0:a]atrim=start={a:.2f}:end={b:.2f},asetpts=PTS-STARTPTS[a{i}]")
    ent += f"[v{i}]" + (f"[a{i}]" if son else "")
f.append(f"{ent}concat=n={len(garder)}:v=1:a={1 if son else 0}[v]" + ("[a]" if son else ""))
tmp = v[:-4] + ".coupe.mp4"
cmd = ["ffmpeg", "-y", "-v", "error", "-i", v, "-filter_complex", ";".join(f), "-map", "[v]"] + (["-map", "[a]"] if son else []) + \
      ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"] + (["-c:a", "aac", "-b:a", "160k"] if son else []) + [tmp]
if subprocess.run(cmd).returncode == 0 and os.path.getsize(tmp) > 0: os.replace(tmp, v); os.remove(p)
elif os.path.exists(tmp): os.remove(tmp)
