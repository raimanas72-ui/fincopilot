"""Local brand assets; fall back to PNG and then accessible text."""
from pathlib import Path
import streamlit as st

ASSETS = Path(__file__).resolve().parent / 'assets' / 'branding'


def favicon():
    path = ASSETS / 'favicon.png'
    return str(path) if path.is_file() else '₹'


def sidebar_logo():
    for extension in ('svg', 'png'):
        horizontal = ASSETS / f'horizontal.{extension}'
        icon = ASSETS / f'icon.{extension}'
        if not horizontal.is_file() or not icon.is_file():
            continue
        try:
            st.logo(str(horizontal), icon_image=str(icon), size='large')
            return
        except (OSError, ValueError):
            continue
    st.sidebar.write('FinCopilot')


def login_logo():
    for extension in ('svg', 'png'):
        path = ASSETS / f'login.{extension}'
        if not path.is_file():
            continue
        try:
            st.image(str(path), width=210, alt='FinCopilot')
            return
        except (OSError, ValueError):
            continue
    st.markdown('**FinCopilot**')
