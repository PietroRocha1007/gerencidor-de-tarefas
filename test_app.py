import os
import runpy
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
        self.connection_module = types.ModuleType("conexao")
        self.created_clients = []

        def create_client():
            client = Mock()
            client.authenticated_session = None
            self.created_clients.append(client)
            return client

        self.connection_module.criar_cliente = Mock(side_effect=create_client)
        self.tarefas_module = types.ModuleType("tarefas_supabase")
        self.tarefas_por_cliente = {}
        self.tarefas_iniciais = []
        self.next_task_id = 0

        def tarefas_do_cliente(cliente):
            chave_cliente = id(cliente)
            if chave_cliente not in self.tarefas_por_cliente:
                self.tarefas_por_cliente[chave_cliente] = [
                    dict(tarefa) for tarefa in self.tarefas_iniciais
                ]
            return self.tarefas_por_cliente[chave_cliente]

        def carregar_tarefas(cliente):
            return [dict(tarefa) for tarefa in tarefas_do_cliente(cliente)]

        def adicionar_tarefa(cliente, nome, prazo):
            self.next_task_id += 1
            tarefas = tarefas_do_cliente(cliente)
            tarefa = {
                "id": f"task-{self.next_task_id}",
                "nome": nome,
                "status": "Pendente",
                "prazo": prazo.strftime("%d/%m/%Y") if prazo else "",
            }
            tarefas.append(tarefa)
            return dict(tarefa)

        def concluir_tarefa(cliente, tarefa_id):
            next(
                tarefa
                for tarefa in tarefas_do_cliente(cliente)
                if tarefa["id"] == tarefa_id
            )["status"] = "Concluída"

        def excluir_tarefa(cliente, tarefa_id):
            tarefas = tarefas_do_cliente(cliente)
            tarefas[:] = [
                tarefa
                for tarefa in tarefas
                if tarefa["id"] != tarefa_id
            ]

        self.tarefas_module.carregar_tarefas = Mock(side_effect=carregar_tarefas)
        self.tarefas_module.adicionar_tarefa = Mock(side_effect=adicionar_tarefa)
        self.tarefas_module.concluir_tarefa = Mock(side_effect=concluir_tarefa)
        self.tarefas_module.excluir_tarefa = Mock(side_effect=excluir_tarefa)
        self.previous_auth_module = sys.modules.get("autenticacao")
        self.previous_connection_module = sys.modules.get("conexao")
        self.previous_tasks_module = sys.modules.get("tarefas_supabase")
        sys.modules["autenticacao"] = self.auth_module
        sys.modules["conexao"] = self.connection_module
        sys.modules["tarefas_supabase"] = self.tarefas_module

    def tearDown(self):
        if self.previous_auth_module is None:
            del sys.modules["autenticacao"]
        else:
            sys.modules["autenticacao"] = self.previous_auth_module
        if self.previous_connection_module is None:
            del sys.modules["conexao"]
        else:
            sys.modules["conexao"] = self.previous_connection_module
        if self.previous_tasks_module is None:
            del sys.modules["tarefas_supabase"]
        else:
            sys.modules["tarefas_supabase"] = self.previous_tasks_module
        os.chdir(self.previous_directory)
        self.temporary_directory.cleanup()

    def run_app(self, authenticated=True):
        app = AppTest.from_file(str(APP_PATH))
        if authenticated:
            app.session_state["sessao_autenticacao"] = types.SimpleNamespace(
                access_token="test-token"
            )
        return app.run()

    def submit_login(self, app, email):
        app.text_input(key="email_login").set_value(email)
        app.text_input(key="senha_login").set_value("test-password")
        return app.form_submit_button(key="entrar").click().run()

    def save_tasks(self, tasks):
        self.tarefas_iniciais = [
            {"id": f"task-{indice}", **tarefa}
            for indice, tarefa in enumerate(tasks, start=1)
        ]

    def save_tasks_for_client(self, client, tasks):
        self.tarefas_por_cliente[id(client)] = [
            {"id": f"task-{indice}", **tarefa}
            for indice, tarefa in enumerate(tasks, start=1)
        ]

    def read_tasks(self, client):
        return [
            dict(tarefa)
            for tarefa in self.tarefas_por_cliente[id(client)]
        ]

    def test_adds_task_and_saves_it_to_supabase(self):
        app = self.run_app()
        prazo = date.today() + timedelta(days=2)
        app.text_input(key="nome_nova_tarefa").set_value("Estudar Python")
        app.date_input(key="prazo_nova_tarefa").set_value(prazo)
        app.form_submit_button(key="adicionar_tarefa").click().run()

        self.assertFalse(app.exception)
        self.tarefas_module.adicionar_tarefa.assert_called_once_with(
            app.session_state["cliente_supabase"],
            "Estudar Python",
            prazo,
        )
        self.assertEqual(
            self.read_tasks(app.session_state["cliente_supabase"]),
            [
                {
                    "id": "task-1",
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
        self.tarefas_module.concluir_tarefa.assert_called_once_with(
            app.session_state["cliente_supabase"],
            "task-1",
        )
        self.assertEqual(
            self.read_tasks(app.session_state["cliente_supabase"])[0]["status"],
            "Concluída",
        )

        app.button(key="excluir_tarefa").click().run()
        self.assertFalse(app.exception)
        self.tarefas_module.excluir_tarefa.assert_called_once_with(
            app.session_state["cliente_supabase"],
            "task-1",
        )
        self.assertEqual(
            [
                task["nome"]
                for task in self.read_tasks(app.session_state["cliente_supabase"])
            ],
            ["Tarefa Beta"],
        )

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
        self.assertFalse(app.title)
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
            app.session_state["cliente_supabase"],
            "pessoa@example.com",
            "senha123",
        )
        self.assertIn("Confirme seu e-mail", app.success[0].value)

    def test_registration_error_is_sanitized_in_the_ui(self):
        self.auth_module.cadastrar_usuario.side_effect = RuntimeError(
            "sensitive Supabase diagnostic"
        )
        app = self.run_app(authenticated=False)
        app.text_input(key="email_cadastro").set_value("pessoa@example.com")
        app.text_input(key="senha_cadastro").set_value("senha123")
        app.text_input(key="confirmar_senha").set_value("senha123")
        app.form_submit_button(key="cadastrar").click().run()

        self.assertFalse(app.exception)
        self.assertIn("Não foi possível concluir o cadastro", app.error[0].value)
        self.assertNotIn("sensitive Supabase diagnostic", app.error[0].value)

    def test_supabase_client_configuration_error_is_sanitized(self):
        self.connection_module.criar_cliente.side_effect = RuntimeError(
            "sensitive configuration detail"
        )
        app = AppTest.from_file(str(APP_PATH)).run()

        self.assertFalse(app.exception)
        self.assertIn("Verifique a configuração", app.error[0].value)
        self.assertNotIn("sensitive configuration detail", app.error[0].value)

    def test_login_stores_session_and_logout_ends_it(self):
        app = self.run_app(authenticated=False)
        app.text_input(key="email_login").set_value("pessoa@example.com")
        app.text_input(key="senha_login").set_value("senha123")
        app.form_submit_button(key="entrar").click().run()

        self.assertFalse(app.exception)
        cliente = app.session_state["cliente_supabase"]
        self.auth_module.fazer_login.assert_called_once_with(
            cliente,
            "pessoa@example.com",
            "senha123",
        )
        self.assertEqual(
            app.session_state["sessao_autenticacao"].access_token,
            "test-token",
        )
        self.assertFalse(app.tabs)
        self.assertFalse(
            any(widget.key in {"email_login", "senha_login"} for widget in app.text_input)
        )
        self.assertFalse(
            any(button.key == "entrar" for button in app.form_submit_button)
        )
        self.assertTrue(app.text_input(key="nome_nova_tarefa"))
        self.assertTrue(app.button(key="sair"))

        app.button(key="sair").click().run()

        self.assertFalse(app.exception)
        self.auth_module.fazer_logout.assert_called_once_with(cliente)
        self.assertIsNone(app.session_state.get("sessao_autenticacao"))
        self.assertTrue(app.tabs)
        self.assertFalse(
            any(widget.key == "nome_nova_tarefa" for widget in app.text_input)
        )

    def test_each_streamlit_session_gets_a_different_supabase_client(self):
        first_app = self.run_app(authenticated=False)
        second_app = self.run_app(authenticated=False)

        self.assertIsNot(
            first_app.session_state["cliente_supabase"],
            second_app.session_state["cliente_supabase"],
        )

    def test_task_queries_use_each_session_client_and_keep_mock_data_separate(self):
        user_a = self.run_app()
        user_b = self.run_app()
        client_a = user_a.session_state["cliente_supabase"]
        client_b = user_b.session_state["cliente_supabase"]
        task_fields = {
            "status": "Pendente",
            "prazo": (date.today() + timedelta(days=10)).strftime("%d/%m/%Y"),
        }
        self.save_tasks_for_client(
            client_a,
            [{"nome": "Tarefa A", **task_fields}],
        )
        self.save_tasks_for_client(
            client_b,
            [{"nome": "Tarefa B", **task_fields}],
        )

        user_a.run()
        user_b.run()

        self.assertFalse(user_a.exception)
        self.assertFalse(user_b.exception)
        self.assertEqual(user_a.dataframe[0].value["Nome"].tolist(), ["Tarefa A"])
        self.assertEqual(user_b.dataframe[0].value["Nome"].tolist(), ["Tarefa B"])

    def test_authentication_helpers_use_the_session_client(self):
        helpers = runpy.run_path(str(APP_PATH.with_name("autenticacao.py")))
        client = Mock()
        signup_response = object()
        login_response = object()
        client.auth.sign_up.return_value = signup_response
        client.auth.sign_in_with_password.return_value = login_response

        self.assertIs(
            helpers["cadastrar_usuario"](client, "person@example.com", "password"),
            signup_response,
        )
        self.assertIs(
            helpers["fazer_login"](client, "person@example.com", "password"),
            login_response,
        )
        helpers["fazer_logout"](client)

        client.auth.sign_up.assert_called_once_with(
            {"email": "person@example.com", "password": "password"}
        )
        client.auth.sign_in_with_password.assert_called_once_with(
            {"email": "person@example.com", "password": "password"}
        )
        client.auth.sign_out.assert_called_once_with({"scope": "local"})

    def test_logout_clears_auth_state_even_if_supabase_sign_out_fails(self):
        self.auth_module.fazer_logout.side_effect = RuntimeError(
            "Supabase logout failed"
        )
        app = self.run_app()
        cliente_anterior = app.session_state["cliente_supabase"]

        app.button(key="sair").click().run()

        self.assertFalse(app.exception)
        self.auth_module.fazer_logout.assert_called_once_with(cliente_anterior)
        self.assertIsNone(app.session_state.get("sessao_autenticacao"))
        self.assertIsNot(app.session_state["cliente_supabase"], cliente_anterior)
        self.assertIn("encerrada localmente", app.error[0].value)
        self.assertTrue(app.tabs)
        self.assertFalse(
            any(widget.key == "nome_nova_tarefa" for widget in app.text_input)
        )

    def test_two_users_keep_clients_auth_and_session_data_isolated(self):
        def login_with_client_session(client, email, password):
            self.assertEqual(password, "test-password")
            session = types.SimpleNamespace(
                access_token="token-" + email,
                user=types.SimpleNamespace(email=email),
            )
            client.authenticated_session = session
            return types.SimpleNamespace(session=session)

        def logout_client_session(client):
            client.authenticated_session = None

        self.auth_module.fazer_login.side_effect = login_with_client_session
        self.auth_module.fazer_logout.side_effect = logout_client_session
        user_a = self.run_app(authenticated=False)
        user_b = self.run_app(authenticated=False)
        client_a = user_a.session_state["cliente_supabase"]
        client_b = user_b.session_state["cliente_supabase"]

        self.assertIsNot(client_a, client_b)
        self.assertIsNone(user_a.session_state.get("sessao_autenticacao"))
        self.assertIsNone(user_b.session_state.get("sessao_autenticacao"))

        self.submit_login(user_a, "user-a@example.invalid")
        session_a = user_a.session_state["sessao_autenticacao"]

        self.assertIs(user_a.session_state["cliente_supabase"], client_a)
        self.assertIsNone(user_b.session_state.get("sessao_autenticacao"))
        self.assertIsNone(client_b.authenticated_session)

        self.submit_login(user_b, "user-b@example.invalid")
        session_b = user_b.session_state["sessao_autenticacao"]

        self.assertIsNot(session_a, session_b)
        self.assertEqual(session_a.user.email, "user-a@example.invalid")
        self.assertEqual(session_b.user.email, "user-b@example.invalid")
        self.assertIs(client_a.authenticated_session, session_a)
        self.assertIs(client_b.authenticated_session, session_b)

        user_a.session_state["dados_de_teste"] = {"usuario": "A"}
        user_b.session_state["dados_de_teste"] = {"usuario": "B"}
        user_a.run()
        user_b.run()

        self.assertEqual(user_a.session_state["dados_de_teste"], {"usuario": "A"})
        self.assertEqual(user_b.session_state["dados_de_teste"], {"usuario": "B"})

        user_a.button(key="sair").click().run()

        self.assertIsNone(user_a.session_state.get("sessao_autenticacao"))
        self.assertIsNone(client_a.authenticated_session)
        self.assertIsNot(user_a.session_state["cliente_supabase"], client_a)
        self.assertIs(user_b.session_state["sessao_autenticacao"], session_b)
        self.assertIs(user_b.session_state["cliente_supabase"], client_b)
        self.assertIs(client_b.authenticated_session, session_b)
        self.assertEqual(user_b.session_state["dados_de_teste"], {"usuario": "B"})
        self.assertFalse(user_b.exception)

    def test_failed_logout_for_one_user_leaves_other_user_unchanged(self):
        def login_with_client_session(client, email, password):
            self.assertEqual(password, "test-password")
            session = types.SimpleNamespace(
                access_token="token-" + email,
                user=types.SimpleNamespace(email=email),
            )
            client.authenticated_session = session
            return types.SimpleNamespace(session=session)

        self.auth_module.fazer_login.side_effect = login_with_client_session
        user_a = self.run_app(authenticated=False)
        user_b = self.run_app(authenticated=False)
        client_a = user_a.session_state["cliente_supabase"]
        client_b = user_b.session_state["cliente_supabase"]
        self.submit_login(user_a, "user-a@example.invalid")
        self.submit_login(user_b, "user-b@example.invalid")
        session_b = user_b.session_state["sessao_autenticacao"]
        user_b.session_state["dados_de_teste"] = {"usuario": "B"}

        def fail_logout_for_a(client):
            if client is client_a:
                raise RuntimeError("simulated Supabase logout failure")
            client.authenticated_session = None

        self.auth_module.fazer_logout.side_effect = fail_logout_for_a
        user_a.button(key="sair").click().run()

        self.assertFalse(user_a.exception)
        self.assertIsNone(user_a.session_state.get("sessao_autenticacao"))
        self.assertIsNot(user_a.session_state["cliente_supabase"], client_a)
        self.assertIn("encerrada localmente", user_a.error[0].value)
        self.assertIs(user_b.session_state["sessao_autenticacao"], session_b)
        self.assertIs(user_b.session_state["cliente_supabase"], client_b)
        self.assertIs(client_b.authenticated_session, session_b)
        self.assertEqual(user_b.session_state["dados_de_teste"], {"usuario": "B"})
        self.assertFalse(user_b.exception)


if __name__ == "__main__":
    unittest.main()
