import json
from datetime import datetime, date

tarefas = []

def salvar_tarefas():
    with open("tarefas.json", "w", encoding="utf-8") as arquivo:
        json.dump(tarefas, arquivo, indent=4, ensure_ascii=False)


def mostrar_menu():
    print("\n" + "=" * 50)
    print("             GERENCIADOR DE TAREFAS")
    print("=" * 50)
    print("  [1] Adicionar tarefa")
    print("  [2] Mostrar tarefas")
    print("  [3] Buscar tarefa")
    print("  [4] Verificar o prazo da tarefa")   
    print("  [5] Concluir tarefa")
    print("  [6] Excluir tarefa")
    print("  [7 ] Sair")
    print("-" * 50)

def carregar_tarefas():
    global tarefas

    try:
        with open("tarefas.json", "r", encoding="utf-8") as arquivo:
            tarefas = json.load(arquivo)

    except FileNotFoundError:
        tarefas = []


def adicionar_tarefa():
    tarefas_nome = input(">> Nome da tarefa: ").strip()
    tarefas_status = input(">> Status (Pendente/Concluída): ").strip().lower()
    if tarefas_status == "pendente":
        tarefas_status = "Pendente"
    elif tarefas_status == "concluída":
        tarefas_status = "Concluída"
    else:
        print("! Status inválido. A tarefa será adicionada como 'Pendente'.")
        tarefas_status = "Pendente"

    while True:
     prazo = input(">> Digite o prazo (DD/MM/AAAA): ").strip()

     try:
        prazo_data = datetime.strptime(prazo, "%d/%m/%Y").date()
        break

     except ValueError:
        print("! Data inválida. Digite novamente.")

    tarefa = {
        "nome": tarefas_nome,
        "status": tarefas_status,
        "prazo": prazo
    }
    tarefas.append(tarefa)
    salvar_tarefas()
    print("-" * 50)
    print(f"+ Tarefa '{tarefas_nome}' adicionada com sucesso!")


def mostrar_tarefas():
    print("\n--- TAREFAS CADASTRADAS " + "-" * 26)
    if not tarefas:
        print("  (Nenhuma tarefa cadastrada.)")
        print("-" * 50)
        return

    for i, tarefa in enumerate(tarefas, start=1):
     situacao = verificar_prazo(tarefa)

    print(f"  {i:02} | Nome: {tarefa['nome']} | Status: {tarefa['status']} | Prazo: {situacao}")

def buscar_tarefa():
    if not tarefas:
        print("! Nenhuma tarefa cadastrada. Adicione uma tarefa primeiro.")
        return

    tarefa_buscada = input(">> Nome da tarefa que deseja buscar: ").strip()
    for tarefa in tarefas:
        if tarefa["nome"] == tarefa_buscada:
            print("-" * 50)
            print("  TAREFA ENCONTRADA")
            print(f"  Nome   : {tarefa['nome']}")
            print(f"  Status : {tarefa['status']}")
            print("-" * 50)
            return
    print("! Tarefa não encontrada.")

def verificar_prazo(tarefa):
   if not tarefa["prazo"]:
        return "Sem prazo definido"
   
   prazo = datetime.strptime(tarefa["prazo"], "%d/%m/%Y").date()
   hoje = date.today()

   diferenca = (prazo - hoje).days

   if tarefa["status"] == "Concluída":
        return "Concluída"

   elif diferenca < 0:
        return f"Atrasada há {abs(diferenca)} dias"

   elif diferenca == 0:
        return "Vence hoje!"
   else:
        return f"No prazo: faltam {diferenca} dias"



def concluir_tarefa():
    if not tarefas:
        print("! Nenhuma tarefa cadastrada. Adicione uma tarefa primeiro.")
        return

    tarefa_concluida = input(">> Nome da tarefa que deseja concluir: ").strip()
    for tarefa in tarefas:
        if tarefa["nome"] == tarefa_concluida:
            tarefa["status"] = "Concluída"
            salvar_tarefas()
            print(f"+ Tarefa '{tarefa['nome']}' marcada como concluída.")
            return
    print("! Tarefa não encontrada.")


def excluir_tarefa():
    if not tarefas:
        print("! Nenhuma tarefa cadastrada. Adicione uma tarefa primeiro.")
        return

    tarefa_excluida = input(">> Nome da tarefa que deseja excluir: ").strip()
    for tarefa in tarefas:
        if tarefa["nome"] == tarefa_excluida:
            tarefas.remove(tarefa)
            salvar_tarefas()
            print(f"+ Tarefa '{tarefa['nome']}' excluída com sucesso.")
            return
    print("! Tarefa não encontrada.")


if __name__ == "__main__":
 carregar_tarefas()
 while True:
    mostrar_menu()
    opcao = input("Escolha uma opção: ")

    if opcao == "1":
        adicionar_tarefa()
    elif opcao == "2":
        mostrar_tarefas()
    elif opcao == "3":
        buscar_tarefa()
    elif opcao == "4":
        verificar_prazo()
    elif opcao == "5":
        concluir_tarefa()
    elif opcao == "6":
        excluir_tarefa()
    elif opcao == "7":
        print("\n" + "=" * 50)
        print("  Encerrando o programa. Até logo!")
        print("=" * 50)
        break
    else:
        print("! Opção inválida. Escolha uma opção de 1 a 7.")


