import streamlit as st
import json

from gerenciador import verificar_prazo

st.set_page_config(
    page_title="Gerenciador de Tarefas",
    page_icon="📋",
    layout="wide"
)

st.title("📋 Gerenciador de Tarefas")
st.write("Acompanhe suas tarefas e seus prazos.")

def carregar_tarefas():

    try:
        with open("tarefas.json", "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)

    except FileNotFoundError:
        return []


tarefas = carregar_tarefas()

total = len(tarefas)

concluidas = sum(
    1 for tarefa in tarefas
    if tarefa["status"] == "Concluída"
)

pendentes = sum(
    1 for tarefa in tarefas
    if tarefa["status"] == "Pendente"
)

atrasadas = sum(
    1 for tarefa in tarefas
    if verificar_prazo(tarefa).startswith("Atrasada")
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total", total)
col2.metric("Pendentes", pendentes)
col3.metric("Concluídas", concluidas)
col4.metric("Atrasadas", atrasadas)

import pandas as pd

dados = {
    "Situação": ["Pendentes", "Concluídas", "Atrasadas"],
    "Quantidade": [pendentes, concluidas, atrasadas]
}

df = pd.DataFrame(dados)

st.subheader("📊 Visão geral das tarefas")

st.bar_chart(
    df,
    x="Situação",
    y="Quantidade"
)