import json
from datetime import date, datetime

import pandas as pd
import streamlit as st

from gerenciador import verificar_prazo


ARQUIVO_TAREFAS = "tarefas.json"
DIAS_ALERTA = 3

st.set_page_config(
    page_title="Gerenciador de Tarefas",
    page_icon="📋",
    layout="wide",
)


def carregar_tarefas():
    try:
        with open(ARQUIVO_TAREFAS, "r", encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        return []


def salvar_tarefas(tarefas):
    with open(ARQUIVO_TAREFAS, "w", encoding="utf-8") as arquivo:
        json.dump(tarefas, arquivo, indent=4, ensure_ascii=False)


st.title("Gerenciador de tarefas", icon=":material/checklist:")
st.write("Acompanhe suas tarefas e seus prazos.")

if "mensagem_sucesso" in st.session_state:
    st.success(st.session_state.pop("mensagem_sucesso"))

with st.container(border=True):
    st.subheader("Adicionar tarefa")
    with st.form("form_adicionar_tarefa", clear_on_submit=True):
        nome_nova_tarefa = st.text_input("Nome da tarefa", key="nome_nova_tarefa")
        prazo_nova_tarefa = st.date_input(
            "Prazo",
            value=date.today(),
            format="DD/MM/YYYY",
            key="prazo_nova_tarefa",
        )
        adicionar = st.form_submit_button(
            "Adicionar tarefa",
            type="primary",
            key="adicionar_tarefa",
        )

tarefas = carregar_tarefas()

if adicionar:
    nome = nome_nova_tarefa.strip()
    if not nome:
        st.warning("Informe o nome da tarefa.")
    else:
        tarefa = {
            "nome": nome,
            "status": "Pendente",
            "prazo": prazo_nova_tarefa.strftime("%d/%m/%Y"),
        }
        tarefas.append(tarefa)
        salvar_tarefas(tarefas)
        st.success(f"Tarefa '{nome}' adicionada.")

total = len(tarefas)
concluidas = sum(1 for tarefa in tarefas if tarefa["status"] == "Concluída")
pendentes = sum(1 for tarefa in tarefas if tarefa["status"] == "Pendente")
atrasadas = sum(
    1 for tarefa in tarefas if verificar_prazo(tarefa).startswith("Atrasada")
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total", total, border=True)
col2.metric("Pendentes", pendentes, border=True)
col3.metric("Concluídas", concluidas, border=True)
col4.metric("Atrasadas", atrasadas, border=True)

atrasadas_lista = []
proximas_lista = []
quantidades_prazo = {
    "Atrasadas": 0,
    "Vencem em até 3 dias": 0,
    "No prazo": 0,
    "Sem prazo": 0,
}
for tarefa in tarefas:
    if tarefa["status"] != "Pendente":
        continue

    if not tarefa["prazo"]:
        quantidades_prazo["Sem prazo"] += 1
        continue

    prazo = datetime.strptime(tarefa["prazo"], "%d/%m/%Y").date()
    dias_restantes = (prazo - date.today()).days
    if dias_restantes < 0:
        atrasadas_lista.append(tarefa)
        quantidades_prazo["Atrasadas"] += 1
    elif dias_restantes <= DIAS_ALERTA:
        proximas_lista.append(tarefa)
        quantidades_prazo["Vencem em até 3 dias"] += 1
    else:
        quantidades_prazo["No prazo"] += 1

st.subheader("Alertas de prazo")
if atrasadas_lista:
    detalhes = "\n".join(
        f"- **{tarefa['nome']}** — prazo {tarefa['prazo']}"
        for tarefa in atrasadas_lista
    )
    st.error(
        detalhes,
        title="Tarefas atrasadas",
        icon=":material/event_busy:",
    )
if proximas_lista:
    detalhes = "\n".join(
        f"- **{tarefa['nome']}** — prazo {tarefa['prazo']}"
        for tarefa in proximas_lista
    )
    st.warning(
        detalhes,
        title=f"Vencimentos nos próximos {DIAS_ALERTA} dias",
        icon=":material/schedule:",
    )
if not atrasadas_lista and not proximas_lista:
    st.info("Nenhuma tarefa atrasada ou próxima do vencimento.")

st.subheader("Visão geral das tarefas", icon=":material/insights:")
if tarefas:
    categorias_prazo = list(quantidades_prazo)
    valores_prazo = list(quantidades_prazo.values())

    col_status, col_prazos = st.columns([1, 1.4])
    with col_status:
        with st.container(border=True):
            st.markdown("**Andamento**")
            st.caption("Distribuição das tarefas por status.")
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "item", "valueFormatter": "%,d"},
                    "legend": {"bottom": 0},
                    "series": [
                        {
                            "type": "pie",
                            "radius": ["45%", "70%"],
                            "center": ["50%", "44%"],
                            "avoidLabelOverlap": True,
                            "label": {"show": False},
                            "itemStyle": {"borderRadius": 5},
                            "data": [
                                {"name": "Pendentes", "value": pendentes},
                                {"name": "Concluídas", "value": concluidas},
                            ],
                        }
                    ],
                },
                height=320,
                alt="Distribuição das tarefas entre pendentes e concluídas",
            )

    with col_prazos:
        with st.container(border=True):
            st.markdown("**Prazos das tarefas pendentes**")
            st.caption("Vencimentos agrupados por urgência.")
            st.echarts_chart(
                {
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "valueFormatter": "%,d",
                    },
                    "grid": {"left": "5%", "right": "12%", "containLabel": True},
                    "xAxis": {"type": "value", "minInterval": 1},
                    "yAxis": {
                        "type": "category",
                        "inverse": True,
                        "data": categorias_prazo,
                    },
                    "series": [
                        {
                            "type": "bar",
                            "data": valores_prazo,
                            "barMaxWidth": 32,
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "{c}",
                            },
                        }
                    ],
                },
                height=320,
                alt="Quantidade de tarefas pendentes por situação do prazo",
            )
