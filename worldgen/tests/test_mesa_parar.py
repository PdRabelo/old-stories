"""mesa.parar: classificar os processos do repositório, igual no Windows e no Mac."""
from mesa import parar

REPO = "/Users/x/dev/old-stories"


def test_mac_classifica_servidor_cliente_gradle_e_pagina():
    srv = f"/opt/jdk/bin/java -Xmx1G @{REPO}/build/moddev/serverRunProgramArgs.txt"
    cli = f"/opt/jdk/bin/java @{REPO}/build/moddev/clientRunProgramArgs.txt"
    grd = f"/opt/jdk/bin/java -classpath {REPO}/gradle/wrapper/gradle-wrapper.jar org.gradle.wrapper.GradleWrapperMain runServer"
    pag = f"{REPO}/worldgen/.venv/bin/python -m mesa --vitrine campina serve --porta 8766"
    run = f"{REPO}/worldgen/.venv/bin/python -m mesa --vitrine campina run client"
    assert parar.classificar("java", srv, REPO) == "servidor do Minecraft"
    assert parar.classificar("java", cli, REPO) == "cliente do Minecraft"
    assert parar.classificar("java", grd, REPO) == "Gradle"
    assert parar.classificar("python", pag, REPO) == "página"
    assert parar.classificar("python", run, REPO) == "outro mesa run"


def test_nao_mexe_no_que_nao_e_do_repositorio():
    outro = "/opt/jdk/bin/java @/Users/x/outro-projeto/build/moddev/serverRunProgramArgs.txt"
    assert parar.classificar("java", outro, REPO) is None
    assert parar.classificar("zsh", "-zsh", REPO) is None


def test_windows_continua_igual():
    srv = r"C:\jdk\bin\java.exe @C:\dev\old-stories\build\moddev\serverRunProgramArgs.txt"
    assert parar.classificar("java.exe", srv, r"C:\dev\old-stories") == "servidor do Minecraft"
    assert parar.classificar("cmd.exe", 'cmd /k "title mesa - servidor && x"', r"C:\dev\old-stories") == "janela do mesa"


def test_alvos_poupa_este_processo_e_os_pais():
    lista = [{"pid": 10, "pai": 1, "nome": "python", "linha": f"{REPO}/.venv/bin/python -m mesa run client"},
             {"pid": 11, "pai": 10, "nome": "python", "linha": f"{REPO}/.venv/bin/python -m mesa serve"}]
    assert parar.alvos(lista, REPO, eu=11) == []
    assert parar.alvos(lista, REPO, eu=99) == [("outro mesa run", 10), ("página", 11)]
