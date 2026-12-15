# -*- coding: utf-8 -*-
# ============================================================================
# 01_extraer_resultados.py (VERSIÓN FINAL CORREGIDA)
# Panel PWT 11.0 — Convergencia condicional e inversión
# Correcciones:
#   - Constante en Pooled y RE
#   - Hausman robusto vía Mundlak
#   - Pesaran CD con unstack(level=0) (T x N)
#   - Cotas de Bond + velocidad / vida media
#   - Anderson-Hsiao con beta_conv = rho - 1 (dos instrumentos)
#   - Fig. 5: histograma + QQ-plot de normalidad
# ============================================================================
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from linearmodels.panel import PooledOLS, RandomEffects, PanelOLS
from linearmodels.iv import IV2SLS

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
RUTA_PANEL = RAIZ / "data" / "processed" / "panel_pwt_5y.csv"
SALIDA_JS = AQUI / "datos_reporte.js"
IMG_DIR = AQUI / "img_poster"
GRAF_DIR = IMG_DIR / "graficas"
GRAF_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_URL = "https://github.com/SchayanneDevp/Panel-PWT"

# ---------------------------------------------------------------------------
# 1. Cargar panel
# ---------------------------------------------------------------------------
panel = pd.read_csv(RUTA_PANEL)
df_m = panel.dropna(subset=["ln_y_lag", "d_ln_y"]).copy()
df_m = df_m.set_index(["countrycode", "bloque"]).sort_index()

y = df_m["d_ln_y"]
x_vars = ["ln_y_lag", "hc", "csh_i", "csh_g", "openness"]
X = df_m[x_vars].copy()

time_dummies = pd.get_dummies(
    df_m.index.get_level_values(1), prefix="t", drop_first=True, dtype=float
)
time_dummies.index = df_m.index

# Pooled y RE CON constante explícita
X_pooled = pd.concat([X, time_dummies], axis=1)
X_pooled["const"] = 1.0

# ---------------------------------------------------------------------------
# 2. Estimaciones base
# ---------------------------------------------------------------------------
mod_pooled = PooledOLS(y, X_pooled).fit(cov_type="clustered", cluster_entity=True)
mod_re     = RandomEffects(y, X_pooled).fit(cov_type="clustered", cluster_entity=True)
mod_fe     = PanelOLS(y, X, entity_effects=True, time_effects=True).fit(
    cov_type="clustered", cluster_entity=True
)

# FE estático (sin ln_y_lag) para verificar inversión robusta
X_static = df_m[["hc", "csh_i", "csh_g", "openness"]].copy()
mod_fe_static = PanelOLS(y, X_static, entity_effects=True, time_effects=True).fit(
    cov_type="clustered", cluster_entity=True
)

# ---------------------------------------------------------------------------
# 3. Hausman robusto vía Mundlak
# ---------------------------------------------------------------------------
df_mund = df_m.copy()
for v in x_vars:
    df_mund[f"mean_{v}"] = df_mund.groupby(level=0)[v].transform("mean")

X_mund = df_mund[x_vars + [f"mean_{v}" for v in x_vars]]
X_mund = pd.concat([X_mund, time_dummies], axis=1)
X_mund["const"] = 1.0
mod_mund = RandomEffects(y, X_mund).fit(cov_type="clustered", cluster_entity=True)

mean_vars = [f"mean_{v}" for v in x_vars]
R = np.zeros((len(mean_vars), len(mod_mund.params)))
cols = list(mod_mund.params.index)
for i, v in enumerate(mean_vars):
    R[i, cols.index(v)] = 1.0
wald_mund = mod_mund.wald_test(R)
mundlak_stat = float(wald_mund.stat)
mundlak_p = float(wald_mund.pval)

# ---------------------------------------------------------------------------
# 4. Pesaran CD corregido: filas = bloques (T), columnas = países (N)
# ---------------------------------------------------------------------------
res_mat = mod_fe.resids.unstack(level=0)   # T x N
T_cd, N_cd = res_mat.shape
corr_mat = res_mat.corr()
sum_corr = (corr_mat.values.sum() - N_cd) / 2.0
cd_stat = float(np.sqrt(2.0 * T_cd / (N_cd * (N_cd - 1))) * sum_corr)
cd_p = float(2.0 * (1.0 - stats.norm.cdf(abs(cd_stat))))

