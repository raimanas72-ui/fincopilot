
"""Read verified text using an installed browser/device voice."""
import json
import streamlit.components.v1 as components


def read_aloud(text):
    payload = json.dumps(str(text), ensure_ascii=True).replace("<", "\\u003c")
    markup = """
    <style>
    button {padding:9px 16px;border:1px solid #176c50;
    border-radius:8px;background:white;color:#176c50;cursor:pointer}
    #status {font:13px sans-serif;margin-top:8px}
    </style>
    <button id="read">Read aloud</button>
    <button id="stop">Stop</button>
    <div id="status" role="status"></div>
    <script>
    const text = __TEXT__;
    const status = document.getElementById("status");
    const synth = window.speechSynthesis;
    let utterance;

    document.getElementById("read").onclick = () => {
      if (!synth) {
        status.textContent = "Speech is unavailable in this browser.";
        return;
      }
      const voices = synth.getVoices().filter(
        v => v.localService && /^en[-_]/i.test(v.lang)
      );
      if (!voices.length) {
        status.textContent = "No installed English voice found. Try again in a moment.";
        return;
      }
      synth.cancel();
      utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = voices.find(v => /^en[-_]IN$/i.test(v.lang)) || voices[0];
      utterance.lang = utterance.voice.lang;
      utterance.rate = 0.95;
      utterance.onstart = () => { status.textContent = "Reading aloud..."; };
      utterance.onend = () => { status.textContent = "Finished."; };
      utterance.onerror = e => { status.textContent = "Speech stopped: " + e.error; };
      synth.speak(utterance);
    };
    document.getElementById("stop").onclick = () => {
      if (synth) synth.cancel();
      status.textContent = "Stopped.";
    };
    if (synth) synth.getVoices();
    window.addEventListener("pagehide", () => { if (synth) synth.cancel(); });
    </script>
    """
    components.html(markup.replace("__TEXT__", payload), height=95)
