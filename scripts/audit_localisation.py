"""Find unwrapped UI literals without changing source or business data."""
import ast,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from services.locale_runtime import catalog
from services.localization import STRINGS
ALLOW={'GSTIN':'tax identifier','02 · GSTR-2B':'official return identifier','Language / भाषा / ಭಾಷೆ':'multilingual language selector'}
METHODS={'caption','info','warning','error','success','subheader','button','text_input','text_area','selectbox','number_input','checkbox','expander','file_uploader','date_input','download_button','spinner','multiselect','audio_input','write'}
rows=[]
for filename in ['app.py','services/auth_ui.py','services/gst_ui.py','services/tour_ui.py']:
 for node in ast.walk(ast.parse(Path(filename).read_text(encoding='utf-8-sig'))):
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in METHODS and node.args:
   arg=node.args[0]
   if isinstance(arg,ast.Constant) and isinstance(arg.value,str) and arg.value not in ALLOW:rows.append({'file':filename,'line':node.lineno,'text':arg.value})
result={'unwrapped_literal_ui_labels':rows,'allowlist':ALLOW,'additional_allowlist':['FinCopilot branding','GST/GSTR-2B/ITC/UPI tax and payment abbreviations','CSV schema identifiers and source file paths','Original user-entered names, categories and transcripts','Historical audit payload and source evidence JSON (immutable)','Currency symbols, IDs, ISO reference dates'],'limitations':['Static scan does not prove complete dynamic or native framework control translation.']}
Path('verification/localisation_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2))
