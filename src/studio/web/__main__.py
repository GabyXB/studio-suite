import argparse
from pathlib import Path

from .server import serve

about = "Panoul local al studioului"
parser = argparse.ArgumentParser(prog="python -m studio.web", description=about)
parser.add_argument("--port", type=int, default=8765)
parser.add_argument("--open", action="store_true", help="deschide pagina in browser")
asked = parser.parse_args()
serve(Path(__file__).resolve().parents[3], asked.port, asked.open)
