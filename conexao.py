import base64
import binascii
import json
import os

from dotenv import load_dotenv
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client


def _eh_chave_service_role(chave):
    if chave.startswith("sb_secret_"):
        return True

    partes = chave.split(".")
    if len(partes) != 3:
        return False

    segmento = partes[1]
    segmento += "=" * (-len(segmento) % 4)
    try:
        claims = json.loads(
            base64.urlsafe_b64decode(segmento).decode("utf-8")
        )
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return False

    return isinstance(claims, dict) and claims.get("role") == "service_role"


def _obter_credenciais():
    load_dotenv()

    try:
        secrets = st.secrets
        url = secrets.get("SUPABASE_URL")
        chave = secrets.get("SUPABASE_KEY")
    except StreamlitSecretNotFoundError:
        url = None
        chave = None

    url = url or os.getenv("SUPABASE_URL")
    chave = chave or os.getenv("SUPABASE_KEY")

    if not url or not chave:
        raise ValueError("As configurações do Supabase não foram encontradas.")
    if _eh_chave_service_role(chave):
        raise ValueError(
            "Use somente uma chave publishable ou anon no aplicativo."
        )

    return url, chave


def criar_cliente():
    url, chave = _obter_credenciais()
    return create_client(url, chave)