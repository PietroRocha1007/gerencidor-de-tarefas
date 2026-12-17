import json
import os
import sys
import tempfile
import types
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).with_name("app.py")


class TaskManagerAppTests(unittest.TestCase):
    def setUp(self):
        self.previous_directory = os.getcwd()
        self.temporary_directory = tempfile.TemporaryDirectory()
        os.chdir(self.temporary_directory.name)
        self.auth_module = types.ModuleType("autenticacao")
        self.auth_module.cadastrar_usuario = Mock()
        self.auth_module.fazer_login = Mock(
            return_value=types.SimpleNamespace(
                session=types.SimpleNamespace(access_token="test-token")
            )
        )
        self.auth_module.fazer_logout = Mock()
        self.previous_auth_module = sys.modules.get("autenticacao")
        sys.modules["autenticacao"] = self.auth_module

    def tearDown(self):
        if self.previous_auth_module is None:
            del sys.modules["autenticacao"]
        else:
            sys.modules["autenticacao"] = self.previous_auth_module
        os.chdir(self.previous_directory)
        self.temporary_directory.cleanup()

    def run_app(self, authenticated=True):
        app = AppTest.from_file(str(APP_PATH))
        if authenticated:
            app.session_state["sessao_autenticacao"] = types.SimpleNamespace(
                access_token="test-token"
            )
        return app.run()

    def save_tasks(self, tasks):
        Path("tarefas.json").write_text(
            json.dumps(tasks, ensure_ascii=False),
            encoding="utf-8",
        )

    def read_tasks(self):
        return json.loads(Path("tarefas.json").read_text(encoding="utf-8"))

    def test_adds_task_and_saves_it_to_json(self):
        app = self.run_app()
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
        app = self.run_app()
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
        app = self.run_app()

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

    def test_requires_authentication_before_showing_task_manager(self):
        app = self.run_app(authenticated=False)

        self.assertFalse(app.exception)
        self.assertEqual([tab.label for tab in app.tabs], ["Login", "Cadastro"])
        self.assertFalse(
            any(widget.key == "nome_nova_tarefa" for widget in app.text_input)
        )

    def test_rejects_mismatched_and_short_registration_passwords(self):
        app = self.run_app(authenticated=False)
        app.text_input(key="email_cadastro").set_value("pessoa@example.com")
        app.text_input(key="senha_cadastro").set_value("senha123")
        app.text_input(key="confirmar_senha").set_value("senha456")
        app.form_submit_button(key="cadastrar").click().run()

        self.assertFalse(app.exception)
        self.assertIn("As senhas não coincidem.", app.warning[0].value)
        self.auth_module.cadastrar_usuario.assert_not_called()

        app.text_input(key="senha_cadastro").set_value("12345")
        app.text_input(key="confirmar_senha").set_value("12345")
        app.form_submit_button(key="cadastrar").click().run()

        self.assertFalse(app.exception)
        self.assertIn("pelo menos 6 caracteres", app.warning[0].value)
        self.auth_module.cadastrar_usuario.assert_not_called()

    def test_registration_reports_email_confirmation_requirement(self):
        self.auth_module.cadastrar_usuario.return_value = types.SimpleNamespace(
            session=None
        )
        app = self.run_app(authenticated=False)
        app.text_input(key="email_cadastro").set_value("pessoa@example.com")
        app.text_input(key="senha_cadastro").set_value("senha123")
        app.text_input(key="confirmar_senha").set_value("senha123")
        app.form_submit_button(key="cadastrar").click().run()

        self.assertFalse(app.exception)
        self.auth_module.cadastrar_usuario.assert_called_once_with(
            "pessoa@example.com",
            "senha123",
        )
        self.assertIn("Confirme seu e-mail", app.success[0].value)

    def test_login_stores_session_and_logout_ends_it(self):
        app = self.run_app(authenticated=False)
        app.text_input(key="email_login").set_value("pessoa@example.com")
        app.text_input(key="senha_login").set_value("senha123")
        app.form_submit_button(key="entrar").click().run()

        self.assertFalse(app.exception)
        self.auth_module.fazer_login.assert_called_once_with(
            "pessoa@example.com",
            "senha123",
        )
        self.assertEqual(
            app.session_state["sessao_autenticacao"].access_token,
            "test-token",
        )
        self.assertTrue(app.text_input(key="nome_nova_tarefa"))

        app.button(key="sair").click().run()

        self.assertFalse(app.exception)
        self.auth_module.fazer_logout.assert_called_once_with()
        self.assertIsNone(app.session_state.get("sessao_autenticacao"))
        self.assertTrue(app.tabs)


if __name__ == "__main__":
    unittest.main()
