"""Receitas feitas de gravação (`material.py`). Um arquivo por lote; todo módulo daqui é carregado sozinho, sem registrar em lugar nenhum (assim
vários agentes trabalham ao mesmo tempo sem mexer no mesmo arquivo). Nome da receita = nome do lote."""
import importlib
import pkgutil
import sys
import traceback

for _m in pkgutil.iter_modules(__path__):
    try:
        importlib.import_module(f"{__name__}.{_m.name}")
    except Exception:                                      # o lote pela metade de um agente não derruba o dos outros; o dono vê o erro aqui
        print(f"receitas/{_m.name}.py não carregou:\n{traceback.format_exc(limit=-1)}", file=sys.stderr)
