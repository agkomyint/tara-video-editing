"""Remaster a gameplay video with Burmese narration.

  python -I -X utf8 remaster.py check PROJECT_DIR
  python -I -X utf8 remaster.py voice PROJECT_DIR
  python -I -X utf8 remaster.py build PROJECT_DIR

PROJECT_DIR holds project.json and script.md (see SKILL.md). Source files are only read.
"""
import base64, io, json, os, re, subprocess, sys, time, urllib.error, urllib.request, wave

API = "https://generativelanguage.googleapis.com/v1beta/"
# Optional .env files to read the key from, separated by ";". GEMINI_API_KEY is tried first.
ENV_FILES = [f for f in os.environ.get("GEMINI_ENV_FILES", "").split(";") if f]
_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "local.json")  # private, gitignored
if os.path.exists(_LOCAL):
    ENV_FILES += json.load(open(_LOCAL, encoding="utf-8-sig")).get("env_files", [])
XF = 0.8  # game audio crossfade at each cut, seconds

cmd, root = sys.argv[1], os.path.abspath(sys.argv[2])
P = json.load(open(os.path.join(root, "project.json"), encoding="utf-8-sig"))
WORK, VOICE = os.path.join(root, "work"), os.path.join(root, "narration")
os.makedirs(WORK, exist_ok=True)
os.makedirs(VOICE, exist_ok=True)
SECTIONS = P["sections"]


def src(name):
    return os.path.join(root, P.get("source_dir", ""), name)


def run(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=900)
    if r.returncode:
        sys.exit("ffmpeg failed:\n" + r.stderr[-2000:])
    return r.stderr


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", path], text=True))


def check():
    for name in sorted({c[0] for s in SECTIONS for c in s["clips"]}):
        log = run("-i", src(name), "-vn", "-af", "volumedetect", "-f", "null", "-")
        peak = re.search(r"max_volume: (\S+) dB", log)
        silent = not peak or float(peak.group(1)) < -60
        print(f"{name}: {duration(src(name)):.0f}s", "NO SOUND" if silent else f"peak {peak.group(1)} dB")
    total = sum(c[2] - c[1] for s in SECTIONS for c in s["clips"])
    print(f"planned length {total / 60:.1f} min")


def script_parts():
    text = open(os.path.join(root, "script.md"), encoding="utf-8-sig").read()
    parts = [p.strip() for p in re.split(r"^## .*$", text, flags=re.M)[1:]]
    if len(parts) != len(SECTIONS):
        sys.exit(f"script.md has {len(parts)} '##' parts, project.json has {len(SECTIONS)} sections")
    return parts


def keys():
    """API keys from the environment or env files. Never print these."""
    found = [os.environ["GEMINI_API_KEY"]] if os.environ.get("GEMINI_API_KEY") else []
    for f in P.get("env_files", ENV_FILES):
        if not os.path.exists(f):
            continue
        for line in open(f, encoding="utf-8-sig"):
            m = re.match(r"\s*(?:export\s+)?(?:GEMINI_API_KEY|GOOGLE_API_KEY|GOOGLE_GENERATIVE_AI_API_KEY)\s*=\s*(.*)", line)
            v = m.group(1).strip().strip("\"'") if m else ""
            if v and v not in found:
                found.append(v)
    return found


