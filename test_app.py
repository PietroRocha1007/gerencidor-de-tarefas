import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).with_name("app.py")


class TaskManagerAppTests(unittest.TestCase):
    def setUp(self):
        self.previous_directory = os.getcwd()
        self.temporary_directory = tempfile.TemporaryDirectory()
        os.chdir(self.temporary_directory.name)

    def tearDown(self):
        os.chdir(self.previous_directory)
        self.temporary_directory.cleanup()

    def save_tasks(self, tasks):
        Path("tarefas.json").write_text(
            json.dumps(tasks, ensure_ascii=False),
            encoding="utf-8",
        )

    def read_tasks(self):
        return json.loads(Path("tarefas.json").read_text(encoding="utf-8"))

    def test_adds_task_and_saves_it_to_json(self):
        app = AppTest.from_file(str(APP_PATH)).run()
        prazo = date.today() + timedelta(days=2)
        app.text_input(key="nome_nova_tarefa").set_value("Estudar Python")
        app.date_input(key="prazo_nova_tarefa").set_value(prazo)
        app.form_submit_button(key="adicionar_tarefa").click().run()

        self.assertFalse(app.exception)
        self.assertEqual(
            self.read_tasks(),
            [
                {
                    "nome": "Estudar Python",
                    "status": "Pendente",
                    "prazo": prazo.strftime("%d/%m/%Y"),
                }
            ],
        )

    def test_search_complete_and_delete_tasks(self):
        self.save_tasks(
            [
                {
                    "nome": "Tarefa Alpha",
                    "status": "Pendente",
                    "prazo": (date.today() + timedelta(days=10)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Tarefa Beta",
                    "status": "Pendente",
                    "prazo": (date.today() + timedelta(days=10)).strftime("%d/%m/%Y"),
                },
            ]
        )
        app = AppTest.from_file(str(APP_PATH)).run()
        app.text_input(key="buscar_tarefa").set_value("alpha").run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe[0].value), 1)

        app.button(key="concluir_tarefa").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.read_tasks()[0]["status"], "Concluída")

        app.button(key="excluir_tarefa").click().run()
        self.assertFalse(app.exception)
        self.assertEqual([task["nome"] for task in self.read_tasks()], ["Tarefa Beta"])

    def test_alerts_include_deadlines_within_three_days_only(self):
        self.save_tasks(
            [
                {
                    "nome": "Prazo próximo",
                    "status": "Pendente",
                    "prazo": (date.today() + timedelta(days=3)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Prazo próximo 2",
                    "status": "Pendente",
                    "prazo": (date.today() + timedelta(days=1)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Prazo distante",
                    "status": "Pendente",
                    "prazo": (date.today() + timedelta(days=4)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Prazo vencido",
                    "status": "Pendente",
                    "prazo": (date.today() - timedelta(days=1)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Prazo vencido 2",
                    "status": "Pendente",
                    "prazo": (date.today() - timedelta(days=2)).strftime("%d/%m/%Y"),
                },
                {
                    "nome": "Tarefa concluída",
                    "status": "Concluída",
                    "prazo": date.today().strftime("%d/%m/%Y"),
                },
            ]
        )
        app = AppTest.from_file(str(APP_PATH)).run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.warning), 1)
        self.assertIn("Prazo próximo", app.warning[0].value)
        self.assertIn("Prazo próximo 2", app.warning[0].value)
        self.assertEqual(app.warning[0].value.count("\n"), 1)
        self.assertNotIn("Prazo distante", app.warning[0].value)
        self.assertEqual(len(app.error), 1)
        self.assertIn("Prazo vencido", app.error[0].value)
        self.assertIn("Prazo vencido 2", app.error[0].value)
        self.assertEqual(app.error[0].value.count("\n"), 1)
        self.assertNotIn("Tarefa concluída", app.error[0].value)
        self.assertEqual(len(app.echarts_chart), 2)
        status_chart = app.echarts_chart[0].spec
        self.assertEqual(status_chart["series"][0]["type"], "pie")
        self.assertFalse(status_chart["series"][0]["label"]["show"])
        self.assertEqual(
            status_chart["series"][0]["data"],
            [
                {"name": "Pendentes", "value": 5},
                {"name": "Concluídas", "value": 1},
            ],
        )

        deadline_chart = app.echarts_chart[1].spec
        self.assertEqual(deadline_chart["series"][0]["type"], "bar")
        self.assertEqual(
            deadline_chart["yAxis"]["data"],
            ["Atrasadas", "Vencem em até 3 dias", "No prazo", "Sem prazo"],
        )
        self.assertEqual(deadline_chart["series"][0]["data"], [2, 2, 1, 0])


if __name__ == "__main__":
    unittest.main()
