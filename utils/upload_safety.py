"""Bounded CSV/audio inputs and spreadsheet-safe exports."""
import csv
import io
import wave

MAX_CSV_BYTES=2*1024*1024
MAX_CSV_ROWS=1000
MAX_FIELD_CHARS=256
MAX_AUDIO_BYTES=8*1024*1024
MAX_AUDIO_SECONDS=60

def read_bounded(source,limit):
    too_large='Audio file exceeds 8 MiB.' if limit==MAX_AUDIO_BYTES else 'CSV file exceeds 2 MiB.'
    if isinstance(source,bytes):data=source
    elif isinstance(source,str):data=source.encode('utf-8')
    else:
        size=getattr(source,'size',None)
        if isinstance(size,int) and size>limit:raise ValueError(too_large)
        pos=source.tell() if hasattr(source,'tell') else None
        try:
            if hasattr(source,'seek'):source.seek(0)
            data=source.read(limit+1)
        finally:
            if pos is not None and hasattr(source,'seek'):source.seek(pos)
        if isinstance(data,str):data=data.encode('utf-8')
    if not isinstance(data,bytes):raise ValueError('Unable to read the file.')
    if len(data)>limit:raise ValueError(too_large)
    if not data:raise ValueError('File is empty.')
    return data

def csv_rows(source,columns):
    data=read_bounded(source,MAX_CSV_BYTES)
    try:text=data.decode('utf-8-sig',errors='strict')
    except UnicodeDecodeError:raise ValueError('CSV must be valid UTF-8.') from None
    if '\x00' in text:raise ValueError('CSV contains invalid characters.')
    stream=io.StringIO(text,newline='')
    reader=csv.reader(stream,strict=True)
    start=1
    try:
        headers=next(reader,None)
        if not headers:raise ValueError('CSV header is missing.')
        headers=[h.strip().casefold() for h in headers]
        if any(len(h)>MAX_FIELD_CHARS for h in headers):raise ValueError('CSV header is too long.')
        if len(headers)!=len(set(headers)):raise ValueError('CSV contains duplicate column names.')
        if set(columns)-set(headers):raise ValueError('CSV is missing required columns.')
        if set(headers)-set(columns):raise ValueError('CSV contains unexpected columns.')
        result=[]
        while True:
            start=reader.line_num+1
            values=next(reader,None)
            if values is None:break
            if not values:continue
            if len(result)>=MAX_CSV_ROWS:raise ValueError(f'CSV row {start}: CSV row limit is 1,000.')
            if len(values)!=len(headers):raise ValueError(f'CSV row {start}: Row has the wrong number of fields.')
            if any(len(value)>MAX_FIELD_CHARS for value in values):raise ValueError(f'CSV row {start}: A field exceeds 256 characters.')
            result.append((start,dict(zip(headers,values))))
        if not result:raise ValueError('CSV contains no data rows.')
        return data,result
    except csv.Error as exc:
        if 'field larger' in str(exc):raise ValueError(f'CSV row {start}: A field exceeds 256 characters.') from None
        raise ValueError(f'CSV row {start}: CSV formatting is invalid.') from None
    finally:
        stream.close()

def checked_audio(source):
    data=read_bounded(source,MAX_AUDIO_BYTES)
    try:
        with io.BytesIO(data) as stream, wave.open(stream,'rb') as wav:
            frames=wav.getnframes();rate=wav.getframerate();channels=wav.getnchannels();width=wav.getsampwidth()
            if not 8000<=rate<=48000 or not 1<=channels<=2 or width not in (1,2,3,4):raise ValueError('Audio must be a valid WAV recording.')
            if frames/rate>MAX_AUDIO_SECONDS:raise ValueError('Audio exceeds 60 seconds.')
            if frames<=0 or len(wav.readframes(frames))!=frames*channels*width:raise ValueError('Audio must be a valid WAV recording.')
    except (wave.Error,EOFError,OverflowError):raise ValueError('Audio must be a valid WAV recording.') from None
    return data

def safe_csv_bytes(frame):
    """Escape formula-like text on export only, keeping source values unchanged."""
    copy=frame.copy(deep=True)
    def escape(value):
        if isinstance(value,str) and (value[:1] in ('\t','\r','\n') or value.lstrip().startswith(('=','+','-','@'))):return "'"+value
        return value
    for col in copy.columns:copy[col]=copy[col].map(escape)
    return copy.to_csv(index=False).encode('utf-8')
