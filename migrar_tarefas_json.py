import getpass
import json
import logging
from datetime import datetime
from pathlib import Path

from autenticacao import fazer_login
from conexao import criar_cliente


LOGGER = logging.getLogger(__name__)
ARQUIVO_TAREFAS = Path(__file__).with_name("tarefas.json")
NOME_TABELA = "tarefas"


def normalizar_tarefas(tarefas):
    if not isinstance(tarefas, list):
        raise ValueError("The JSON root must be a list.")

    normalizadas = []
    for indice, tarefa in enumerate(tarefas, start=1):
        if not isinstance(tarefa, dict):
            raise ValueError(f"Task record {indice} must be an object.")

        nome = tarefa.get("nome")
        status = tarefa.get("status")
        prazo_original = tarefa.get("prazo")
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError(f"Task record {indice} has an invalid name.")
        if status not in {"Pendente", "Concluída"}:
            raise ValueError(f"Task record {indice} has an invalid status.")

        if prazo_original in (None, ""):
            prazo = None
        elif isinstance(prazo_original, str):
            prazo = datetime.strptime(prazo_original, "%d/%m/%Y").date().isoformat()
        else:
            raise ValueError(f"Task record {indice} has an invalid deadline.")

        normalizadas.append(
            {
                "nome": nome,
                "status": status,
                "prazo": prazo,
                "legacy_key": f"tarefas-json-v1:{indice:06d}",
            }
        )

    return normalizadas


def importar_tarefas(cliente, tarefas, user_id):
    if not user_id:
        raise ValueError("An authenticated user is required.")

    registros = [
        {**tarefa, "user_id": user_id}
        for tarefa in normalizar_tarefas(tarefas)
    ]
    if not registros:
        return

    (
        cliente.table(NOME_TABELA)
        .upsert(
            registros,
            on_conflict="user_id,legacy_key",
            ignore_duplicates=True,
        )
        .execute()
    )


def main():
    try:
        with ARQUIVO_TAREFAS.open("r", encoding="utf-8") as arquivo:
            tarefas = json.load(arquivo)
        normalizadas = normalizar_tarefas(tarefas)
        if not normalizadas:
            print("O JSON não contém tarefas. Nenhuma alteração foi feita.")
            return 0

        cliente = criar_cliente()
        email = input("E-mail da conta proprietária das tarefas: ").strip()
        senha = getpass.getpass("Senha (não será exibida): ")
        resposta = fazer_login(cliente, email, senha)
        sessao = resposta.session
        usuario = getattr(sessao, "user", None) if sessao else None
        user_id = getattr(usuario, "id", None)
        if not user_id:
            raise RuntimeError("Authentication did not return a user session.")

        print(
            f"{len(normalizadas)} tarefa(s) serão associadas à conta autenticada."
        )
        if input('Digite "IMPORTAR" para confirmar: ').strip() != "IMPORTAR":
            print("Importação cancelada. O JSON original foi preservado.")
            return 0

        importar_tarefas(cliente, tarefas, user_id)
    except Exception as erro:
        LOGGER.error("Task migration failed (%s).", type(erro).__name__)
        print(
            "A migração não foi concluída. O JSON original foi preservado; "
            "verifique a configuração e tente novamente."
        )
        return 1

    print(
        "Importação concluída. O JSON original permanece intacto. "
        "Reexecutar com o mesmo arquivo não duplica os registros importados."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
