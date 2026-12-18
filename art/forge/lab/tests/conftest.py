import sys
from pathlib import Path

# os testes rodam como "forge.lab...", com a pasta art/ no caminho (como o python -m forge)
ART = Path(__file__).resolve().parents[3]
if str(ART) not in sys.path:
    sys.path.insert(0, str(ART))
