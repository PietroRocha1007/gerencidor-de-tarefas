import logging
from datetime import date, datetime

import pandas as pd
import streamlit as st
from supabase_auth.errors import AuthApiError

from autenticacao import cadastrar_usuario, fazer_login, fazer_logout
from conexao import criar_cliente
from gerenciador import verificar_prazo
from tarefas_supabase import (
    adicionar_tarefa as adicionar_tarefa_db,
    carregar_tarefas,
    concluir_tarefa as concluir_tarefa_db,
    excluir_tarefa as excluir_tarefa_db,
)


LOGGER = logging.getLogger(__name__)
DIAS_ALERTA = 3

st.set_page_config(
    page_title="Gerenciador de Tarefas",
    page_icon="📋",
    layout="wide",
)


if "cliente_supabase" not in st.session_state:
    try:
        st.session_state["cliente_supabase"] = criar_cliente()
    except Exception:
        LOGGER.exception("Supabase client initialization failed.")
        st.error(
            "Não foi possível conectar ao serviço de autenticação. "
            "Verifique a configuração do aplicativo."
        )
        st.stop()
cliente_supabase = st.session_state["cliente_supabase"]

if "erro_logout" in st.session_state:
    st.error(st.session_state.pop("erro_logout"))

if st.session_state.get("sessao_autenticacao") is None:
    aba_login, aba_cadastro = st.tabs(["Login", "Cadastro"])

    with aba_login:
        with st.form("form_login", clear_on_submit=True):
            email_login = st.text_input("E-mail", key="email_login")
            senha_login = st.text_input(
                "Senha",
                type="password",
                key="senha_login",
            )
            entrar = st.form_submit_button(
                "Entrar",
                type="primary",
                key="entrar",
            )

        if entrar:
            try:
                resposta = fazer_login(
                    cliente_supabase,
                    email_login.strip(),
                    senha_login,
                )
            except AuthApiError as erro:
                LOGGER.exception("Supabase login failed.")
                if erro.code == "invalid_credentials":
                    st.error("E-mail ou senha incorretos.")
                else:
                    st.error("Não foi possível fazer login. Tente novamente.")
            except Exception:
                LOGGER.exception("Unexpected error during Supabase login.")
                st.error("Não foi possível fazer login. Tente novamente.")
            else:
                if resposta.session is None:
                    st.error("E-mail ou senha incorretos.")
                else:
                    st.session_state["sessao_autenticacao"] = resposta.session
                    st.rerun()

    with aba_cadastro:
        with st.form("form_cadastro", clear_on_submit=True):
            email_cadastro = st.text_input("E-mail", key="email_cadastro")
            senha_cadastro = st.text_input(
                "Senha",
                type="password",
                key="senha_cadastro",
            )
            confirmar_senha = st.text_input(
                "Confirme a senha",
                type="password",
                key="confirmar_senha",
            )
            cadastrar = st.form_submit_button(
                "Cadastrar",
                type="primary",
                key="cadastrar",
            )

        if cadastrar:
            if senha_cadastro != confirmar_senha:
                st.warning("As senhas não coincidem.")
            elif len(senha_cadastro) < 6:
                st.warning("A senha deve ter pelo menos 6 caracteres.")
            else:
                try:
                    resposta = cadastrar_usuario(
                        cliente_supabase,
                        email_cadastro.strip(),
                        senha_cadastro,
                    )
                except Exception:
                    LOGGER.exception("Supabase registration failed.")
                    st.error(
                        "Não foi possível concluir o cadastro. "
                        "Verifique os dados ou tente novamente."
                    )
                else:
                    if resposta.session is None:
                        st.success(
                            "Cadastro realizado. Confirme seu e-mail para entrar."
                        )
                    else:
                        st.success(
                            "Cadastro realizado. Você já pode entrar sem confirmar o e-mail."
                        )

if st.session_state.get("sessao_autenticacao") is None:
    st.stop()

st.title("Gerenciador de tarefas", icon=":material/checklist:")
st.write("Acompanhe suas tarefas e seus prazos.")

with st.sidebar:
    if st.button("Sair", key="sair"):
        try:
            fazer_logout(cliente_supabase)
        except Exception:
            LOGGER.exception("Supabase logout failed.")
            st.session_state["erro_logout"] = (
                "A sessão foi encerrada localmente, mas não foi possível "
                "confirmar o logout no Supabase."
            )
        finally:
            st.session_state.pop("sessao_autenticacao", None)
            st.session_state.pop("cliente_supabase", None)
        st.rerun()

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

try:
    tarefas = carregar_tarefas(cliente_supabase)
except Exception:
    LOGGER.exception("Supabase task loading failed.")
    st.error(
        "Não foi possível carregar as tarefas. "
        "Verifique a configuração do banco de dados."
    )
    st.stop()

if adicionar:
    nome = nome_nova_tarefa.strip()
    if not nome:
        st.warning("Informe o nome da tarefa.")
    else:
        try:
            tarefa = adicionar_tarefa_db(
                cliente_supabase,
                nome,
                prazo_nova_tarefa,
            )
        except Exception:
            LOGGER.exception("Supabase task creation failed.")
            st.error("Não foi possível salvar a tarefa. Tente novamente.")
        else:
            tarefas.append(tarefa)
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
        try:
            concluir_tarefa_db(cliente_supabase, tarefa_selecionada_dados["id"])
        except Exception:
            LOGGER.exception("Supabase task completion failed.")
            st.error("Não foi possível concluir a tarefa. Tente novamente.")
        else:
            tarefa_selecionada_dados["status"] = "Concluída"
            st.session_state["mensagem_sucesso"] = (
                f"Tarefa '{tarefa_selecionada_dados['nome']}' concluída."
            )
            st.rerun()

    if excluir_coluna.button(
        "Excluir tarefa",
        key="excluir_tarefa",
        type="secondary",
    ):
        try:
            excluir_tarefa_db(cliente_supabase, tarefa_selecionada_dados["id"])
        except Exception:
            LOGGER.exception("Supabase task deletion failed.")
            st.error("Não foi possível excluir a tarefa. Tente novamente.")
        else:
            tarefa_excluida = tarefas.pop(indice_selecionado)
            st.session_state["mensagem_sucesso"] = (
                f"Tarefa '{tarefa_excluida['nome']}' excluída."
            )
            st.rerun()
else:
    st.info("Nenhuma tarefa encontrada." if busca else "Nenhuma tarefa cadastrada.")