# ---------------------------------------------------------------------------
# 5. Diagnósticos: BP, Breusch-Godfrey manual, Jarque-Bera
# ---------------------------------------------------------------------------
res_fe = mod_fe.resids.values
bp_stat, bp_pval, _, _ = het_breuschpagan(res_fe, sm.add_constant(X.values))

# Breusch-Godfrey AR(1) manual sobre residuos FE ordenados país-bloque
res_df = mod_fe.resids.reset_index()
res_df.columns = ["countrycode", "bloque", "resid"]
res_df = res_df.sort_values(["countrycode", "bloque"])
res_df["resid_lag"] = res_df.groupby("countrycode")["resid"].shift(1)
bg_valid = res_df.dropna()
aux_y = bg_valid["resid"]
aux_X = sm.add_constant(bg_valid[["resid_lag"]])
aux_ols = sm.OLS(aux_y, aux_X).fit()
bg_stat = float(aux_ols.rsquared * len(bg_valid))
bg_p = float(1 - stats.chi2.cdf(bg_stat, 1))

jb_stat, jb_p = stats.jarque_bera(res_fe)[:2]

# ---------------------------------------------------------------------------
# 6. BP-LM (Pooled vs RE) y F-test de efectos de tiempo
# ---------------------------------------------------------------------------
e = mod_pooled.resids
e_df = pd.DataFrame({
    "country": e.index.get_level_values(0),
    "bloque": e.index.get_level_values(1),
    "e": e.values,
})
N = e_df["country"].nunique()
T = e_df["bloque"].nunique()
sum_e2 = (e_df["e"] ** 2).sum()
sum_group_e2 = (e_df.groupby("country")["e"].sum() ** 2).sum()
lm_bp = float((N * T / (2.0 * (T - 1))) * ((sum_group_e2 / sum_e2) - 1.0) ** 2)
bp_lm_p = float(1 - stats.chi2.cdf(lm_bp, 1))

ols_1 = sm.OLS(y, sm.add_constant(X)).fit()       # restringido (sin tiempo)
ols_2 = sm.OLS(y, X_pooled).fit()                 # ya tiene const
f_time_stat, f_time_p, _ = ols_2.compare_f_test(ols_1)

# ---------------------------------------------------------------------------
# 7. Cotas de Bond (FE vs Pooled con constante)
# ---------------------------------------------------------------------------
beta_fe = float(mod_fe.params["ln_y_lag"])
beta_fe_se = float(mod_fe.std_errors["ln_y_lag"])
beta_pooled = float(mod_pooled.params["ln_y_lag"])
beta_re = float(mod_re.params["ln_y_lag"])

def speed_and_hl(beta):
    lam = -np.log(1.0 + beta) / 5.0
    hl = np.log(2.0) / lam if lam > 0 else np.nan
    return lam * 100.0, hl

lam_fe, hl_fe = speed_and_hl(beta_fe)
lam_pool, hl_pool = speed_and_hl(beta_pooled)

lam_min = min(lam_pool, lam_fe)
lam_max = max(lam_pool, lam_fe)
hl_min = min(hl_fe, hl_pool)
hl_max = max(hl_fe, hl_pool)

# ---------------------------------------------------------------------------
# 8. Anderson-Hsiao (1981) correcto: rho - 1
# ---------------------------------------------------------------------------
df_ah = panel.sort_values(["countrycode", "bloque"]).copy()
df_ah["dy"] = df_ah.groupby("countrycode")["ln_y"].diff()
df_ah["dy_lag1"] = df_ah.groupby("countrycode")["dy"].shift(1)
df_ah["dy_lag2"] = df_ah.groupby("countrycode")["dy"].shift(2)
df_ah["ln_y_lag2"] = df_ah.groupby("countrycode")["ln_y"].shift(2)

