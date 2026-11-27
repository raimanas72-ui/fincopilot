"""Normalize speech only; financial source values never change."""
import re
from datetime import date
from decimal import Decimal,ROUND_HALF_UP
MONTHS={'hi':'जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर'.split(),'kn':'ಜನವರಿ ಫೆಬ್ರವರಿ ಮಾರ್ಚ್ ಏಪ್ರಿಲ್ ಮೇ ಜೂನ್ ಜುಲೈ ಆಗಸ್ಟ್ ಸೆಪ್ಟೆಂಬರ್ ಅಕ್ಟೋಬರ್ ನವೆಂಬರ್ ಡಿಸೆಂಬರ್'.split()}
def normalize(text,language):
    if language not in MONTHS:return text
    def dt(m):
        try:
            y,mo,*day=map(int,m[0].split('-'));date(y,mo,day[0] if day else 1)
            return (str(day[0])+' ' if day else '')+MONTHS[language][mo-1]+' '+str(y)
        except ValueError:return m[0]
    text=re.sub(r'(?<![\w-])\d{4}-\d{2}(?:-\d{2})?(?![\w-])',dt,text)
    def currency(m):
        value=Decimal(m[2].replace(',','')) * (-1 if m[1]=='-' else 1);whole,paise=divmod(int((abs(value)*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP)),100);words=[]
        for unit,hi,kn in [(10000000,'करोड़','ಕೋಟಿ'),(100000,'लाख','ಲಕ್ಷ'),(1000,'हज़ार','ಸಾವಿರ')]:
            n,whole=divmod(whole,unit)
            if n:words.append(str(n)+' '+(hi if language=='hi' else kn))
        if whole or not words:words.append(str(whole))
        out=' '.join(words)+(' रुपये' if language=='hi' else ' ರೂಪಾಯಿ')
        if paise:out+=(' और ' if language=='hi' else ' ಮತ್ತು ')+str(paise)+(' पैसे' if language=='hi' else ' ಪೈಸೆ')
        return (('ऋणात्मक ' if language=='hi' else 'ಋಣಾತ್ಮಕ ') if value<0 else '')+out
    return re.sub(r'(-?)(?:₹|\bINR\b|\bRs\.?)\s*(-?\d[\d,]*(?:\.\d+)?)',currency,text).replace('**','').replace('%',' प्रतिशत' if language=='hi' else ' ಶೇಕಡಾ')
