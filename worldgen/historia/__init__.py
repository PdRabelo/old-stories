"""Modelo de história do Old Stories (docs/HISTORIA_MODELO.md).

A história (NPCs, quests, escolhas, eventos) é escrita em YAML em `historia/` na raiz do repositório. Este pacote
lê esses arquivos, verifica que nada quebrou (códigos H00-H17), compila para o JSON que o mod lê e simula o jogo
para os roteiros e para a comparação com o conteúdo escrito à mão.

    python -m historia verificar
    python -m historia compilar [--saida DIR] [--instalar]
    python -m historia comparar [--ref DIR]
    python -m historia roteiros
    python -m historia canonizar <quest|npc|arco>       (só o usuário)
    python -m historia descanonizar <id> --motivo "..."  (só o usuário)
"""