def synth(text):
    # Only the words to be spoken are sent: the TTS model reads instructions aloud.
    body = {"contents": [{"parts": [{"text": text}]}], "generationConfig": {
        "responseModalities": ["AUDIO"],
        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": P.get("voice", "Fenrir")}}}}}
    url = API + f"models/{P.get('model', 'gemini-3.8-flash-tts')}:generateContent"
    for key in keys():
        for attempt in range(3):
            req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                         headers={"x-goog-api-key": key, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = json.load(r)["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
                return base64.b64decode(data)
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    break  # try the next key
                if e.code not in (429, 500, 503):
                    sys.exit(f"TTS HTTP {e.code}")
                time.sleep(30)
            except (KeyError, IndexError):
                time.sleep(5)
    sys.exit("TTS failed: no working key, or no audio returned")


def save_wav(path, audio):
    # Newer models return a whole WAV file with metadata at the end. Wrapping it again
    # plays the header as a click and the metadata as a loud burst, so unwrap it.
    if audio[:4] == b"RIFF":
        with wave.open(io.BytesIO(audio)) as w:
            rate, pcm = w.getframerate(), w.readframes(w.getnframes())
    else:
        rate, pcm = 24000, audio
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def voice():
    for n, text in enumerate(script_parts()):
        path = os.path.join(VOICE, f"{n:02d}.wav")
        if not os.path.exists(path):  # delete a clip to regenerate it
            save_wav(path, synth(text))
        slot = sum(c[2] - c[1] for c in SECTIONS[n]["clips"])
        d = duration(path)
        note = "TOO LONG, shorten" if d > (slot - 1.4) * 1.1 else "short, add lines" if d < slot * 0.75 else "ok"
        print(f"{n:02d}: voice {d:.1f}s, section {slot:.1f}s - {note}", flush=True)


def build():
    nvenc = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=640x360:d=1",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True).returncode == 0
    enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "22", "-b:v", "0"] if nvenc else \
          ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
    font = "C\\:/Windows/Fonts/arialbd.ttf"

    parts, clips, starts, total = [], [], [], 0.0
    for n, s in enumerate(SECTIONS):
        starts.append(total)
        label = os.path.join(WORK, f"label{n}.txt")
        open(label, "w", encoding="utf-8").write(s["title"])
        for i, (name, a, b) in enumerate(s["clips"]):
            vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=60,format=yuv420p"
            if i == 0:
                esc = label.replace("\\", "/").replace(":", "\\:")
                vf += (f",drawtext=fontfile='{font}':textfile='{esc}':expansion=none:fontsize=64:fontcolor=white:"
                       "box=1:boxcolor=black@0.7:boxborderw=20:x=140:y=h-230:enable='lt(t,5)'")
            out = os.path.join(WORK, f"v{n:02d}_{i}.mp4")
            run("-ss", str(a), "-i", src(name), "-t", str(b - a), "-vf", vf, "-an", *enc, out)
            parts.append(out)
            clips.append((name, a, b))
            total += b - a
        print("cut", s["title"], flush=True)
    listing = os.path.join(WORK, "list.txt")
    open(listing, "w", encoding="utf-8").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    video = os.path.join(WORK, "video.mp4")
    run("-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", video)

    # One continuous game-audio track from the originals (no joined AAC pieces = no ticks).
    args, f, prev = [], "", "[0:a]"
    for i, (name, a, b) in enumerate(clips):
        d = b - a + (XF if i < len(clips) - 1 else 0)
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a",
                                         "-show_entries", "stream=index", "-of", "csv=p=0", src(name)], text=True)
        if probe.strip() and not P.get("mute_source"):
            args += ["-ss", str(a), "-t", str(d), "-i", src(name)]
        else:
            args += ["-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
        f += f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={d}[s{i}];"
        if i == 0:
            prev = "[s0]"
        else:
            f += f"{prev}[s{i}]acrossfade=d={XF}:c1=qsin:c2=qsin[x{i}];"
            prev = f"[x{i}]"
    game = os.path.join(WORK, "game.wav")
    run(*args, "-filter_complex", f + f"{prev}apad=whole_dur={total}[a]", "-map", "[a]", "-t", str(total), game)

    args, f, mix = [], "", ""
    for n in range(len(SECTIONS)):
        path = os.path.join(VOICE, f"{n:02d}.wav")
        slot = (starts[n + 1] if n + 1 < len(starts) else total) - starts[n]
        tempo = min(1.1, max(0.92, duration(path) / (slot - 1.4)))
        if duration(path) / tempo > slot - 0.7:
            print(f"WARNING: narration {n:02d} overlaps the next section; shorten that part")
        ms = int((starts[n] + 0.7) * 1000)
        args += ["-i", path]
        f += (f"[{n}:a]afade=t=in:d=0.08,areverse,afade=t=in:d=0.08,areverse,atempo={tempo:.3f},"
              f"loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[n{n}];")
        mix += f"[n{n}]"
    narr = os.path.join(WORK, "voice.wav")
    f += f"{mix}amix=inputs={len(SECTIONS)}:normalize=0:duration=longest,apad=whole_dur={total}[a]"
    run(*args, "-filter_complex", f, "-map", "[a]", "-t", str(total), narr)

    # Separate step on purpose: one big filtergraph against the video hung. No ducking, so no pumping.
    args = ["-i", game, "-i", narr]
    f, n_in = "[0:a]volume=0.6[g];", 2
    if P.get("music"):
        args += ["-stream_loop", "-1", "-i", src(P["music"])]
        f += f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={P.get('music_volume', 0.12)}[m];"
        n_in = 3
    f += (f"[g][1:a]{'[m]' if n_in == 3 else ''}amix=inputs={n_in}:normalize=0:duration=first,"
          f"alimiter=limit=0.95:level=false,afade=t=out:st={total - 1.6}:d=1.6[a]")
    mixed = os.path.join(WORK, "mixed.m4a")
    run(*args, "-filter_complex", f, "-map", "[a]", "-t", str(total), "-c:a", "aac", "-b:a", "192k", mixed)

    out = os.path.join(root, P.get("output", "final.mp4"))
    run("-i", video, "-i", mixed, "-map", "0:v", "-map", "1:a", "-c", "copy", "-movflags", "+faststart", out)
    with open(os.path.join(root, "timestamps.txt"), "w", encoding="utf-8") as t:
        for s, x in zip(SECTIONS, starts):
            t.write(f"{int(x) // 60:02d}:{int(x) % 60:02d} {s['title']}\n")
    print(f"done: {out} ({duration(out):.1f}s)")


{"check": check, "voice": voice, "build": build}[cmd]()
