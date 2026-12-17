# 🐍 Projetos Python

Este repositório reúne projetos desenvolvidos durante minha jornada de aprendizado em Python, com o objetivo de praticar lógica de programação, estruturas de dados, funções e manipulação de arquivos.

## 📚 Projetos

### 1. Gerenciador de Tarefas

Aplicação web para organizar tarefas do dia a dia, feita com Streamlit e Supabase.

**Funcionalidades:**
- Cadastrar tarefas.
- Listar tarefas.
- Pesquisar tarefas.
- Marcar tarefas como concluídas.
- Excluir tarefas.
- Acompanhar prazos próximos (até 3 dias) e tarefas atrasadas em um painel visual.
- Consultar métricas e gráficos de status e prazos.
- Autenticar usuários e manter as tarefas isoladas por conta com RLS no Supabase.

O arquivo `gerenciador.py` continua sendo a versão de terminal local e usa `tarefas.json`. A aplicação publicada no Streamlit Cloud é `app.py` e armazena as tarefas no PostgreSQL do Supabase.

### 2. Sistema de Estoque

Sistema para gerenciar produtos e controlar quantidades em estoque.

**Funcionalidades:**
- Cadastrar produtos.
- Listar produtos.
- Pesquisar produtos.
- Atualizar informações.
- Excluir produtos.
- Controlar preços e quantidades.
- Armazenar dados em arquivo JSON.

## 🛠️ Tecnologias utilizadas

- Python
- Streamlit
- Supabase (Auth e PostgreSQL com RLS)
- Pandas
- JSON
- Git
- GitHub

## Gerenciador de Tarefas: instalação local

Use Python 3.12 (as dependências fixadas também exigem Python 3.11 ou superior).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie um projeto no Supabase e execute [`supabase/schema.sql`](./supabase/schema.sql) no SQL Editor antes de usar as tarefas. O script cria a tabela e as políticas RLS; usuários autenticados só podem consultar e alterar linhas cujo `user_id` corresponda a `auth.uid()`.

Para desenvolvimento local, crie `.env` na raiz (não o adicione ao Git):

```dotenv
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_KEY=<publishable-key-ou-chave-anon>
```

Também é possível usar `.streamlit/secrets.toml` localmente:

```toml
SUPABASE_URL = "https://<project-ref>.supabase.co"
SUPABASE_KEY = "<publishable-key-ou-chave-anon>"
```

Quando os dois estiverem disponíveis, `st.secrets` tem prioridade sobre `.env`. Nunca use uma chave `service_role`/`sb_secret_` no aplicativo. A conexão recusa chaves reconhecidas como `service_role`.

Para iniciar a aplicação:

```powershell
streamlit run app.py
```

Execute os testes automatizados com:

```powershell
python -m unittest discover -v
```

### Migração opcional do JSON existente

O script [`migrar_tarefas_json.py`](./migrar_tarefas_json.py) lê `tarefas.json`, valida todos os registros antes de importar, solicita login da conta proprietária e exige a confirmação literal `IMPORTAR`. A senha é solicitada sem eco no terminal. A importação usa a sessão autenticada e RLS, é idempotente para o mesmo arquivo e **não apaga nem modifica o JSON**.

Execute-o localmente, com o schema já criado e o `.env` configurado:

```powershell
python migrar_tarefas_json.py
```

Confirme que a conta autenticada é a proprietária pretendida antes de digitar `IMPORTAR`. Mantenha `tarefas.json` como backup até verificar manualmente os registros no app e no Supabase. O arquivo JSON é ignorado pelo Git e não é enviado ao Streamlit Cloud.

### Publicação no Streamlit Community Cloud

1. Envie ao GitHub os arquivos da aplicação e `requirements.txt` na raiz do repositório. Não envie `.env`, `.streamlit/secrets.toml`, `tarefas.json` ou credenciais.
2. No Streamlit Community Cloud, crie um app apontando para o repositório/branch e selecione `app.py` como arquivo principal.
3. Selecione Python 3.12 nas configurações avançadas.
4. Em **App settings → Secrets**, cadastre:

   ```toml
   SUPABASE_URL = "https://<project-ref>.supabase.co"
   SUPABASE_KEY = "<publishable-key-ou-chave-anon>"
   ```

5. No painel Supabase, configure o provedor de e-mail, confirmação de e-mail conforme desejado, `Site URL` e URLs de redirecionamento para o endereço final `*.streamlit.app`.
6. Após o app iniciar, teste com duas contas de teste: crie tarefas em cada conta e confirme que uma não lista, altera nem exclui tarefas da outra. Os testes automatizados locais usam mocks e não substituem essa verificação real.

O schema precisa ser aplicado no Supabase antes do primeiro uso do app. O deploy não executa SQL nem migra o JSON automaticamente.

## 🎯 Objetivo

Praticar e desenvolver minhas habilidades em programação, construindo projetos cada vez mais completos e aplicando os conhecimentos adquiridos durante meus estudos.

## 📈 Evolução

Este repositório está em constante evolução, acompanhando meu aprendizado em Python.

---

## 🚀 Próximos passos

- Desenvolver novos projetos em Python.
- Aprimorar meus conhecimentos em lógica de programação.
- Aprender orientação a objetos.

Desenvolvido durante minha jornada de aprendizado em Python.


## Aprendizado

Atualmente estou estudando Python, lógica de programação e Git, desenvolvendo projetos práticos para aprimorar minhas habilidades.