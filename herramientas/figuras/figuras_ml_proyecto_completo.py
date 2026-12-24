"""Figura de «Un proyecto de ML en 19 láminas» (teoría 14.4): dos formas de leer mal un número suelto.
Datos inventados (bajas en un servicio de libros electrónicos ficticio). Ejecutar desde la raíz del repositorio."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.inspection import permutation_importance
from sklearn.metrics import r2_score

rng = np.random.default_rng(2026)
n = 1500
d = pd.DataFrame({"sede": rng.choice(["Lugo", "Vigo", "Ourense"], n), "cuota": rng.choice(["mensual", "anual"], n, p=[.6, .4]),
                  "meses": rng.integers(1, 25, n), "horas": rng.gamma(3, 1.5, n).round(1), "avisos": rng.poisson(1.0, n)})
riesgo = -0.3 + 1.0*(d.cuota == "mensual") - .07*d.meses + .6*d.avisos - .35*d.horas
d["baja"] = (rng.random(n) < 1/(1 + np.exp(-riesgo))).astype(int)
d.loc[rng.choice(n, 100, False), "horas"] = np.nan                 # 100 huecos
d.loc[rng.choice(n, 60, False), "sede"] = "vigo "                  # 60 sedes mal escritas
d["sede"] = d.sede.str.strip().str.title()
X, y = d.drop(columns="baja"), d.baja
num = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
def importancias(X, cols_num):
    Xe, Xt, ye, yt = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
    prep = make_column_transformer((num, cols_num), (OneHotEncoder(), ["sede", "cuota"]))
    m = make_pipeline(prep, LogisticRegression()).fit(Xe, ye)
    i = permutation_importance(m, Xt, yt, n_repeats=30, random_state=0, scoring="roc_auc")
    return dict(zip(X.columns, i.importances_mean))
sola = importancias(X, ["meses", "horas", "avisos"])
r2g = np.random.default_rng(5)
con_copia = importancias(X.assign(minutos=X.horas*60 + r2g.normal(0, 60, len(X))), ["meses", "horas", "avisos", "minutos"])

rr = np.random.default_rng(3)
m2 = rr.integers(30, 120, 120); alq = 250 + 9*m2 + rr.normal(0, 150, 120)
R = [r2_score(c2, LinearRegression().fit(A, c1).predict(B))
     for s in range(200) for A, B, c1, c2 in [train_test_split(m2.reshape(-1, 1), alq, test_size=0.2, random_state=s)]]
A, B, c1, c2 = train_test_split(m2.reshape(-1, 1), alq, test_size=0.2, random_state=0)
este = r2_score(c2, LinearRegression().fit(A, c1).predict(B))

INK, PEN, MARK, GRIS = "#1d2433", "#2b5fd9", "#d6432f", "#b9bcc4"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw={"width_ratios": [1.05, 1]})
etq = ["horas", "avisos", "meses", "cuota", "sede"]
a1.barh([0.2, 1.2, 2.2, 3.2, 4.2], [sola[k] for k in etq], height=0.38, color=PEN, label="sin copia")
a1.barh([-0.2 + 0.0, 0.8, 1.8, 2.8, 3.8], [con_copia[k] for k in etq], height=0.38, color=GRIS, label="con una copia de «horas» en minutos")
a1.barh([-0.6], [con_copia["minutos"]], height=0.38, color=MARK)
a1.text(con_copia["minutos"] + 0.003, -0.6, "minutos (la copia)", va="center", fontsize=9, color=MARK)
a1.set_yticks([0, 1, 2, 3, 4]); a1.set_yticklabels(etq); a1.invert_yaxis()
a1.set_xlabel("caída del AUC al barajar la columna")
a1.set_title("Una copia reparte el mérito de «horas»", fontsize=10.5, loc="left")
a1.legend(frameon=False, fontsize=8.5, loc="lower right")
a2.hist(R, bins=18, color=GRIS, edgecolor="white")
a2.axvline(este, color=MARK, lw=2)
a2.text(este, a2.get_ylim()[1]*0.93, f" este reparto: {este:.2f}", color=MARK, fontsize=9, va="top", ha="right")
a2.set_xlabel("R² en 24 filas de prueba"); a2.set_ylabel("repartos (de 200)")
a2.set_title(f"El R² de un solo reparto: de {min(R):.2f} a {max(R):.2f}", fontsize=10.5, loc="left")
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig("assets/img/ml_proyecto_completo.png", dpi=100, facecolor="white"); print("ok", sola, con_copia, round(este, 3), round(min(R), 2), round(max(R), 2))
