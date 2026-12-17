from datetime import date


NOME_TABELA = "tarefas"


def _formatar_tarefa(registro):
    prazo = registro.get("prazo")
    if prazo:
        if not isinstance(prazo, date):
            prazo = date.fromisoformat(str(prazo)[:10])
        prazo = prazo.strftime("%d/%m/%Y")
    else:
        prazo = ""

    return {
        "id": str(registro["id"]),
        "nome": registro["nome"],
        "status": registro["status"],
        "prazo": prazo,
    }


def carregar_tarefas(cliente):
    resposta = (
        cliente.table(NOME_TABELA)
        .select("id,nome,status,prazo")
        .order("created_at")
        .order("id")
        .execute()
    )
    return [_formatar_tarefa(registro) for registro in resposta.data]


def adicionar_tarefa(cliente, nome, prazo):
    resposta = (
        cliente.table(NOME_TABELA)
        .insert(
            {
                "nome": nome,
                "status": "Pendente",
                "prazo": prazo.isoformat() if prazo else None,
            },
            returning="representation",
        )
        .execute()
    )
    if not resposta.data:
        raise RuntimeError("Supabase did not return the created task.")

    registro = resposta.data[0] if isinstance(resposta.data, list) else resposta.data
    return _formatar_tarefa(registro)


def concluir_tarefa(cliente, tarefa_id):
    resposta = (
        cliente.table(NOME_TABELA)
        .update({"status": "Concluída"})
        .eq("id", tarefa_id)
        .select("id")
        .execute()
    )
    if not resposta.data:
        raise LookupError("Task was not found or is not accessible.")


def excluir_tarefa(cliente, tarefa_id):
    resposta = (
        cliente.table(NOME_TABELA)
        .delete()
        .eq("id", tarefa_id)
        .select("id")
        .execute()
    )
    if not resposta.data:
        raise LookupError("Task was not found or is not accessible.")
