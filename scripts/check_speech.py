"""Generate synthetic review samples locally; never reads the business database."""
import sys,time,json,wave,io,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from services.text_to_speech import speak,voice_identity
samples={
'en':'Please confirm a cash sale to Demo Shop for ₹1,23,456.78 on 2026-11-26. Sales in 2026-10 were ₹2,000.50.',
'hi':'कृपया पुष्टि करें: Demo Shop को नकद बिक्री ₹1,23,456.78, तारीख 2026-11-26। 2026-10 में बिक्री ₹2,000.50 थी।',
'kn':'ದಯವಿಟ್ಟು ದೃಢೀಕರಿಸಿ: Demo Shop ಗೆ ನಗದು ಮಾರಾಟ ₹1,23,456.78, ದಿನಾಂಕ 2026-11-26. 2026-10 ರಲ್ಲಿ ಮಾರಾಟ ₹2,000.50 ಇತ್ತು.'}
out=Path('verification/speech');out.mkdir(parents=True,exist_ok=True)
results={'platform':platform.platform(),'python':platform.python_version(),'pronunciation_review':'pending human listening','samples':[]}
for lang,text in samples.items():
 start=time.perf_counter()
 try:
  audio=speak(text,lang);latency=time.perf_counter()-start
  with wave.open(io.BytesIO(audio)) as w: duration=w.getnframes()/w.getframerate()
  (out/(lang+'.wav')).write_bytes(audio)
  results['samples'].append({'language':lang,'voice':voice_identity(lang),'seconds_to_generate':round(latency,3),'audio_seconds':round(duration,2),'text':text,'bytes':len(audio)})
 except Exception as exc:results['samples'].append({'language':lang,'error':str(exc)})
print(json.dumps(results,ensure_ascii=False,indent=2));(out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
