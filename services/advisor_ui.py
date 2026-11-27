"""Optional local conversational advisor alongside the existing question route."""
import streamlit as st
from services import advisor, advisor_store
from services.locale_runtime import T, language, error_text
from services.audio_player import speech_player


def render(month):
    lang=language()
    with st.expander(T('Conversational advisor'), expanded=False):
        st.caption(T('Local, read-only advice. Estimates and user-supplied assumptions require review.'))
        if st.button(T('Start a new conversation'), key='advisor_new'):
            st.session_state['advisor_conversation_id']=advisor_store.create()
            st.session_state.pop('advisor_selector', None)
            st.session_state.pop('advisor_latest_audio', None)
            st.session_state.pop('advisor_input', None)
        recent=advisor_store.recent()
        ids=[r['id'] for r in recent]
        current=st.session_state.get('advisor_conversation_id')
        if current not in ids and ids: current=ids[0]; st.session_state['advisor_conversation_id']=current
        if not current:
            st.info(T('Start a conversation to ask a question.'))
            return
        selected=st.selectbox(T('Conversation'), ids, index=ids.index(current),
                              format_func=lambda ident: next(r['updated_at'] for r in recent if r['id']==ident)+' · '+ident[:6], key='advisor_selector')
        if selected != current:
            current=selected; st.session_state['advisor_conversation_id']=current
        state=advisor_store.load(current)
        for i, message in enumerate(state['messages']):
            with st.chat_message(message['role']):
                st.write(message['text'])
                facts=message.get('facts')
                if facts:
                    with st.expander(T('Evidence and assumptions')):
                        st.json(facts)
        if state.get('waiting') and state['messages'] and state['messages'][-1].get('language') != lang:
            st.info(advisor.COPY[lang][state['waiting']])
        prompt=st.text_area(T('Your question or follow-up'), key='advisor_input', max_chars=4000)
        if st.button(T('Ask advisor'), key='advisor_ask', disabled=not prompt.strip()):
            try:
                state, response=advisor.respond(state,prompt,month,lang)
                advisor_store.save(current,state)
                st.session_state['advisor_latest_audio']={'id':current,'text':response['text'],'language':lang}
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.warning(error_text(exc))
        latest=st.session_state.get('advisor_latest_audio')
        if latest and latest['id']==current and latest['language']==lang:
            speech_player(latest['text'],key='advisor_response',language=lang)
