---
name: youtube-burmese-remaster
description: Remaster or make a YouTube video with fun Burmese male narration (Gemini TTS), from the user's own gameplay or old videos - cut the best parts, add labels and timestamps, clean audio, A/B/C thumbnails, title and description. Use when the user says "remaster", "another video", "narrate this in Burmese", "top 10 video", or wants a YouTube video with better communication.
---

# YouTube Burmese remaster

The goal is a video that communicates well. The script matters most.

## Rules

- Never modify the original recordings or old videos. Write into a new project folder.
- Never display, read out or copy API keys. `remaster.py` loads them itself (`GEMINI_API_KEY`, or `.env` files listed in `GEMINI_ENV_FILES`).
- Be economical with usage: No subagents, short replies, do not watch or re-read more than needed.
- You cannot hear audio or watch video. Say so, and ask the user to check by ear. Never call it final before they have.

## Consistency

Read `SOUL.md` (next to this file) before writing a script, and use its voice and fixed lines. Change it only when the user asks.

## Steps

1. **Ask once, only what is missing:** which files, the target length, who the audience is, and what felt weak in the old video.
2. **Project folder** (e.g. `Videos/<name>/`) with `project.json`:
   ```json
   {
     "source_dir": "path/to/recordings",
     "output": "final.mp4",
     "voice": "Fenrir",
     "sections": [
       {"title": "#10  RIVALS", "clips": [["rival.mp4", 92, 122], ["rival.mp4", 145, 175]]}
     ]
   }
   ```
   Optional: `"mute_source": true` (drop the original sound, e.g. an old video with the old voice on it), `"music": "file.mp3"` (only music the user may use), `"env_files"`, `"model"`.
3. **Check sources first:** `python -I -X utf8 <skill>/scripts/remaster.py check <project>`. Report any `NO SOUND` file now, before editing (a whole recording can be silent without anyone noticing).
4. **Pick shots:** recordings start and end with the OBS window, so take the middle. Make a contact sheet with ffmpeg (`fps=1/20,scale=320:-2,tile=5x6`) and look at it before choosing seconds.
5. **Write `script.md`**, one `## title` part per section, in the same order. Show the user the hook and one section before generating all the voice.
   - Hook in the first 15 seconds: a question or a promise.
   - Spoken, casual Burmese; short sentences; talk to "you"; a joke, tip or challenge in each section; end by handing over to the next one. Close with one clear ask (comment a number).
   - Game names in English are fine.
   - **No instructions, stage directions or notes in the parts.** The voice model reads everything aloud.
   - Cover the whole section: about 16 characters per second (a 60 s section needs about 900).
   - Do not invent player counts or facts. Look rankings up and note the source and date range.
6. **Voice:** `... remaster.py voice <project>`. Fix any `TOO LONG` or `short` part by editing the script and deleting that `narration/NN.wav`.
7. **Build:** `... remaster.py build <project>`. Takes several minutes; run in the background.
8. **Verify:** duration, and `silencedetect=noise=-40dB:d=3` on `work/voice.wav`. Cut a 30 s sample around a section change for the user to listen to.
9. **Publishing kit:** `youtube.txt` (Burmese title, description, timestamps from `timestamps.txt`, ranking source, hashtags) and three thumbnails for YouTube "Test & compare":
   - A: grid of several games. B: one big image with a curiosity question ("#1 ?"). C: solid colour panel with huge text beside one action shot.
   - 1280x720, frames from the user's own gameplay. `pentool` works well if installed (`pentool --help`); see `examples/`. Effects need `pentool migrate FILE --target 6`; outline is `effect add FILE ID o --kind stroke --params '{"size":12,"color":"#000000"}'`.
   - pentool 0.29.0 overlaps some Burmese letters. Render Burmese lines with headless Edge to a transparent PNG (`--default-background-color=00000000`, font "Myanmar Text") and place them with `pentool image add`. Always look at the exported image.
10. **Upload is the user's job.** Mention that the voice is AI if YouTube asks about synthetic content.

## Mistakes already made (do not repeat)

- TTS replies are already WAV files with metadata; wrapping them again made a tick and burst at every section change.
- A prompt like "Read this as a narrator:" was spoken in the video.
- Narration that only covered part of each section was rejected: fill the whole video.
- One ffmpeg filtergraph doing everything hung; keep voice, game audio and mux as separate steps.
