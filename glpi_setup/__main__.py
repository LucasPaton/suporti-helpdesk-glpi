"""Uso: python -m glpi_setup {configurar|verificar} [--config config/servicedesk.toml]"""

import argparse
import os
import sys

from .api import ClienteGLPI
from .config import carregar
from .configurar import configurar
from .verificar import verificar


def main(argv=None):
    ap = argparse.ArgumentParser(prog="glpi_setup")
    ap.add_argument("comando", choices=["configurar", "verificar"])
    ap.add_argument("--config", default="config/servicedesk.toml")
    args = ap.parse_args(argv)

    cfg = carregar(args.config)
    api = ClienteGLPI(
        os.environ.get("GLPI_URL", "http://localhost:8080/apirest.php"),
        os.environ.get("GLPI_USUARIO", "glpi"),
        os.environ.get("GLPI_SENHA", "glpi"),
        os.environ.get("GLPI_APP_TOKEN", ""),
    )
    api.iniciar_sessao()

    if args.comando == "configurar":
        configurar(api, cfg)
        return 0
    falhas = verificar(api, cfg)
    for f in falhas:
        print(f"FALHA: {f}", file=sys.stderr)
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
