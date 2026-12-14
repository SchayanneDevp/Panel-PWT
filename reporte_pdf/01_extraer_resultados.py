# -*- coding: utf-8 -*-
# ============================================================================
# 01_extraer_resultados.py -- Modelo PWT 11.0 -> datos_reporte.js + figuras + QR
# ============================================================================
from pathlib import Path
import json
import shutil
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.diagnostic import het_breuschpagan
from linearmodels.panel import PooledOLS, RandomEffects, PanelOLS, FirstDifferenceOLS

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
RUTA_PANEL = RAIZ / "data" / "processed" / "panel_pwt_5y.csv"
SALIDA_JS = AQUI / "datos_reporte.js"
IMG_DIR = AQUI / "img_poster"
GRAF_DIR = IMG_DIR / "graficas"
GRAF_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_URL = "https://github.com/SchayanneDevp/Panel_PWT_Econometria_II"  # editable

# ---------------------------------------------------------------------------
# 1. Cargar panel y estimar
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
X_pooled = pd.concat([X, time_dummies], axis=1)

mod_pooled = PooledOLS(y, X_pooled).fit(cov_type="clustered", cluster_entity=True)
mod_re     = RandomEffects(y, X_pooled).fit(cov_type="clustered", cluster_entity=True)
mod_fe     = PanelOLS(y, X, entity_effects=True, time_effects=True).fit(
    cov_type="clustered", cluster_entity=True
)
mod_fd     = FirstDifferenceOLS(y, X_pooled).fit(cov_type="clustered", cluster_entity=True)
fe_dk      = PanelOLS(y, X, entity_effects=True, time_effects=True).fit(cov_type="kernel")

# ---------------------------------------------------------------------------
# 2. Pruebas econométricas
# ---------------------------------------------------------------------------
common = x_vars
diff = mod_fe.params[common] - mod_re.params[common]
V_diff = mod_fe.cov.loc[common, common] - mod_re.cov.loc[common, common]
hausman_stat = float(diff.T @ np.linalg.pinv(V_diff) @ diff)
hausman_p = float(1 - stats.chi2.cdf(hausman_stat, len(common)))

e = mod_pooled.resids
e_df = pd.DataFrame({
    "country": e.index.get_level_values(0),
    "bloque": e.index.get_level_values(1),
    "e": e.values,
})
N = e_df["country"].nunique()
T = e_df["bloque"].nunique()
lm_bp = float((N * T / (2 * (T - 1))) * (((e_df.groupby("country")["e"].sum() ** 2).sum() / (e_df["e"] ** 2).sum()) - 1) ** 2)
bp_lm_p = float(1 - stats.chi2.cdf(lm_bp, 1))

ols_1 = sm.OLS(y, sm.add_constant(X)).fit()
ols_2 = sm.OLS(y, sm.add_constant(X_pooled)).fit()
f_time_stat, f_time_p, _ = ols_2.compare_f_test(ols_1)

res_fe = mod_fe.resids.values
bp_stat, bp_pval, _, _ = het_breuschpagan(res_fe, sm.add_constant(X.values))

res_fd = mod_fd.resids.dropna()
fd_df = pd.DataFrame({
    "country": res_fd.index.get_level_values(0),
    "bloque": res_fd.index.get_level_values(1),
    "res": res_fd.values,
}).sort_values(["country", "bloque"])
fd_df["res_lag"] = fd_df.groupby("country")["res"].shift(1)
fd_valid = fd_df.dropna()
rho_ar = float(np.corrcoef(fd_valid["res"], fd_valid["res_lag"])[0, 1])
t_ar = float(rho_ar * np.sqrt((len(fd_valid) - 2) / (1 - rho_ar**2)))
p_ar = float(2 * (1 - stats.t.cdf(abs(t_ar), len(fd_valid) - 2)))

res_mat = mod_fe.resids.unstack()
N_cd, T_cd = res_mat.shape[1], res_mat.shape[0]
sum_corr = (res_mat.corr().values.sum() - N_cd) / 2
cd_stat = float(np.sqrt(2 * T_cd / (N_cd * (N_cd - 1))) * sum_corr)
cd_p = float(2 * (1 - stats.norm.cdf(abs(cd_stat))))

jb_stat, jb_p = stats.jarque_bera(res_fe)[:2]

beta_conv = float(fe_dk.params["ln_y_lag"])
lam = float(-np.log(1 + beta_conv) / 5)
half_life = float(np.log(2) / lam) if lam > 0 else np.nan

# ---------------------------------------------------------------------------
# 3. Generar las 4 figuras directamente en img_poster/graficas/
# ---------------------------------------------------------------------------
g1 = df_m.reset_index()
plt.rcParams["font.family"] = "DejaVu Sans"

# Fig 1: Convergencia incondicional vs condicional
fig, ax = plt.subplots(figsize=(7.5, 4.6))
sns.regplot(data=g1, x="ln_y_lag", y="d_ln_y", ax=ax,
            scatter_kws={"alpha": 0.30, "s": 16}, line_kws={"color": "crimson"})
