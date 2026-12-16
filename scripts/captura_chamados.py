"""Entra no GLPI de laboratorio e salva uma captura da lista de chamados.

Uso: python scripts/captura_chamados.py docs/chamados-glpi.png
"""

import os
import sys

from playwright.sync_api import sync_playwright

URL = os.environ.get("GLPI_BASE", "http://localhost:8080")

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1400, "height": 800})
    pagina.goto(f"{URL}/index.php")
    pagina.fill("input[name=login_name]", "glpi")
    pagina.fill("input[type=password]", "glpi")
    pagina.click("button[type=submit]")
    pagina.wait_for_load_state("networkidle")
    pagina.goto(f"{URL}/front/ticket.php")
    pagina.wait_for_load_state("networkidle")
    pagina.screenshot(path=sys.argv[1])
    navegador.close()