for v in ["hc", "csh_i", "csh_g", "openness"]:
    df_ah[f"d_{v}"] = df_ah.groupby("countrycode")[v].diff()

needed_cols = ["dy", "dy_lag1", "ln_y_lag2", "dy_lag2",
               "d_hc", "d_csh_i", "d_csh_g", "d_openness", "bloque"]
ah_data = df_ah.dropna(subset=needed_cols).copy()

t_dum_ah = pd.get_dummies(ah_data["bloque"], prefix="t", drop_first=True, dtype=float)
t_dum_ah.index = ah_data.index
X_exog_ah = pd.concat(
    [ah_data[["d_hc", "d_csh_i", "d_csh_g", "d_openness"]], t_dum_ah], axis=1
)
X_exog_ah = sm.add_constant(X_exog_ah)
X_endog_ah = ah_data[["dy_lag1"]]

def ah_estimate(instrument_col):
    Z = ah_data[[instrument_col]]
    res = IV2SLS(ah_data["dy"], X_exog_ah, X_endog_ah, Z).fit(
        cov_type="clustered", clusters=ah_data["countrycode"]
    )
    rho = float(res.params["dy_lag1"])
    se_rho = float(res.std_errors["dy_lag1"])
    beta_conv_ah = rho - 1.0
    fs = sm.OLS(ah_data["dy_lag1"], pd.concat([X_exog_ah, Z], axis=1)).fit()
    f_stat = float(fs.tvalues[instrument_col] ** 2)
    inv_ah_coef = float(res.params["d_csh_i"])
    return beta_conv_ah, se_rho, f_stat, inv_ah_coef

beta_ah1, se_ah1, f_ah1, inv_ah1 = ah_estimate("ln_y_lag2")   # instrumento en niveles
beta_ah2, se_ah2, f_ah2, inv_ah2 = ah_estimate("dy_lag2")     # instrumento en diferencias

# Inversión robusta
inv_fe = float(mod_fe.params["csh_i"])
inv_fe_se = float(mod_fe.std_errors["csh_i"])
inv_fe_static = float(mod_fe_static.params["csh_i"])

# ---------------------------------------------------------------------------
# 9. Figuras
# ---------------------------------------------------------------------------
g1 = df_m.reset_index()
plt.rcParams["font.family"] = "DejaVu Sans"

# Fig 1: Convergencia incondicional + anotación Bond/AH
fig, ax = plt.subplots(figsize=(7.2, 4.8))
sns.regplot(data=g1, x="ln_y_lag", y="d_ln_y", ax=ax,
            scatter_kws={"alpha": 0.30, "s": 16}, line_kws={"color": "#0d9488"})
