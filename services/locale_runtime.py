"""Presentation-only translations. Never rewrite stored financial evidence."""
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def catalog():
    result={}
    for line in Path(__file__).with_name('locale_extra.tsv').read_text(encoding='utf-8').splitlines():
        if not line: continue
        key,hi,kn=line.split('\t'); result[key]={'en':key,'hi':hi,'kn':kn}
    return result

def language():
    import streamlit as st
    from services.localization import code
    return code(st.session_state.get('_account',{}).get('language_code',st.session_state.get('_public_language','en')))

def T(key, lang=None, **values):
    from services.localization import tr
    from services.upload_translations import MESSAGES
    lang=lang or language()
    special=MESSAGES.get(str(key))
    value=({'en':str(key),'hi':special[0],'kn':special[1]}.get(lang) if special else None)
    if value is None:value=catalog().get(str(key),{}).get(lang)
    if value is None:
        value=tr(str(key),lang)
        if value==str(key) and lang!='en':
            import re
            for template in catalog():
                if '{value}' in template:
                    before,after=template.split('{value}')
                    match=re.fullmatch(re.escape(before)+r'(.+?)'+re.escape(after),str(key))
                    if match:
                        value=catalog()[template][lang].format(value=match[1]);break
    return value.format(**values) if values else value

def column_config(columns): return {str(c):T(str(c)) for c in columns}
def display_frame(frame):
    import pandas as pd
    result=pd.DataFrame(frame).copy()
    for col in ('type','payment_mode','status','risk_label','classification','explanation','suggested_action'):
        if col in result: result[col]=result[col].map(lambda v:T(v) if isinstance(v,str) else v)
    return result.rename(columns=column_config(result.columns))
def error_text(exc):
    import re
    from services.upload_translations import MESSAGES
    text=str(exc)
    if text in MESSAGES or text in catalog():return T(text)
    m=re.fullmatch(r'Invoice CSV row (\d+): (.*)',text)
    if m:return T('Invoice CSV row {row}: {detail}',row=m[1],detail=error_text(m[2]))
    m2=re.fullmatch(r'CSV row (\d+): (.*)',text)
    if m2:return T('CSV row {row}: {detail}',row=m2[1],detail=error_text(m2[2]))
    for key in catalog():
        if key.startswith('{field} '):
            suffix=key[len('{field}'):]
            field=text[:-len(suffix)] if text.endswith(suffix) else ''
            if field in {'date','type','party','item','quantity','amount','payment_mode','status'}:return T(key,field=T(field))
    return T('Unable to complete this action. Check your inputs or contact support.')

class SourceText(str): pass
def source_text(key, **values):
    value=SourceText(key.format(**values));value.translation={'key':key,'values':values};return value

def translated_alert(alert, lang=None):
    result=dict(alert);result['category']=T(alert['category'],lang)
    for field in ('what','why','next_action'):
        entry=alert.get('translation',{}).get(field,{'key':alert[field],'values':{}})
        result[field]=T(entry['key'],lang,**entry['values'])
    return result

def reminder_text(customer,lang=None):
    from agents.sales_advisor import money
    return T('Hello {name}, our records show an outstanding balance of {amount}. Please review it and let us know when you can pay. If already paid, please share the payment details. Thank you.',lang,name=customer['customer'],amount=money(customer['outstanding_balance']))
