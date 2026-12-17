import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import conexao
from streamlit.errors import StreamlitSecretNotFoundError


class SecretsUnavailable:
    @property
    def secrets(self):
        return self

    def get(self, key):
        if key not in {"SUPABASE_URL", "SUPABASE_KEY"}:
            raise KeyError(key)
        raise StreamlitSecretNotFoundError("No secrets file")


class SupabaseConnectionTests(unittest.TestCase):
    def setUp(self):
        self.missing_secrets = SecretsUnavailable()

    def test_streamlit_secrets_take_precedence_over_environment(self):
        secrets = {
            "SUPABASE_URL": "https://secrets.example.supabase.co",
            "SUPABASE_KEY": "publishable-from-secrets",
        }
        client = object()
        with (
            patch.object(conexao, "st", SimpleNamespace(secrets=secrets)),
            patch.object(conexao, "load_dotenv"),
            patch.dict(
                os.environ,
                {
                    "SUPABASE_URL": "https://environment.example.supabase.co",
                    "SUPABASE_KEY": "publishable-from-environment",
                },
            ),
            patch.object(conexao, "create_client", return_value=client) as factory,
        ):
            result = conexao.criar_cliente()

        self.assertIs(result, client)
        factory.assert_called_once_with(
            "https://secrets.example.supabase.co",
            "publishable-from-secrets",
        )

    def test_environment_variables_are_used_when_streamlit_secrets_are_unavailable(self):
        client = object()
        with (
            patch.object(conexao, "st", self.missing_secrets),
            patch.object(conexao, "load_dotenv"),
            patch.dict(
                os.environ,
                {
                    "SUPABASE_URL": "https://local.example.supabase.co",
                    "SUPABASE_KEY": "local-publishable-key",
                },
            ),
            patch.object(conexao, "create_client", return_value=client) as factory,
        ):
            result = conexao.criar_cliente()

        self.assertIs(result, client)
        factory.assert_called_once_with(
            "https://local.example.supabase.co",
            "local-publishable-key",
        )

    def test_missing_credentials_raise_a_value_error_without_exposing_values(self):
        with (
            patch.object(conexao, "st", self.missing_secrets),
            patch.object(conexao, "load_dotenv"),
            patch.dict(
                os.environ,
                {"SUPABASE_URL": "", "SUPABASE_KEY": ""},
            ),
        ):
            with self.assertRaisesRegex(ValueError, "configurações do Supabase"):
                conexao.criar_cliente()

    def test_service_role_key_is_rejected_before_client_creation(self):
        secrets = {
            "SUPABASE_URL": "https://project.example.supabase.co",
            "SUPABASE_KEY": "sb_secret_never-use-in-the-app",
        }
        with (
            patch.object(conexao, "st", SimpleNamespace(secrets=secrets)),
            patch.object(conexao, "load_dotenv"),
            patch.object(conexao, "create_client") as factory,
        ):
            with self.assertRaisesRegex(ValueError, "publishable ou anon"):
                conexao.criar_cliente()

        factory.assert_not_called()

    def test_legacy_service_role_jwt_is_rejected(self):
        secrets = {
            "SUPABASE_URL": "https://project.example.supabase.co",
            "SUPABASE_KEY": "e30.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.signature",
        }
        with (
            patch.object(conexao, "st", SimpleNamespace(secrets=secrets)),
            patch.object(conexao, "load_dotenv"),
            patch.object(conexao, "create_client") as factory,
        ):
            with self.assertRaisesRegex(ValueError, "publishable ou anon"):
                conexao.criar_cliente()

        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
