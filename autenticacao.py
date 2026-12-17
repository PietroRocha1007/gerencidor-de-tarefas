def cadastrar_usuario(cliente, email, senha):
    resposta = cliente.auth.sign_up({
        "email": email,
        "password": senha
    })

    return resposta


def fazer_login(cliente, email, senha):
    resposta = cliente.auth.sign_in_with_password({
        "email": email,
        "password": senha
    })

    return resposta


def fazer_logout(cliente):
    cliente.auth.sign_out({"scope": "local"})