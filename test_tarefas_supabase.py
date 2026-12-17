import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

from tarefas_supabase import (
    adicionar_tarefa,
    carregar_tarefas,
    concluir_tarefa,
    excluir_tarefa,
)


class SupabaseTaskStorageTests(unittest.TestCase):
    def setUp(self):
        self.cliente = Mock()
        self.consulta = Mock()
        self.cliente.table.return_value = self.consulta
        self.consulta.select.return_value = self.consulta
        self.consulta.order.return_value = self.consulta
        self.consulta.insert.return_value = self.consulta
        self.consulta.update.return_value = self.consulta
        self.consulta.delete.return_value = self.consulta
        self.consulta.eq.return_value = self.consulta

    def test_load_formats_deadlines_and_relies_on_authenticated_client_scope(self):
        self.consulta.execute.return_value = SimpleNamespace(
            data=[
                {
                    "id": "task-id",
                    "nome": "Revisar projeto",
                    "status": "Pendente",
                    "prazo": "2026-12-20",
                }
            ]
        )

        tarefas = carregar_tarefas(self.cliente)

        self.cliente.table.assert_called_once_with("tarefas")
        self.consulta.select.assert_called_once_with("id,nome,status,prazo")
        self.assertEqual(
            tarefas,
            [
                {
                    "id": "task-id",
                    "nome": "Revisar projeto",
                    "status": "Pendente",
                    "prazo": "20/12/2026",
                }
            ],
        )

    def test_create_omits_user_id_so_database_uses_auth_uid(self):
        self.consulta.execute.return_value = SimpleNamespace(
            data=[
                {
                    "id": "task-id",
                    "nome": "Estudar",
                    "status": "Pendente",
                    "prazo": "2026-12-20",
                }
            ]
        )

        tarefa = adicionar_tarefa(
            self.cliente,
            "Estudar",
            date(2026, 12, 20),
        )

        self.consulta.insert.assert_called_once_with(
            {
                "nome": "Estudar",
                "status": "Pendente",
                "prazo": "2026-12-20",
            },
            returning="representation",
        )
        self.assertNotIn("user_id", self.consulta.insert.call_args.args[0])
        self.assertEqual(tarefa["id"], "task-id")

    def test_complete_and_delete_are_scoped_by_task_id(self):
        self.consulta.execute.return_value = SimpleNamespace(data=[{"id": "task-id"}])

        concluir_tarefa(self.cliente, "task-id")
        self.consulta.update.assert_called_once_with({"status": "Concluída"})
        self.consulta.eq.assert_called_with("id", "task-id")

        self.consulta.reset_mock()
        self.consulta.execute.return_value = SimpleNamespace(data=[{"id": "task-id"}])
        excluir_tarefa(self.cliente, "task-id")
        self.consulta.delete.assert_called_once_with()
        self.consulta.eq.assert_called_once_with("id", "task-id")

    def test_mutations_fail_if_rls_returns_no_matching_row(self):
        self.consulta.execute.return_value = SimpleNamespace(data=[])

        with self.assertRaises(LookupError):
            concluir_tarefa(self.cliente, "other-users-task")

        with self.assertRaises(LookupError):
            excluir_tarefa(self.cliente, "other-users-task")


if __name__ == "__main__":
    unittest.main()
