# Tara Video Editing

Turn raw gameplay recordings (or an old video) into a narrated YouTube video, with Burmese voice-over from Gemini TTS. Built to be driven by [Claude Code](https://claude.com/claude-code), but the script also runs on its own.

It cuts the chosen shots, adds section labels, rebuilds the game audio with crossfades, generates the narration, mixes it, and writes YouTube timestamps.

## Requirements

- Windows (the label font and examples use Windows paths)
- Python 3.9+
- `ffmpeg` and `ffprobe` on `PATH` (NVENC is used if available)
- A Gemini API key with access to a TTS model
- Optional: `pentool` for thumbnails

## Quick start

```powershell
$env:GEMINI_API_KEY = "your-key"
```

Copy `examples/top10-roblox` to a new folder, edit `project.json` and `script.md`, and put your videos in its `recordings` folder. Then:

```powershell
python -X utf8 skills/youtube-burmese-remaster/scripts/remaster.py check path/to/project
```

```powershell
python -X utf8 skills/youtube-burmese-remaster/scripts/remaster.py voice path/to/project
```

```powershell
python -X utf8 skills/youtube-burmese-remaster/scripts/remaster.py build path/to/project
```

| Command | What it does |
|---|---|
| `check` | Lists each source's length and flags recordings with no sound |
| `voice` | Generates one narration clip per `##` part of `script.md` |
| `build` | Writes `final.mp4` and `timestamps.txt` |

## Use it as a Claude Code skill

```powershell
Copy-Item -Recurse skills/youtube-burmese-remaster "$HOME/.claude/skills/"
```

Then ask Claude to "remaster this video". The skill covers shot picking, script writing, thumbnails, title and description.

## Notes

- Put only words to be spoken in `script.md`. The TTS model reads instructions aloud.
- The example script is from a real Roblox top 10 video. Its rankings are a snapshot from December 2026.
- No game footage is included. You are responsible for the rights to your footage and music.
- Not affiliated with Roblox or Google.

## License

[MIT](LICENSE)
