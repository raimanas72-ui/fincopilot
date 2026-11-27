from services.locale_runtime import T, language, display_frame, column_config, error_text
"""Accessible guided-navigation cards for the Streamlit application."""
import streamlit as st
from services import tour_store
from services.tour_copy import COPY, PAGES


def _navigate(step):
    target = PAGES.get(step)
    if target:
        st.session_state['workspace_page'] = target
    st.rerun()


def _begin(step):
    tour_store.update('in_progress', step)
    st.session_state['_tour_active'] = True
    _navigate(step)


def _finish(status, step):
    tour_store.update(status, step)
    st.session_state.pop('_tour_active', None)
    st.rerun()


def render(language):
    copy = COPY.get(language, COPY['English'])
    start, skip_now, resume, back, next_, skip, done, take, step_word, of, close = copy['actions']
    with st.sidebar.expander(T('Help')):
        st.caption(T('Save any unfinished form before changing pages.'))
        if st.button(take, key='tour_help'):
            _begin(tour_store.STEPS[0])
    state = tour_store.progress()
    if not state:
        return
    if state['status'] == 'invalid':
        st.warning(T('Tour progress could not be read. Use Help to start again.'))
        return
    active = st.session_state.get('_tour_active', False)
    if state['status'] in ('not_started','in_progress') and not active:
        title, text = copy['welcome' if state['status'] == 'not_started' else 'resume']
        with st.container(border=True):
            st.subheader(title)
            st.write(text)
            a,b = st.columns(2)
            with a:
                if st.button(start if state['status']=='not_started' else resume, key='tour_start', type='primary'):
                    _begin(state['step_id'])
            with b:
                if st.button(skip_now, key='tour_skip_welcome'):
                    _finish('skipped', state['step_id'])
        return
    if state['status'] != 'in_progress' or not active:
        return
    step = state['step_id']
    index = tour_store.STEPS.index(step)
    target = PAGES.get(step)
    if not target:
        st.warning(T('This tour step is unavailable. Continue or skip the tour.'))
    with st.container(border=True, key='tour_guidance'):
        st.caption(f'{step_word} {index + 1} {of} {len(tour_store.STEPS)}')
        title, text = copy['steps'][index]
        st.subheader(title)
        st.write(text)
        if target and st.session_state.get('workspace_page') != target:
            st.info(T('This step is on: {page}',page=T(target)))
            if st.button(T('Open {page}',page=T(target)), key='tour_open_page'):
                _navigate(step)
        st.caption(T('Use the page below; the tour does not save records.'))
        a,b,c = st.columns(3)
        with a:
            if st.button(back, disabled=index==0, key='tour_back'):
                _begin(tour_store.STEPS[index-1])
        with b:
            if st.button(done if index==len(tour_store.STEPS)-1 else next_, key='tour_next', type='primary'):
                if index==len(tour_store.STEPS)-1:
                    _finish('completed', step)
                _begin(tour_store.STEPS[index+1])
        with c:
            if st.button(skip, key='tour_skip'):
                _finish('skipped', step)
        if st.button(close, key='tour_close', help=close):
            _finish('skipped', step)
