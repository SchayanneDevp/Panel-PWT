# -*- coding: utf-8 -*-
# ============================================================================
# 03_generar_pdf_a4.py -- Informe A4 de 2 páginas (legible al imprimir)
# ============================================================================
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RUTA_JS = AQUI / "datos_reporte.js"
RUTA_HTML_A4 = AQUI / "informe_a4.html"
RUTA_PDF_A4 = AQUI / "Informe_Trabajo2_Panel_PWT_A4.pdf"
GRAF = AQUI / "img_poster" / "graficas"

js_text = RUTA_JS.read_text(encoding="utf-8")
D = json.loads(js_text.split("=", 1)[1].strip().rstrip(";"))
t = D["tests"]

def img_uri(name: str) -> str:
    p = (GRAF / name).resolve()
    return p.as_uri() if p.exists() else ""

def build_rows():
    rows_html = ""
    for r in D["tabla_modelos"]:
        rows_html += f"""
        <tr>
            <td>{r['variable']}</td>
            <td>{r['pooled']}</td>
            <td>{r['re']}</td>
            <td class="hl">{r['fe']}</td>
            <td>{r.get('ah','—')}</td>
        </tr>"""
    return rows_html

rows = build_rows()
bg_conclusion = "Autocorr. serial en residuos FE" if t['bg_p'] < 0.05 else "Sin autocorrelación"
cd_conclusion = "Sin dependencia transversal" if t['cd_p'] >= 0.05 else "Dependencia transversal"