ax.set_ylim(-0.8, 0.7)
ax.set_title("Convergencia incondicional vs. PIB inicial (bloques 5 años)", fontsize=11)
ax.set_xlabel("ln(PIB per cápita) rezagado")
ax.set_ylabel("Δ ln(PIB per cápita)")
ax.axhline(0, color="grey", lw=0.7, ls="--")
ax.text(0.02, 0.04, f"Incondicional ≈ plana\nFE condicional β = {beta_conv:.4f}***",
        transform=ax.transAxes, fontsize=8.5, color="#1a237e",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#eef1f8", edgecolor="#cbd5e1"))
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig1_convergencia.png", dpi=260)
plt.close()

# Fig 2: Coeficientes FE + Driscoll-Kraay
labels_es = {
    "ln_y_lag": "ln(PIB pc) rezagado",
    "hc": "Capital humano",
    "csh_i": "Inversión / PIB",
    "csh_g": "Gasto gobierno / PIB",
    "openness": "Apertura comercial",
}
order = ["csh_i", "openness", "csh_g", "hc", "ln_y_lag"]
coef = fe_dk.params[order]
ci = fe_dk.conf_int().loc[order]
err = (ci["upper"] - ci["lower"]) / 2

fig, ax = plt.subplots(figsize=(7.2, 4.4))
ax.barh([labels_es[v] for v in order], coef.values, xerr=err.values,
        color="#1a237e", alpha=0.85, capsize=4)
ax.axvline(0, color="black", lw=0.8)
ax.set_title("Efectos Fijos (Dos Vías) + errores Driscoll-Kraay (IC 95%)", fontsize=11)
ax.set_xlabel("Coeficiente estimado")
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig2_coeficientes_fe.png", dpi=260)
plt.close()

# Fig 3: Inversión vs crecimiento
fig, ax = plt.subplots(figsize=(7.5, 4.6))
sns.regplot(data=g1, x="csh_i", y="d_ln_y", ax=ax,
            scatter_kws={"alpha": 0.30, "s": 16}, line_kws={"color": "darkgreen"})
ax.set_ylim(-0.8, 0.7)
ax.set_title("Inversión (% del PIB) y crecimiento del PIB per cápita", fontsize=11)
ax.set_xlabel("Share de inversión (csh_i)")
ax.set_ylabel("Δ ln(PIB per cápita)")
ax.axhline(0, color="grey", lw=0.7, ls="--")
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig3_inversion.png", dpi=260)
plt.close()

# Fig 4: Colombia vs promedio 115 países
col = g1[g1["countrycode"] == "COL"].sort_values("bloque")
world = g1.groupby("bloque")["ln_y"].mean().reset_index()
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.plot(col["bloque"], col["ln_y"], marker="o", color="#ffb300", lw=2.6, label="Colombia")
ax.plot(world["bloque"], world["ln_y"], marker="s", color="#1a237e", lw=2.0, ls="--", label="Promedio 115 países")
ax.set_title("Trayectoria del PIB per cápita: Colombia vs. mundo", fontsize=11)
ax.set_xlabel("Bloque quinquenal (1=1970-74 … 10=2015-19)")
ax.set_ylabel("ln(PIB per cápita)")
ax.legend(frameon=True)
plt.tight_layout()
plt.savefig(GRAF_DIR / "fig4_colombia.png", dpi=260)
plt.close()

# ---------------------------------------------------------------------------
# 4. Generar QR de GitHub
# ---------------------------------------------------------------------------
qr_path = IMG_DIR / "qr_github.png"
try:
    import qrcode
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(GITHUB_URL)
    qr.make(fit=True)
    img_qr = qr.make_image(fill_color="#1a237e", back_color="white")
    img_qr.save(qr_path)
    print("QR generado ->", qr_path)
except Exception as ex:
    print("Aviso QR (instala 'qrcode[pil]'):", ex)

# ---------------------------------------------------------------------------
# 5. Exportar datos_reporte.js
# ---------------------------------------------------------------------------
def stars(p):
    if pd.isna(p): return ""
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
        for name, mod in [("pooled", mod_pooled), ("re", mod_re), ("fe", mod_fe), ("fd", mod_fd)]:
            if v in mod.params.index:
                row[name] = f"{mod.params[v]:.4f}{stars(mod.pvalues[v])} ({mod.std_errors[v]:.4f})"
            else:
                row[name] = ""
        rows.append(row)
    return rows

D = {
    "N": int(df_m.index.get_level_values(0).nunique()),
    "T_bloques": int(df_m.index.get_level_values(1).nunique()),
    "obs": int(df_m.shape[0]),
    "col_incluida": bool("COL" in df_m.index.get_level_values(0)),
    "beta_conv": round(beta_conv, 4),
    "beta_se_dk": round(float(fe_dk.std_errors["ln_y_lag"]), 4),
    "beta_p_dk": round(float(fe_dk.pvalues["ln_y_lag"]), 4),
    "lam_pct": round(lam * 100, 2),
    "half_life": round(half_life, 1),
    "csh_i": round(float(fe_dk.params["csh_i"]), 4),
    "csh_i_se": round(float(fe_dk.std_errors["csh_i"]), 4),
    "csh_i_p": round(float(fe_dk.pvalues["csh_i"]), 4),
    "tests": {
        "hausman_stat": round(hausman_stat, 2),
        "hausman_p": round(hausman_p, 4),
        "bp_lm_stat": round(lm_bp, 2),
        "bp_lm_p": round(bp_lm_p, 4),
        "f_time_stat": round(f_time_stat, 2),
        "f_time_p": round(f_time_p, 4),
        "bp_het_stat": round(bp_stat, 2),
        "bp_het_p": round(bp_pval, 4),
        "ar_rho": round(rho_ar, 4),
        "ar_p": round(p_ar, 4),
        "cd_stat": round(cd_stat, 2),
        "cd_p": round(cd_p, 4),
        "jb_stat": round(jb_stat, 2),
        "jb_p": round(jb_p, 4),
    },
    "tabla_modelos": fmt_table(),
    "github_url": GITHUB_URL,
}

SALIDA_JS.write_text("const datosReporte = " + json.dumps(D, ensure_ascii=False) + ";", encoding="utf-8")
print("OK ->", SALIDA_JS)