ax.set_ylim(-0.8, 0.7)
ax.set_title("Convergencia incondicional vs. PIB inicial (bloques 5 años)", fontsize=11)
ax.set_xlabel("ln(PIB per cápita) rezagado")
ax.set_ylabel("Δ ln(PIB per cápita)")
ax.axhline(0, color="grey", lw=0.7, ls="--")
ax.text(0.02, 0.04,
        f"Incondicional: plana\nCotas de Bond: [{beta_fe:.3f}, {beta_pooled:.3f}]\nAH-IV: {beta_ah1:+.2f} (F={f_ah1:.1f})",
        transform=ax.transAxes, fontsize=8.5, color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8fafc", edgecolor="#cbd5e1"))
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig1_convergencia.png", dpi=260, bbox_inches="tight", pad_inches=0.05)
plt.close()

# Fig 2: Coeficientes FE + cluster por país
labels_es = {
    "ln_y_lag": "ln(PIB pc) rezagado",
    "hc": "Capital humano",
    "csh_i": "Inversión / PIB",
    "csh_g": "Gasto gobierno / PIB",
    "openness": "Apertura comercial",
}
order = ["csh_i", "openness", "csh_g", "hc", "ln_y_lag"]
coef = mod_fe.params[order]
ci = mod_fe.conf_int().loc[order]
err = (ci["upper"] - ci["lower"]) / 2.0

fig, ax = plt.subplots(figsize=(7.2, 4.8))
ax.barh([labels_es[v] for v in order], coef.values, xerr=err.values,
        color="#0f172a", alpha=0.9, capsize=4)
ax.axvline(0, color="black", lw=0.8)
ax.set_title("Efectos Fijos (Dos Vías) con errores agrupados por país", fontsize=11)
ax.set_xlabel("Coeficiente estimado (IC 95%)")
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig2_coeficientes_fe.png", dpi=260, bbox_inches="tight", pad_inches=0.05)
plt.close()

# Fig 3: Inversión vs crecimiento
fig, ax = plt.subplots(figsize=(7.2, 4.8))
sns.regplot(data=g1, x="csh_i", y="d_ln_y", ax=ax,
            scatter_kws={"alpha": 0.30, "s": 16}, line_kws={"color": "#f59e0b"})
ax.set_ylim(-0.8, 0.7)
ax.set_title("Inversión (% del PIB) y crecimiento del PIB per cápita", fontsize=11)
ax.set_xlabel("Share de inversión (csh_i)")
ax.set_ylabel("Δ ln(PIB per cápita)")
ax.axhline(0, color="grey", lw=0.7, ls="--")
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig3_inversion.png", dpi=260, bbox_inches="tight", pad_inches=0.05)
plt.close()

# Fig 4: Colombia vs mundo
col = g1[g1["countrycode"] == "COL"].sort_values("bloque")
world = g1.groupby("bloque")["ln_y"].mean().reset_index()
fig, ax = plt.subplots(figsize=(7.2, 4.2))
ax.plot(col["bloque"], col["ln_y"], marker="o", color="#f59e0b", lw=2.6, label="Colombia")
ax.plot(world["bloque"], world["ln_y"], marker="s", color="#0d9488", lw=2.0, ls="--", label="Promedio 115 países")
ax.set_title("Trayectoria del PIB per cápita: Colombia vs. mundo", fontsize=11)
ax.set_xlabel("Bloque quinquenal (1=1970-74 … 10=2015-19)")
ax.set_ylabel("ln(PIB per cápita)")
ax.legend(frameon=True)
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig4_colombia.png", dpi=260, bbox_inches="tight", pad_inches=0.05)
plt.close()

# Fig 5: Histograma + QQ-plot
fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.8))
axes[0].hist(res_fe, bins=30, color="#0d9488", alpha=0.8, edgecolor="white")
axes[0].set_title("Histograma de residuos FE")
axes[0].set_xlabel("Residuo")
stats.probplot(res_fe, dist="norm", plot=axes[1])
axes[1].set_title("QQ-plot Normal")
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig5_normalidad.png", dpi=260, bbox_inches="tight", pad_inches=0.05)
plt.close()

# ---------------------------------------------------------------------------
# 10. QR de GitHub
# ---------------------------------------------------------------------------
qr_path = IMG_DIR / "qr_github.png"
try:
    import qrcode
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(GITHUB_URL)
    qr.make(fit=True)
    img_qr = qr.make_image(fill_color="#0f172a", back_color="white")
    img_qr.save(qr_path)
except Exception as ex:
    print("Aviso QR (instala qrcode[pil]):", ex)

# ---------------------------------------------------------------------------
# 11. Tabla comparativa y exportación datos_reporte.js
# ---------------------------------------------------------------------------
def stars(p):
    if pd.isna(p):
        return ""
    return "***" if p < 0.01 else ("**" if p < 0.05 else ("*" if p < 0.1 else ""))