html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Informe A4 – Convergencia e Inversión (Panel PWT 11.0)</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; background: #fff; }}
  .page {{
    width: 210mm; height: 297mm; padding: 10mm 12mm 12mm 12mm;
    page-break-after: always; position: relative; overflow: hidden; background: #ffffff;
  }}
  .page:last-child {{ page-break-after: auto; }}
  .hdr {{ border-left: 6px solid #0d9488; padding-left: 9px; margin-bottom: 6px; }}
  .eyebrow {{ font-size: 8pt; text-transform: uppercase; letter-spacing: 1.1px; color: #0d9488; font-weight: 700; }}
  h1 {{ font-size: 14.5pt; margin: 2px 0; line-height: 1.12; color: #0f172a; }}
  .sub {{ font-size: 8.3pt; color: #475569; }}
  h2 {{ font-size: 9.8pt; color: #0f172a; margin: 7px 0 3px; border-bottom: 1.1px solid #cbd5e1; padding-bottom: 1px; }}
  p, li {{ font-size: 8pt; line-height: 1.28; color: #1e293b; margin: 2px 0; }}
  ul {{ margin: 2px 0; padding-left: 13px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 5px; margin: 5px 0; }}
  .kpi {{ background: #f8fafc; border: 1px solid #cbd5e1; border-top: 3px solid #0d9488; border-radius: 4px; padding: 4px 6px; }}
  .kpi .lbl {{ font-size: 6.6pt; text-transform: uppercase; color: #64748b; font-weight: 700; }}
  .kpi .val {{ font-size: 10.2pt; font-weight: 800; color: #0f172a; }}
  .kpi .val.amber {{ color: #b45309; }}
  .two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 5px 0; }}
  .three {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 7px; margin: 5px 0; }}
  .box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 4px; padding: 5px 7px; }}
  .callout {{ background: #f0fdfa; border: 1px solid #99f6e4; border-left: 4px solid #0d9488; border-radius: 4px; padding: 5px 7px; font-size: 7.9pt; margin: 5px 0; }}
  .warnbox {{ background: #fef2f2; border: 1px solid #fecaca; border-left: 4px solid #b91c1c; border-radius: 4px; padding: 5px 7px; font-size: 7.8pt; margin: 5px 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 7.6pt; margin: 3px 0; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 2.5px 3.5px; text-align: right; }}
  th:first-child, td:first-child {{ text-align: left; font-weight: 600; }}
  thead th {{ background: #0f172a; color: #fff; font-weight: 700; }}
  tr.hl td {{ background: #ccfbf1; font-weight: 700; }}
  .figbox {{ border: 1px solid #cbd5e1; border-radius: 4px; padding: 3px; background: #fff; }}
  .figbox img {{ width: 100%; height: auto; display: block; max-height: 38mm; object-fit: contain; }}
  .cap {{ font-size: 7pt; color: #475569; font-style: italic; text-align: center; margin-top: 1px; }}
  .eq {{ font-family: 'Cambria Math', 'Times New Roman', serif; background: #fff; border: 1px solid #cbd5e1; border-radius: 4px; padding: 4px 6px; font-size: 8.2pt; margin: 3px 0; text-align: center; }}
  .foot {{ position: absolute; bottom: 6mm; left: 12mm; right: 12mm; border-top: 1px solid #cbd5e1; padding-top: 3px; font-size: 6.8pt; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>

<!-- ==================== PÁGINA 1 ==================== -->
<div class="page">
  <div class="hdr">
    <div class="eyebrow">Econometría II · Trabajo 2 — Datos Panel · Universidad Nacional de Colombia</div>
    <h1>¿Están convergiendo los países en ingreso? Evidencia de panel con PWT 11.0</h1>
    <div class="sub"><b>Autor:</b> Luis David Guevara &nbsp;|&nbsp; 115 países (1970–2019) · Bloques de 5 años · FE dos vías + EE agrupados por país</div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Muestra</div><div class="val">{D['N']} países</div><div class="sub">{D['obs']} obs · T=9 bloques</div></div>
    <div class="kpi"><div class="lbl">β convergencia (Bond bounds)</div><div class="val amber">[{D['beta_fe']}, {D['beta_pooled']}]</div><div class="sub">FE vs Pooled c/const.</div></div>
    <div class="kpi"><div class="lbl">Velocidad / Vida media</div><div class="val">{D['lam_min']}%–{D['lam_max']}%</div><div class="sub">{D['hl_min']}–{D['hl_max']} años</div></div>
    <div class="kpi"><div class="lbl">Inversión / PIB (FE)</div><div class="val">{D['csh_i_fe']}***</div><div class="sub">EE {D['csh_i_se']} · robusta</div></div>
  </div>

  <div class="two">
    <div>
      <h2>1. Pregunta económica, teoría y datos</h2>
      <p><b>Pregunta:</b> ¿existe convergencia condicional en el PIB per cápita entre países y qué papel cumple la inversión sobre el PIB?</p>
      <p><b>Teoría:</b> Solow (1956), Barro &amp; Sala-i-Martin (1992), Islam (1995): por rendimientos decrecientes del capital, los países con menor PIB por trabajador crecen más rápido hacia su estado estacionario. El panel permite aislar efectos fijos país (<i>a</i><sub>i</sub>) y choques comunes de tiempo (γ<sub>t</sub>).</p>
      <p><b>Datos y subpanel:</b> Penn World Table 11.0 (Feenstra et al., 2015). Se compararon subpaneles 1960–2019, 1970–2019, 1980–2019 y 1990–2019. Se eligió <b>1970–2019 en bloques de 5 años</b> (maximiza N y T antes del COVID-19). Tras filtro <code>i_outlier</code> y rezago: <b>{D['N']} países (incl. Colombia), T=9 bloques, NT={D['obs']} obs</b>. Se excluyeron 2020–2023 por COVID.</p>
      <div class="warnbox">
        <b>Filtro de atípicos no aleatorio:</b> <code>i_outlier</code> elimina 14 países (ARG, VEN, IRN, NGA, VNM, IRQ, entre otros). Es una limitación de selección que se declara explícitamente.
      </div>
      <p><b>Variables:</b> y_pc = rgdpna/pop; Δln(y) entre bloques; <b>openness = csh_x − csh_m</b> (en PWT 11.0 <code>csh_m</code> es negativo); controles <code>csh_i</code>, <code>csh_g</code>, <code>hc</code>.</p>
    </div>
    <div class="figbox">
      <img src="{img_uri('fig1_convergencia.png')}" alt="Convergencia">
      <div class="cap"><b>Fig. 1.</b> Convergencia incondicional vs. cotas de Bond y AH-IV.</div>
    </div>
  </div>

  <h2>2. Especificación y selección del modelo</h2>
  <div class="eq">Δln(y<sub>it</sub>) = β₀ + β₁ ln(y<sub>i,t-1</sub>) + β₂ hc<sub>it</sub> + β₃ csh_i<sub>it</sub> + β₄ csh_g<sub>it</sub> + β₅ open<sub>it</sub> + γ<sub>t</sub> + a<sub>i</sub> + u<sub>it</sub></div>
  <div class="three">
    <div class="box"><b>BP-LM (Pooled vs RE):</b> LM = {t['bp_lm_stat']} (p &lt; 0.001) → rechaza Pooled.</div>
    <div class="box"><b>Hausman robusto (Mundlak):</b> χ²(5) = {t['mundlak_stat']} (p &lt; 0.001) → FE consistente.</div>
    <div class="box"><b>F efectos tiempo:</b> F = {t['f_time_stat']} (p = {t['f_time_p']}) → FE dos vías (país + bloque).</div>
  </div>

  <div class="two">
    <div class="figbox">
      <img src="{img_uri('fig2_coeficientes_fe.png')}" alt="Coeficientes FE">
      <div class="cap"><b>Fig. 2.</b> Coeficientes FE dos vías con EE agrupados por país (IC 95%).</div>
    </div>
    <div class="figbox">
      <img src="{img_uri('fig3_inversion.png')}" alt="Inversión">
      <div class="cap"><b>Fig. 3.</b> Inversión sobre PIB y crecimiento Δln(PIB pc).</div>
    </div>
  </div>

  <div class="foot">
    <span>Econometría II · Trabajo 2 (Datos Panel) · Página 1 de 2</span>
    <span>Datos: Penn World Table 11.0 (ggdc.net/pwt)</span>
  </div>
</div>

<!-- ==================== PÁGINA 2 ==================== -->
<div class="page">
  <div class="hdr">
    <div class="eyebrow">Resultados corregidos, validación de supuestos y conclusiones</div>
    <h1>Tabla comparativa, cotas de Bond, inversión robusta y limitaciones</h1>
    <div class="sub">Correcciones: constante en Pooled/RE · Mundlak robusto · Pesaran CD = {t['cd_stat']} (dimensiones correctas)</div>
  </div>

  <h2>3. Comparación de estimadores (con constante en Pooled y RE)</h2>
  <table>
    <thead>
      <tr><th>Variable</th><th>Pooled</th><th>RE</th><th>FE (Principal)</th><th>Anderson-Hsiao IV</th></tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
  <p style="font-size:7.2pt; color:#475569;">
    Nota: *** p&lt;0.01, ** p&lt;0.05, * p&lt;0.10. EE entre paréntesis agrupados por país. Pooled y RE incluyen constante (evita forzar intercepto en 0). FE: β = {D['beta_fe']} (EE {D['beta_fe_se']}). AH-IV reporta β = ρ−1: con instrumento en niveles = {D['beta_ah1']:+.2f} (EE {D['se_ah1']:.2f}, F={D['f_ah1']:.1f}); con instrumento en diferencias = {D['beta_ah2']:+.2f} (EE {D['se_ah2']:.2f}, F={D['f_ah2']:.1f}).
  </p>

  <div class="two">
    <div>
      <h2>4. Cotas de Bond y sesgo de Nickell (T = 9)</h2>
      <p>Con <code>ln_y_lag</code> como regresor y T=9, la exogeneidad estricta (FE.4) se viola por construcción. El sesgo de Nickell es <b>(1+φ)/(T−1) ≈ 0.2</b>, del tamaño de β. FE sesga hacia abajo; Pooled con constante sesga hacia arriba:</p>
      <ul>
        <li><b>β ∈ [{D['beta_fe']}, {D['beta_pooled']}]</b> → velocidad λ ∈ <b>[{D['lam_min']}%, {D['lam_max']}%]</b> anual.</li>
        <li>Vida media ∈ <b>[{D['hl_min']}, {D['hl_max']}] años</b>.</li>
        <li><b>Anderson-Hsiao:</b> β = {D['beta_ah1']:+.2f} (EE {D['se_ah1']:.2f}, F={D['f_ah1']:.1f}) en niveles y {D['beta_ah2']:+.2f} (EE {D['se_ah2']:.2f}, F={D['f_ah2']:.1f}) en diferencias. No concluyente sobre convergencia.</li>
      </ul>
      <div class="callout">
        <b>Conclusión honesta:</b> “Convergencia robusta” <b>no</b> se sostiene con T=9. Sí se sostiene que la <b>inversión/PIB</b> ({D['csh_i_fe']} en FE dinámico; {D['csh_i_fe_static']} en FE estático) se asocia positivamente con el crecimiento.
      </div>
    </div>
    <div>
      <h2>5. Diagnósticos y supuestos</h2>
      <table>
        <thead><tr><th>Prueba</th><th>Estad.</th><th>p-valor</th><th>Conclusión</th></tr></thead>
        <tbody>
          <tr><td>BP heterocedasticidad (FE)</td><td>{t['bp_het_stat']}</td><td>{t['bp_het_p']}</td><td>Cluster por país</td></tr>
          <tr><td>Pesaran CD (corregido)</td><td>{t['cd_stat']}</td><td>{t['cd_p']}</td><td>{cd_conclusion}</td></tr>
          <tr><td>Breusch-Godfrey</td><td>{t['bg_stat']}</td><td>{t['bg_p']}</td><td>{bg_conclusion}</td></tr>
          <tr><td>Jarque-Bera</td><td>{t['jb_stat']}</td><td>{t['jb_p']}</td><td>No normal; TCL válido (N=115)</td></tr>
        </tbody>
      </table>
      <p style="font-size:7.4pt;"><b>Corrección Pesaran CD:</b> <code>unstack(level=0)</code> deja bloques (T=9) en filas y países (N=115) en columnas → CD = {t['cd_stat']} (p = {t['cd_p']}), no −7.85. Sin dependencia transversal; con T=9 Driscoll-Kraay no es apropiado y los EE agrupados por país son los correctos.</p>
    </div>
  </div>

  <div class="three">
    <div class="figbox">
      <img src="{img_uri('fig4_colombia.png')}" alt="Colombia">
      <div class="cap"><b>Fig. 4.</b> Colombia vs. promedio de 115 países.</div>
    </div>
    <div class="figbox">
      <img src="{img_uri('fig5_normalidad.png')}" alt="Normalidad">
      <div class="cap"><b>Fig. 5.</b> Histograma y QQ-plot de residuos FE.</div>
    </div>
    <div class="box">
      <h2>6. Conclusiones e implicaciones</h2>
      <ul>
        <li>La inversión sobre el PIB es el hallazgo robusto (FE = {D['csh_i_fe']}, FE estático = {D['csh_i_fe_static']}). +10 pp → ~+6.1 pp por bloque (~1.2 pp/año).</li>
        <li>β de convergencia acotado en [{D['beta_fe']}, {D['beta_pooled']}]; el 3.56% es la cota máxima optimista.</li>
        <li>Extensiones: panel anual (T=50), GMM Arellano-Bond, instituciones y análisis para Colombia.</li>
      </ul>
    </div>
  </div>

  <h2>7. Limitaciones declaradas</h2>
  <ul>
    <li><b>Nickell:</b> T=9 → sesgo ≈ 0.2; AH con F={D['f_ah1']:.1f} (niveles) y F={D['f_ah2']:.1f} (diferencias).</li>
    <li><b>Selección de outliers:</b> 14 países excluidos de forma no aleatoria (ARG, VEN, IRN, NGA, VNM, IRQ…).</li>
    <li><b>Calidad PWT 11.0:</b> PPP base 2021 con interpolación/extrapolación; se excluyó 2020–2023 (COVID).</li>
  </ul>

  <p style="font-size:6.9pt; color:#475569; margin-top:4px;">
    <b>Referencias:</b> Feenstra, Inklaar &amp; Timmer (2015, AER); Solow (1956, QJE); Barro &amp; Sala-i-Martin (1992, JPE); Islam (1995, QJE); Mundlak (1978); Bond (2002); Anderson &amp; Hsiao (1981); Wooldridge (2010); Pesaran (2004). Repositorio: {D['github_url']}
  </p>

  <div class="foot">
    <span>Informe A4 · Página 2 de 2 · Reproducible en GitHub ({D['github_url']})</span>
    <span>Formato carta/A4 legible para impresión</span>
  </div>
</div>

</body>
</html>
"""

RUTA_HTML_A4.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 1000, "height": 1400})
    pg.goto(RUTA_HTML_A4.as_uri())
    pg.wait_for_timeout(1200)
    pg.emulate_media(media="print")
    pg.pdf(path=str(RUTA_PDF_A4), format="A4", print_background=True, prefer_css_page_size=True)
    nav.close()

print("HTML A4 ->", RUTA_HTML_A4)
print("PDF A4  ->", RUTA_PDF_A4)