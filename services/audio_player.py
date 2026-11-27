
"""Compact, on-demand local speech player."""
import base64
import hashlib
import streamlit as st
from services.text_to_speech import speak, voice_identity
from services.locale_runtime import T
import json
from html import escape
from importlib.metadata import PackageNotFoundError


def speech_diagnostic(exc, language):
    """Give setup guidance without exposing the text being spoken."""
    if isinstance(exc, (ImportError, PackageNotFoundError)):
        package = 'piper-tts' if language == 'en' else 'espeakng-loader'
        return f"Missing speech dependency: {package}. Install requirements-speech.txt in the Python environment running Streamlit."
    if isinstance(exc, FileNotFoundError) and language == 'en':
        return 'Piper Ryan voice or configuration is missing. Check FINCOPILOT_PIPER_MODEL and run scripts/check_speech.py.'
    return f"Speech generation failed ({type(exc).__name__}). Check the local speech installation and voice files; run scripts/check_speech.py for details."


def speech_player(text, key, language='en'):
    if not text or not text.strip():
        return

    from services.business_context import business_id
    try:
        voice=voice_identity(language)
    except (ImportError, ValueError, PackageNotFoundError) as exc:
        st.info(T('Voice is unavailable. Check the local speech setup.',language))
        st.caption(speech_diagnostic(exc, language))
        return
    identity = f"{business_id()}\0{language}\0{voice}\0normalization-v2\0{text}"
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    cache_key = "_speech_player_" + key
    cached = st.session_state.get(cache_key)

    if cached and cached["digest"] != digest:
        del st.session_state[cache_key]
        cached = None

    slot = st.empty()
    just_generated = False

    if cached is None:
        clicked = slot.button(
            '▶ '+T('Listen',language),
            key=key + "_listen_" + digest,
            type="primary",
            help=T('Read this answer aloud.',language)
        )
        if not clicked:
            return

        slot.empty()
        try:
            with st.spinner(T("Preparing voice...",language), show_time=True):
                audio = speak(text, language=language)
            if not audio:
                raise ValueError("No audio was generated.")
            cached = {"digest": digest, "audio": audio}
            st.session_state[cache_key] = cached
            just_generated = True
        except Exception as exc:
            st.warning(T('Voice is unavailable. Check the local speech setup.',language))
            st.caption(speech_diagnostic(exc, language))
            st.caption(T('Retry voice',language))
            slot.button(
                T("Retry voice",language),
                key=key + "_retry_" + digest
            )
            return

    encoded = base64.b64encode(cached["audio"]).decode("ascii")
    html = """
<!doctype html>
<html lang="en">
<head><meta charset="utf-8">
<style>
body{margin:0;font-family:system-ui,sans-serif;background:transparent}
.player{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:4px 0}
button{border:0;border-radius:12px;padding:11px 18px;cursor:pointer;
font:600 14px system-ui,sans-serif;min-height:44px}
#toggle{background:#DDD5ED;color:#24232A}
#replay{background:#E3EDF2;color:#24232A}
button:hover{filter:brightness(.94)}
button:focus-visible{outline:3px solid #75628F;outline-offset:3px}
#status{font-size:13px;color:#595865}
</style></head>
<body>
<div class="player">
<button id="toggle" aria-label="Listen to answer">&#9654; Listen</button>
<button id="replay" aria-label="Replay from beginning">Replay</button>
<span id="status" role="status" aria-live="polite">Ready</span>
</div>
<audio id="voice" preload="auto" src="data:audio/wav;base64,__AUDIO__"></audio>
<script>
const audio = document.getElementById("voice");
const toggle = document.getElementById("toggle");
const replay = document.getElementById("replay");
const status = document.getElementById("status");

async function play() {
  try {
    await audio.play();
  } catch (error) {
    status.textContent = "Ready - press Listen";
  }
}
toggle.onclick = () => {
  if (audio.paused) { play(); } else { audio.pause(); }
};
replay.onclick = () => { audio.currentTime = 0; play(); };
audio.onplay = () => {
  toggle.textContent = "Pause";
  toggle.setAttribute("aria-label", "Pause audio");
  status.textContent = "Playing";
};
audio.onpause = () => {
  toggle.textContent = "Listen";
  toggle.setAttribute("aria-label", "Resume audio");
  status.textContent = audio.ended ? "Finished" : "Paused";
};
audio.onended = () => {
  toggle.textContent = "Listen";
  status.textContent = "Finished";
};
audio.onerror = () => { status.textContent = "Unable to play audio"; };
window.addEventListener("pagehide", () => audio.pause());
if (__AUTO__) { play(); }
</script></body></html>
"""
    # Translate HTML attributes separately from JavaScript string literals.
    for original,key_ in [('Listen to answer','Listen'),('Replay from beginning','Replay')]:
        html=html.replace('aria-label="'+original+'"','aria-label="'+escape(T(key_,language),quote=True)+'"')
    for original,key_ in [('Ready - press Listen','Listen'),('Pause audio','Pause'),('Resume audio','Listen'),('Unable to play audio','Unable to play audio'),('Listen','Listen'),('Pause','Pause'),('Replay','Replay'),('Ready','Ready'),('Playing','Playing'),('Paused','Paused'),('Finished','Finished')]:
        html=html.replace(json.dumps(original),json.dumps(T(key_,language)))
        html=html.replace('>'+original+'<','>'+escape(T(key_,language))+'<')
    html=html.replace('&#9654; Listen','&#9654; '+escape(T('Listen',language)))
    html=html.replace('lang="en"','lang="'+language+'"')
    html = html.replace("__AUDIO__", encoded)
    html = html.replace("__AUTO__", "true" if just_generated else "false")
    with slot.container():
        st.iframe(html, height=100, alt=T("Voice playback controls",language))
