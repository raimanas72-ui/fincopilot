from services.locale_runtime import T, language, display_frame, column_config, error_text
"""GST profile, import review, and invoice inspection screens."""
import hashlib
import streamlit as st
from services import gst_store, localization
from services.business_context import business_id
from utils.upload_safety import read_bounded, MAX_CSV_BYTES


def render():
    language = localization.code(st.session_state.get('_account', {}).get('language_code'))
    copy = localization.GST_UI[language]
    st.header(localization.tr('GST invoices', language))
    st.warning(copy['warning'])
    try:
        gst_store.initialize()
    except Exception as exc:
        st.error(error_text(exc))
        return
    with st.expander(copy['setup'], expanded=not bool(gst_store.profiles())):
        with st.container(key='gst_profile', border=False):
            selected_business_id = business_id()
            legal_name = st.text_input(copy['legal'], key='gst_legal_name')
            gstin = st.text_input('GSTIN', key='gst_gstin')
            state = st.text_input(copy['state'], key='gst_state_code')
            if st.button(copy['save']):
                try:
                    gst_store.save_profile(selected_business_id, gstin, legal_name, state)
                    st.success(copy['saved'])
                except Exception as exc:
                    st.error(error_text(exc))
    profiles = gst_store.profiles()
    if not profiles:
        st.info(copy['need'])
        return
    by_id = {p['business_id']: p for p in profiles}
    selected = st.selectbox(copy['profile'], list(by_id), format_func=lambda key: f"{by_id[key]['legal_name']} ({key})", key='loc_services_gst_ui.py_35')

    st.subheader(copy['review'])
    with open('data/gst/invoice_template.csv', 'rb') as template:
        st.download_button(copy['download'], template.read(), 'invoice_template.csv', 'text/csv')
    upload = st.file_uploader(copy['upload'], type='csv', key='gst_invoice_upload')
    st.caption(T('CSV limit: 2 MiB, 1,000 rows and 256 characters per field.'))
    demo = st.checkbox(copy['demo'], key='gst_demo')
    if upload:
        try:
            data = read_bounded(upload,MAX_CSV_BYTES)
            result = gst_store.validate_for_business(data, selected)
            st.dataframe(display_frame(result['preview']), hide_index=True)
            for group in result['documents']:
                with st.expander(T('Invoice {number} details',number=group['header']['document_number'])):
                    st.json(group['header'])
                    st.dataframe(display_frame(group['lines']), hide_index=True)
                    st.caption(T('Amounts in detail are integer paise; rate is in basis points.'))
            if upload.name.upper().startswith('DEMO_ONLY') and not demo:
                result['errors'].append({'row': 1, 'message': 'Mark this DEMO_ONLY file as fictional demo data.'})
            if result['errors']:
                st.error(T('Correct every error before saving; no rows have been saved.'))
                st.dataframe(display_frame([{**r,'message':error_text(r['message'])} for r in result['errors']]), hide_index=True)
            else:
                st.info(T('Check the source invoices, business identity, amounts and tax components. This does not determine GST eligibility.'))
                reviewed = st.checkbox(copy['reviewed'], key='gst_review_' + selected + hashlib.sha256(data).hexdigest() + str(demo))
                if st.button(copy['save_invoices'], disabled=not reviewed):
                    count = gst_store.save_reviewed(data, selected, upload.name, demo)
                    st.success(T('Saved {v0} reviewed invoice(s).', v0=count))
        except Exception as exc:
            st.error(error_text(exc))
    st.subheader(copy['saved_invoices'])
    records = gst_store.invoices(selected)
    if records:
        st.dataframe(display_frame(records), hide_index=True)
        ids = [row['id'] for row in records]
        chosen = st.selectbox(copy['id'], ids, key='loc_services_gst_ui.py_70')
        st.dataframe(display_frame(gst_store.lines(chosen, selected)), hide_index=True)
    else:
        st.caption(copy['none'])
