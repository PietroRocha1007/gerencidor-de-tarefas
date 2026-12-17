import unittest
from unittest.mock import Mock

from migrar_tarefas_json import importar_tarefas, normalizar_tarefas


class JsonTaskMigrationTests(unittest.TestCase):
    def test_normalizes_records_without_changing_the_source_data(self):
        original = [
            {
                "nome": "Planejar sprint",
                "status": "Pendente",
                "prazo": "20/12/2026",
            }
        ]

        normalized = normalizar_tarefas(original)

        self.assertEqual(
            normalized,
            [
                {
                    "nome": "Planejar sprint",
                    "status": "Pendente",
                    "prazo": "2026-12-20",
                    "legacy_key": "tarefas-json-v1:000001",
                }
            ],
        )
        self.assertEqual(original[0]["prazo"], "20/12/2026")

    def test_rejects_invalid_records_before_any_import(self):
        with self.assertRaises(ValueError):
            normalizar_tarefas(
                [{"nome": "Tarefa", "status": "Iniciada", "prazo": ""}]
            )

        with self.assertRaises(ValueError):
            normalizar_tarefas(
                [{"nome": "Tarefa", "status": "Pendente", "prazo": "not-a-date"}]
            )

    def test_import_uses_authenticated_user_and_idempotent_legacy_keys(self):
        client = Mock()
        query = client.table.return_value
        query.upsert.return_value.execute.return_value = object()

        importar_tarefas(
            client,
            [
                {
                    "nome": "Planejar sprint",
                    "status": "Pendente",
                    "prazo": "20/12/2026",
                }
            ],
            "authenticated-user-id",
        )

        client.table.assert_called_once_with("tarefas")
        query.upsert.assert_called_once_with(
            [
                {
                    "nome": "Planejar sprint",
                    "status": "Pendente",
                    "prazo": "2026-12-20",
                    "legacy_key": "tarefas-json-v1:000001",
                    "user_id": "authenticated-user-id",
                }
            ],
            on_conflict="user_id,legacy_key",
            ignore_duplicates=True,
        )


if __name__ == "__main__":
    unittest.main()