else:
    st.info("Cadastre uma tarefa para visualizar o resumo do andamento e dos prazos.")

st.subheader("Tarefas cadastradas")
busca = st.text_input(
    "Buscar tarefa",
    placeholder="Digite o nome de uma tarefa",
    key="buscar_tarefa",
)
indices_visiveis = [
    indice
    for indice, tarefa in enumerate(tarefas)
    if busca.strip().casefold() in tarefa["nome"].casefold()
]

if indices_visiveis:
    linhas = [
        {
            "Nome": tarefas[indice]["nome"],
            "Status": tarefas[indice]["status"],
            "Prazo": tarefas[indice]["prazo"],
            "Situação do prazo": verificar_prazo(tarefas[indice]),
        }
        for indice in indices_visiveis
    ]
    st.dataframe(
        pd.DataFrame(linhas),
        hide_index=True,
        alt="Tarefas cadastradas, status e situação dos prazos",
    )
    st.caption(f"Exibindo {len(indices_visiveis)} de {total} tarefa(s).")

    opcoes_tarefas = {
        f"{tarefas[indice]['nome']} — {tarefas[indice]['prazo']} (#{indice + 1})": indice
        for indice in indices_visiveis
    }
    tarefa_selecionada = st.selectbox(
        "Selecione uma tarefa para concluir ou excluir",
        options=list(opcoes_tarefas),
        key="tarefa_selecionada_para_acao",
    )
    indice_selecionado = opcoes_tarefas[tarefa_selecionada]
    tarefa_selecionada_dados = tarefas[indice_selecionado]

    concluir_coluna, excluir_coluna = st.columns(2)
    if concluir_coluna.button(
        "Concluir tarefa",
        key="concluir_tarefa",
        disabled=tarefa_selecionada_dados["status"] == "Concluída",
    ):
        tarefa_selecionada_dados["status"] = "Concluída"
        salvar_tarefas(tarefas)
        st.session_state["mensagem_sucesso"] = (
            f"Tarefa '{tarefa_selecionada_dados['nome']}' concluída."
        )
        st.rerun()

    if excluir_coluna.button(
        "Excluir tarefa",
        key="excluir_tarefa",
        type="secondary",
    ):
        tarefa_excluida = tarefas.pop(indice_selecionado)
        salvar_tarefas(tarefas)
        st.session_state["mensagem_sucesso"] = (
            f"Tarefa '{tarefa_excluida['nome']}' excluída."
        )
        st.rerun()
else:
    st.info("Nenhuma tarefa encontrada." if busca else "Nenhuma tarefa cadastrada.")
