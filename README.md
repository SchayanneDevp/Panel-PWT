# Trabajo 2, Econometría II (UNAL 2026-II): modelo de panel corregido

**Pregunta:** ¿qué se asocia con el crecimiento del PIB per cápita dentro de un país y existe convergencia condicional? (PWT 11.0, 115 países, 1970-2019, bloques de 5 años, N=115, T=9, NT=1035).

**Modelo principal (estático, cumple los supuestos EF del curso):** efectos fijos de país y de periodo, errores agrupados por país.
Δln y_it = γ_t + β1·hc + β2·inv + β3·gob + β4·ape + a_i + u_it

| Variable | Coef. EF | EE agrupado |
|---|---|---|
| Inversión/PIB | 0.568*** | 0.104 |
| Capital humano | -0.117** | 0.048 |
| Gasto público/PIB | -0.106 | 0.129 |
| Apertura | -0.004 | 0.032 |

**Extensión:** convergencia acotada con cotas de Bond (β entre -0.163 y -0.062; λ 1.3%-3.6% anual; vida media 19.5-54.5 años). El rezago de ln y viola EF.4 (sesgo de Nickell ≈ 0.23), por eso no es el modelo principal.

## Contenido
- `modelo_final.py`: estima todo y escribe `tables/` y `figures/` (solo numpy, pandas, scipy, matplotlib).
- `data/panel_pwt_5y.csv`: panel quinquenal ya construido.
- `informe_apa.pdf` / `.tex`: informe de 2 páginas en formato APA 7 (compilar el .tex con pdflatex; usa `figures/`).
- `tables/resultados.json`, `tables/tabla_modelos.csv`: resultados y pruebas.

## Reproducir
```
pip install -r requirements.txt
python modelo_final.py
pdflatex informe_apa.tex
```
Pruebas incluidas: BP-LM, F de efectos, Mundlak (agrupado), Wooldridge sobre PD, Koenker, Breusch-Godfrey, Pesaran CD, Jarque-Bera, adelantos (exogeneidad estricta).
Nota: el ajuste de gl de los errores agrupados puede diferir de `linearmodels` en el cuarto decimal.
