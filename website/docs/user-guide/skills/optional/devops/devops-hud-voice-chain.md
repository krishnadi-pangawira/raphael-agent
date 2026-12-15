---
title: "Hud Voice Chain — Use when HUD voice fails or STT/TTS changed"
sidebar_label: "Hud Voice Chain"
description: "Use when HUD voice fails or STT/TTS changed"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hud Voice Chain

Use when HUD voice fails or STT/TTS changed.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/hud-voice-chain` |
| Path | `optional-skills/devops/hud-voice-chain` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `voice`, `stt`, `tts`, `hud`, `debugging` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# HUD voice chain

Ports: HUD `:3217`, bridge `:3219`, kokoro `/stt` + `/speak` `:3220`.

## When to Use

- The HUD says "No speech detected, or the request was too long".
- Any edit to STT, TTS, or voice routing (bridge, kokoro, whisper).
- Voice replies are instant but land on the wrong action (task vs cockpit vs status).

Verify hops bottom-up; stop at the first red hop.

1. STT alone — `curl -s -X POST http://127.0.0.1:3220/stt -H 'Content-Type: audio/webm;codecs=opus' --data-binary @sample.webm` must return `{"text":"..."}`. An empty transcript is the cause of "No speech detected": the bridge maps empty text to that exact error.
2. Bridge with the real browser content type (the bridge forwards `Content-Type` verbatim, `;codecs=opus` included):
   `TOKEN=$(curl -s -H 'Origin: http://127.0.0.1:3217' http://127.0.0.1:3217/api/bridge-auth | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')`
   POST to `http://127.0.0.1:3219/voice/audio` with `X-V2-Token: $TOKEN`, `Origin: http://127.0.0.1:3217`, `Content-Type: audio/webm;codecs=opus`, `X-V2-Request: <uuid>`, `X-V2-Selection: {"provider":"raphael","model":"raphael"}`. Expect non-empty `transcript` and `routingMs` near 0.
3. Browser encoder — capture the blob the page really produces instead of trusting curl: headless Brave with `--use-fake-ui-for-media-stream --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<spoken>.wav --remote-debugging-port=9334`, then over CDP `Runtime.evaluate` a getUserMedia+MediaRecorder capture, base64 the blob out, and POST that file through step 2.

## Pitfalls

- Headless clicks never finish a capture: AudioContext stays suspended without an output device, so the speech gate sees silence and stays "listening". Test the payload (step 3), not the button.
- `pkill -f "remote-debugging-port=9334"` in the same shell command kills that shell too — the pattern matches its own command line. Kill in a separate call.
- Whisper repeats a phrase on short clips ("Open the dashboard, please. Open the dashboard."). `directVoiceRoute` must test the first clause, not only the whole string, or a cockpit command becomes a queued worker task.
- Node 26 rejects a `.js` file mixing `require` with top-level `await` (`ERR_AMBIGUOUS_MODULE_SYNTAX`); use `import`.
