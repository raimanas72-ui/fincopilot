"""Isolated offline eSpeak NG synthesis; input JSON on stdin, WAV on stdout."""
import ctypes as C
import io,json,sys,wave

def synthesize(text,language):
    import espeakng_loader
    from pathlib import Path
    if language not in ('hi','kn'):raise ValueError('Unsupported eSpeak language')
    lib=C.CDLL(espeakng_loader.get_library_path())
    lib.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
    lib.espeak_Initialize.restype=C.c_int
    rate=lib.espeak_Initialize(2,0,str(Path(espeakng_loader.get_data_path()).parent).encode(),0)
    if rate<=0:raise RuntimeError('eSpeak initialization failed')
    lib.espeak_SetVoiceByName.argtypes=[C.c_char_p]
    if lib.espeak_SetVoiceByName(language.encode())!=0:raise RuntimeError('Requested language voice missing')
    chunks=[]
    callback_type=C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.c_void_p)
    @callback_type
    def callback(samples,count,events):
        if samples and count:chunks.append(C.string_at(samples,count*2))
        return 0
    lib.espeak_SetSynthCallback.argtypes=[callback_type];lib.espeak_SetSynthCallback(callback)
    lib.espeak_Synth.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_int,C.c_uint,C.c_uint,C.c_void_p,C.c_void_p]
    payload=text.encode('utf-8')+b'\0';buf=C.create_string_buffer(payload)
    if lib.espeak_Synth(buf,len(payload),0,1,0,1,None,None)!=0:raise RuntimeError('Synthesis failed')
    lib.espeak_Synchronize();lib.espeak_Terminate()
    with io.BytesIO() as stream:
        with wave.open(stream,'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(rate);out.writeframes(b''.join(chunks))
        return stream.getvalue()

if __name__=='__main__':
    try:
        data=json.loads(sys.stdin.buffer.read().decode('utf-8'))
        sys.stdout.buffer.write(synthesize(data['text'],data['language']))
    except Exception as exc:
        print('Speech synthesis failed ('+type(exc).__name__+').',file=sys.stderr);sys.exit(1)
