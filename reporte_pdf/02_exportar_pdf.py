# -*- coding: utf-8 -*-
# ============================================================================
# 02_exportar_pdf.py -- Exporta poster.html (3200x1800) a PDF con Playwright
# ============================================================================
from pathlib import Path
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RUTA_HTML = AQUI / "poster.html"
RUTA_PDF = AQUI / "Informe_Trabajo2_Panel_PWT.pdf"

with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 3200, "height": 1800})
    pg.goto(RUTA_HTML.as_uri())
    pg.wait_for_timeout(1500)
    pg.emulate_media(media="print")
    pg.pdf(
        path=str(RUTA_PDF),
        width="3200px",
        height="1800px",
        print_background=True,
        page_ranges="1",
    )
    nav.close()

print("PDF ->", RUTA_PDF)