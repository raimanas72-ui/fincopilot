# Localisation update — installation and verification

This package updates the existing FinCopilot application. It does not contain live databases, credentials, virtual environments, or neural model weights. Keep your existing data and English Ryan `.onnx` model/configuration. Back up the existing project folder before copying these source files over it.

## Windows PowerShell

From your existing `finance_copilot` project directory, install the extra offline voice dependency in the environment you already use:

```powershell
& "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe" -m pip install -r requirements-speech.txt
```

Then run synthetic speech checks:

```powershell
& "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe" scripts\check_speech.py
```

Open `verification\speech\en.wav`, `hi.wav`, and `kn.wav`. Review amounts, paise, dates and the transaction confirmation. The script reads no ledger records and makes no external speech requests. Restart the app using your normal Streamlit command. Saving a language preference changes the next rendering and voice selection.

## Engines and licensing

- The English voice looks for `en_US-ryan-high.onnx` and its adjacent `.onnx.json` in this project first, then in the original sibling project `finance_copilot_40_percent/finance_copilot`. To use another existing pair, set `FINCOPILOT_PIPER_MODEL` to the ONNX file path before starting Streamlit; its matching JSON must be alongside it. Install `requirements-speech.txt` in the same Python environment that runs the app.
- English retains the existing Piper Ryan model. No model weights are redistributed in this update. Its existing normalisation and synthesis path remain in place.
- Hindi uses eSpeak NG `hi`; Kannada uses eSpeak NG `kn`. These are small CPU formant voices, not natural neural voices. They provide functional offline speech but may not meet the desired human-like quality.
- The `espeakng-loader` wrapper is MIT licensed; its bundled eSpeak NG engine/data carry separate GPL licensing. Do not describe all dependencies as MIT. Preserve applicable licence notices and comply with upstream redistribution requirements if distributing binaries.
- The loader lists Windows x64/arm64 support. A Windows x64 wheel compatible with Python 3.13 was checked by pip's platform resolver. Execution was tested on Linux/Python 3.12, not Windows. No administrator privileges or GPU are required by this integration.
- Each Hindi/Kannada request runs in a separate local process, preventing eSpeak global voice settings from leaking between accounts or languages. No financial text is sent to an external speech provider.
- `requirements-speech.txt` adds the loader independently of the main app dependencies; no conflict was observed in this environment. If Windows has a DLL loading problem, use a clean environment and the supplied sample script to identify it before changing the working app environment.

Primary references checked on 26 November 2026:
- https://github.com/thewh1teagle/espeakng-loader (platforms and wrapper licence)
- https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md (`hi` and `kn`)
- https://github.com/espeak-ng/espeak-ng/blob/master/COPYING (engine licence)

## Implementation

`services/locale_extra.tsv` supplies additional Hindi/Kannada strings. `locale_runtime.py` translates presentation copies, known validation errors, and deterministic messages; ledger values and historical audit payloads are untouched. Stable widget keys and live input containers preserve pending edits through language reruns. Saving still requires explicit buttons; Enter-to-submit behaviour from the former forms is no longer available.

Briefings retain original English source text plus structured translation metadata. Displayed translations preserve amounts, names and evidence references. Financial answers are generated from fixed query results. Reminder drafts are deterministic; each language has a separate editable draft. User edits are preserved in that language rather than machine-translated without consent.

Audio cache identity includes authenticated account, language, voice, normalisation version and text. Preference changes clear displayed audio state; replacing the iframe stops the old playback. That browser behaviour still needs live verification.

## Verification scope and limitations

See `PROJECT_STATUS.md`, `verification/`, and the supplied tests. Automated checks are not fluent-speaker review. The full browser journey, actual browser audio playback, Windows execution and real multilingual microphone recognition remain unverified. The local Whisper pipeline now detects language automatically, but its model must already be available and accuracy is not established here.

The local Ollama model was unavailable in this execution environment. Financial UI tests inject verified structured results; they do not prove Hindi/Kannada live intent classification or extraction accuracy. Payment-mode extraction recognises explicit Hindi/Kannada words and rejects negated/ambiguous mentions conservatively. The review step remains required.