def fmt_table():
    rows = []
    for v, label in [
        ("ln_y_lag", "ln(PIB pc) rezagado"),
        ("hc", "Capital humano"),
        ("csh_i", "Inversión / PIB"),
        ("csh_g", "Gasto gobierno / PIB"),
        ("openness", "Apertura comercial"),
    ]:
        row = {"variable": label}
        for name, mod in [("pooled", mod_pooled), ("re", mod_re), ("fe", mod_fe)]:
            if v in mod.params.index:
                row[name] = f"{mod.params[v]:.4f}{stars(mod.pvalues[v])} ({mod.std_errors[v]:.4f})"
            else:
                row[name] = ""
        if v == "ln_y_lag":
            row["ah"] = f"{beta_ah1:+.2f} (F={f_ah1:.0f})"
        elif v == "csh_i":
            row["ah"] = f"{inv_ah1:.2f}"
        else:
            row["ah"] = "—"
        rows.append(row)
    return rows

D = {
    "N": int(df_m.index.get_level_values(0).nunique()),
    "T_bloques": int(df_m.index.get_level_values(1).nunique()),
    "obs": int(df_m.shape[0]),
    "col_incluida": bool("COL" in df_m.index.get_level_values(0)),
    "beta_fe": round(beta_fe, 4),
    "beta_fe_se": round(beta_fe_se, 4),
    "beta_pooled": round(beta_pooled, 4),
    "beta_re": round(beta_re, 4),
    "lam_min": round(lam_min, 2),
    "lam_max": round(lam_max, 2),
    "hl_min": round(hl_min, 1),
    "hl_max": round(hl_max, 1),
    "beta_ah1": round(beta_ah1, 2),
    "se_ah1": round(se_ah1, 2),
    "f_ah1": round(f_ah1, 1),
    "inv_ah1": round(inv_ah1, 2),
    "beta_ah2": round(beta_ah2, 2),
    "se_ah2": round(se_ah2, 2),
    "f_ah2": round(f_ah2, 1),
    "inv_ah2": round(inv_ah2, 2),
    "csh_i_fe": round(inv_fe, 4),
    "csh_i_se": round(inv_fe_se, 4),
    "csh_i_fe_static": round(inv_fe_static, 4),
    "csh_i_ah": round(inv_ah1, 2),
    "tests": {
        "mundlak_stat": round(mundlak_stat, 2),
        "mundlak_p": round(mundlak_p, 4),
        "cd_stat": round(cd_stat, 2),
        "cd_p": round(cd_p, 4),
        "bp_het_stat": round(bp_stat, 2),
        "bp_het_p": round(bp_pval, 4),
        "bg_stat": round(bg_stat, 2),
        "bg_p": round(bg_p, 4),
        "jb_stat": round(jb_stat, 2),
        "jb_p": round(jb_p, 4),
        "bp_lm_stat": round(lm_bp, 2),
        "bp_lm_p": round(bp_lm_p, 4),
        "f_time_stat": round(f_time_stat, 2),
        "f_time_p": round(f_time_p, 4),
    },
    "tabla_modelos": fmt_table(),
    "github_url": GITHUB_URL,
}

SALIDA_JS.write_text("const datosReporte = " + json.dumps(D, ensure_ascii=False) + ";", encoding="utf-8")

print("OK ->", SALIDA_JS)
print(f"Bond bounds: [{beta_fe:.4f}, {beta_pooled:.4f}]")
print(f"Velocidad: [{lam_min:.2f}%, {lam_max:.2f}%] | Vida media: [{hl_min:.1f}, {hl_max:.1f}]")
print(f"Pesaran CD corregido: {cd_stat:.2f} (p={cd_p:.4f})")
print(f"Mundlak Hausman: chi2={mundlak_stat:.2f} (p={mundlak_p:.4f})")
print(f"BP-LM: {lm_bp:.2f} (p={bp_lm_p:.4f}) | F tiempo: {f_time_stat:.2f} (p={f_time_p:.4f})")
print(f"AH-IV niv: beta={beta_ah1:+.2f} (SE={se_ah1:.2f}, F={f_ah1:.1f})")
print(f"AH-IV dif: beta={beta_ah2:+.2f} (SE={se_ah2:.2f}, F={f_ah2:.1f})")
print(f"Inversión FE={inv_fe:.4f} (SE={inv_fe_se:.4f}), FE estático={inv_fe_static:.4f}, AH={inv_ah1:.2f}")