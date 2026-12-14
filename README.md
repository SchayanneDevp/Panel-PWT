<div align="center">

# 📊 ¿Están convergiendo los países en ingreso?

### Evidencia de datos panel con Penn World Table 11.0 (115 países, 1970–2019)

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/pandas-2.x-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Linearmodels](https://img.shields.io/badge/linearmodels-7.x-0D9488?style=for-the-badge)](https://bashtage.github.io/linearmodels/)
[![UNAL](https://img.shields.io/badge/Universidad_Nacional_de_Colombia-Econometr%C3%ADa_II-0F172A?style=for-the-badge)](https://unal.edu.co/)
[![License](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)

**Autor:** Luis David Guevara  
**Curso:** Econometría II — Trabajo 2 (Datos Panel · Podcast + Informe)  
**Institución:** Universidad Nacional de Colombia  

📄 **[Descargar Informe PDF](reporte_pdf/Informe_Trabajo2_Panel_PWT.pdf)**

</div>

---

## 🎯 1. Pregunta económica y motivación

¿Por qué unos países pobres alcanzan a los ricos y otros no? Bajo el modelo de **Solow (1956)** y la **convergencia condicional** (**Barro & Sala-i-Martin, 1992; Islam, 1995**), el retorno marginal del capital es mayor donde hay menor PIB por trabajador.

> **Pregunta de investigación:** ¿Existe convergencia condicional en el PIB per cápita entre países y qué papel cumple la inversión sobre el PIB?

---

## 📌 2. Resumen ejecutivo (KPIs)

| Parámetro | Valor | Interpretación |
|---|---:|---|
| **Países (N)** | **115** | Panel balanceado 1970–2019 (incluye Colombia) |
| **Bloques temporales (T)** | **10** (9 con rezago) | Promedios quinquenales (1970–74 … 2015–19) |
| **Observaciones efectivas (NT)** | **1,035** | Tras filtrar `i_outlier` y aplicar rezago |
| **β convergencia (FE-DK)** | **-0.1629\*\*\*** | EE DK = 0.0332, \(p < 0.001\) |
| **Velocidad anual (λ)** | **3.56%** | \(-\ln(1+\beta)/5\) |
| **Vida media** | **19.5 años** | \(\ln(2)/\lambda\) |
| **Inversión / PIB (csh_i)** | **0.6084\*\*\*** | +10 pp → **+6.1 pp** por bloque (~1.2 pp/año) |
| **Hausman (FE vs RE)** | \(\chi^2 = 126.13\) | \(p < 0.001\) → FE preferido |
| **Pesaran CD (dep. transversal)** | \(-7.85\) | \(p < 0.001\) → errores Driscoll-Kraay |

---

## 🧭 3. Paso a paso del proceso metodológico

### Paso 1 — Selección de la base y del subpanel
Se evaluaron 4 subpaneles candidatos de **Penn World Table 11.0** (`1950–2023`, 185 países) hasta 2019 para evitar el choque estructural del COVID-19:

| Periodo | T (bloques 5y) | N (datos completos) | NT (5y) | Decisión |
|---|---:|---:|---:|---|
| 1960–2019 | 12 | 104 | 1,248 | ❌ Pierde 25 países pobres (sesgo de selección) |
| **1970–2019** | **10** | **129 → 115** | **1,290 → 1,150** | ✅ **Elegido: maximiza N y T antes de COVID** |
| 1980–2019 | 8 | 129 | 1,032 | ❌ Menos bloques temporales |
| 1990–2019 | 6 | 145 | 870 | ❌ T=6 eleva el sesgo de Nickell (~16.7%) |

**Filtro de calidad:** se eliminaron observaciones con `i_outlier == "Outlier"` en PWT 11.0, pasando de 129 a **115 países** (Colombia incluida, `COL`). Con el rezago de \(\ln y\), quedan **T = 9 bloques y NT = 1,035 observaciones**.

### Paso 2 — Construcción de variables y limpieza
- **PIB per cápita real:** `y_pc = rgdpna / pop` a precios nacionales constantes (2021 US$).
- **Crecimiento entre bloques:** \(\Delta \ln(y_{it}) = \ln y_{it} - \ln y_{i,t-1}\).
- **Apertura comercial:** `openness = csh_x - csh_m`.
  > ⚠️ **Corrección técnica clave:** en PWT 11.0 la participación de importaciones (`csh_m`) viene con signo **negativo**. Restar un negativo suma las importaciones; sumar directamente `csh_x + csh_m` daría exportaciones netas ≈ 0.
- **Controles:** inversión (`csh_i`), gasto del gobierno (`csh_g`), capital humano (`hc`), apertura (`openness`).
- **Promediado:** 5-year block averages para eliminar ruido de ciclo económico.

### Paso 3 — Especificación econométrica
\[
\Delta \ln(y_{it}) = \beta_0 + \beta_1 \ln(y_{i,t-1}) + \beta_2 hc_{it} + \beta_3 csh\_i_{it} + \beta_4 csh\_g_{it} + \beta_5 open_{it} + \gamma_t + a_i + u_{it}
\]

Se estimaron los **4 estimadores de panel**:
1. **Pooled OLS** (MCO combinados + dummies temporales)
2. **Random Effects (RE)**
3. **Fixed Effects (FE de dos vías: país + bloque temporal)**
4. **First Differences (FD)**

### Paso 4 — Ruta de selección del modelo
1. **Breusch-Pagan LM (Pooled vs RE):** \(\text{LM} = 233.74\), \(p < 0.001\) → se rechaza Pooled.
2. **Hausman (FE vs RE):** \(\chi^2 = 126.13\) (df = 5), \(p < 0.001\) → se rechaza RE; **FE es consistente**.
3. **F-test efectos de tiempo:** \(F = 3.11\), \(p = 0.0018\) → **FE de dos vías**.
4. **Nota sobre FD:** al partir de tasas quinquenales \(\Delta\ln y\), `FirstDifferenceOLS` aplica una segunda diferencia (\(\beta = -0.4844\)); se reporta como robustez dinámica.

### Paso 5 — Validación de supuestos
| Prueba | Estadístico | p-valor | Diagnóstico y corrección |
|---|---:|---:|---|
| **Breusch-Pagan (heterocedasticidad)** | 17.59 | 0.0035 | Hay heterocedasticidad |
| **Autocorrelación serial (FD)** | \(\rho = 0.0094\) | 0.7895 | Sin evidencia de autocorrelación |
| **Pesaran CD (dependencia transversal)** | -7.85 | 0.0000 | Choques globales comunes entre países |
| **Jarque-Bera (normalidad)** | 3143.08 | 0.0000 | No normal, pero TCL válido con \(N = 115\) |

> ✅ **Corrección final:** se reestima FE de dos vías con **errores estándar Driscoll-Kraay**, robustos simultáneamente a heterocedasticidad y dependencia transversal.

---

## 📈 4. Resultados principales

### Tabla comparativa de modelos (Coef. y EE entre paréntesis)

| Variable | Pooled | RE | **FE (Principal)** | FD |
|---|---:|---:|---:|---:|
| \(\ln(\text{PIB pc})\) rezagado | -0.0114* (0.0058) | -0.0124** (0.0063) | **-0.1629\*\*\*** (0.0277) | -0.4844*** (0.0396) |
| Capital humano (`hc`) | 0.0323* (0.0166) | 0.0323* (0.0186) | -0.0200 (0.0463) | 0.1258* (0.0746) |
| Inversión / PIB (`csh_i`) | 0.4949*** (0.1075) | 0.6147*** (0.0955) | **0.6084\*\*\*** (0.1078) | 0.5525*** (0.1266) |
| Gasto gobierno / PIB (`csh_g`) | 0.0238 (0.0898) | 0.0098 (0.0977) | -0.0309 (0.1156) | -0.2440** (0.1032) |
| Apertura comercial | -0.0057 (0.0118) | -0.0056 (0.0134) | 0.0237 (0.0298) | 0.0620* (0.0347) |

*Nota: \*\*\* \(p<0.01\), \*\* \(p<0.05\), \* \(p<0.10\). FE con efectos de país y bloque temporal; errores Driscoll-Kraay en la especificación principal (\(\beta = -0.1629\), EE DK = 0.0332).*

### Interpretación económica
- **Convergencia condicional robusta:** \(\beta_1 = -0.1629^{***}\). En Pooled y RE el coeficiente es casi cero (\(\approx -0.012\)) porque omiten el efecto fijo país \(a_i\); al eliminarlo con FE, la convergencia emerge.
- **Velocidad y vida media:** \(\lambda = 3.56\%\) anual; vida media \(= 19.5\) años (consistente con Islam, 1995; Barro & Sala-i-Martin, 1992).
- **Inversión como motor:** `csh_i` \(= 0.6084^{***}\). Un aumento de 10 pp en inversión/PIB se asocia con ~6.1 pp de crecimiento quinquenal (~1.2 pp anuales).
- **Capital humano y apertura:** no significativos en FE de bloques de 5 años porque varían lentamente dentro del país y su efecto de largo plazo queda absorbido por \(a_i\).

---

## 🖼️ 5. Figuras del estudio

<p align="center">
  <img src="reporte_pdf/img_poster/graficas/fig1_convergencia.png" width="48%" alt="Convergencia incondicional">
  <img src="reporte_pdf/img_poster/graficas/fig2_coeficientes_fe.png" width="48%" alt="Coeficientes FE DK">
</p>
<p align="center">
  <img src="reporte_pdf/img_poster/graficas/fig3_inversion.png" width="48%" alt="Inversión vs crecimiento">
  <img src="reporte_pdf/img_poster/graficas/fig4_colombia.png" width="48%" alt="Colombia vs mundo">
</p>

---

## 📁 6. Estructura del repositorio

```text
1_Trabajo2P/
├── .github/
│   └── workflows/
│       └── reproducibility.yml       # CI: regenera figuras, JS y PDF
├── data/
│   ├── raw/
│   │   └── pwt110.xlsx               # Base original PWT 11.0
│   └── processed/
│       ├── panel_pwt_5y.csv          # Panel 5-year blocks (115 países)
│       └── panel_pwt_anual.csv       # Panel anual balanceado (robustez)
├── notebooks/
│   ├── 01_exploracion.ipynb          # Comparación de subpaneles
│   ├── 02_limpieza.ipynb             # Construcción panel 5y y anual
│   ├── 03_modelos.ipynb              # Estimación 4 modelos + pruebas
│   └── 04_figuras_pdf.ipynb          # Figuras y tablas finales
├── output/
│   ├── figures/                      # Gráficas auxiliares
│   └── tables/                       # comparacion_subpaneles.csv, tabla_modelos...
├── reporte_pdf/
│   ├── 01_extraer_resultados.py      # Estima, genera figuras, QR y datos_reporte.js
│   ├── 02_exportar_pdf.py            # Exporta poster.html -> PDF con Playwright
│   ├── poster.html                   # Plantilla Data Analyst (4 columnas)
│   ├── datos_reporte.js              # Datos inyectados dinámicamente
│   ├── Informe_Trabajo2_Panel_PWT.pdf# Informe final de 1 página
│   └── img_poster/
│       ├── logo_unal.png
│       ├── qr_github.png
│       └── graficas/
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt