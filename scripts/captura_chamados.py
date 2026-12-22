"""Entra no GLPI de laboratorio e salva as capturas usadas no README.

Uso: python scripts/captura_chamados.py docs
Gera docs/chamados-glpi.png (lista de chamados) e docs/sla-glpi.png (um chamado com grupo e SLA).
"""

import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = os.environ.get("GLPI_BASE", "http://localhost:8080")
PASTA = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
CHAMADO_SLA = "Internet fora na sala do financeiro"

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1440, "height": 900}, locale="pt-BR")
    pagina.goto(f"{URL}/index.php")
    pagina.fill("#login_name", "glpi")
    pagina.fill("input[type=password]", "glpi")
    pagina.click("button[type=submit]")
    pagina.wait_for_load_state("networkidle", timeout=180_000)  # o 1o acesso compila a paleta

    pagina.goto(f"{URL}/front/ticket.php")
    pagina.wait_for_load_state("networkidle")
    pagina.screenshot(path=PASTA / "chamados-glpi.png")

    pagina.get_by_role("link", name=CHAMADO_SLA).first.click()
    pagina.set_viewport_size({"width": 1440, "height": 1440})  # painel da direita inteiro: atores e SLA
    pagina.wait_for_load_state("networkidle")
    for secao in ("Itens", "Níveis de serviço"):  # fecha os itens e abre os prazos de SLA
        pagina.get_by_role("button", name=re.compile(secao)).first.click()
    pagina.mouse.move(0, 0)  # sem dica de ferramenta na captura
    pagina.wait_for_timeout(1500)
    pagina.screenshot(path=PASTA / "sla-glpi.png")
    navegador.close()
