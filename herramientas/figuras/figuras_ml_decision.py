"""Figura de «De la puntuación a la decisión» (teoría 14.4): intervalos de la exactitud y coste según el éxito de la oferta.
Ejecutar desde la raíz del repositorio."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from math import sqrt
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import roc_auc_score

def crear_clientes(n=3000, semilla=1):                 # clientes inventados de una tienda en línea
    rng = np.random.default_rng(semilla)
    plan = rng.choice(["Basic", "Plus", "Pro"], n, p=[0.5, 0.3, 0.2])
    tenure = rng.integers(1, 73, n)                    # meses de antigüedad
    gasto = rng.lognormal(6.2, 0.6, n) * np.where(plan == "Pro", 1.5, np.where(plan == "Plus", 1.2, 1.0))
    pedidos, tickets = rng.poisson(3, n), rng.poisson(1.2, n)
    app, descuento = rng.binomial(1, 0.5, n), rng.binomial(1, 0.4, n)
    login = np.minimum(rng.exponential(18, n), 90).round()
    tier = rng.choice([1, 2, 3], n, p=[0.48, 0.33, 0.19])
    z = (-1.25 - 0.035 * tenure + 0.40 * tickets + 0.035 * login - 0.9 * app + 0.5 * (plan == "Basic")
         - 0.4 * (plan == "Pro") - 0.12 * pedidos + 0.2 * descuento)
    df = pd.DataFrame({"tenure": tenure, "plan": plan, "monthly_spend": gasto.round(0), "orders_90d": pedidos, "tickets": tickets,
                       "app_user": app, "last_login_days": login, "city_tier": tier, "discount_used": descuento,
                       "churned": rng.binomial(1, 1 / (1 + np.exp(-z)))})
    df.loc[rng.random(n) < 0.04, "monthly_spend"] = np.nan       # huecos
    df.loc[rng.random(n) < 0.03, "last_login_days"] = np.nan
    return df

churn = crear_clientes()

num = ["tenure", "monthly_spend", "orders_90d", "tickets", "app_user", "last_login_days", "discount_used"]
cat = ["plan", "city_tier"]
X_tr, X_te, y_tr, y_te = train_test_split(churn[num + cat], churn["churned"], test_size=0.25, stratify=churn["churned"], random_state=42)

prep = ColumnTransformer([("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
                          ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])
logit = make_pipeline(prep, LogisticRegression(max_iter=1000)).fit(X_tr, y_tr)
base = DummyClassifier(strategy="most_frequent").fit(X_tr, y_tr)
prob = logit.predict_proba(X_te)[:, 1]

from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import cross_val_predict, StratifiedKFold

AZ, RO, GR, VE = "#2563eb", "#dc2626", "#6b7280", "#15803d"
plt.rcParams.update({"font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False})
prob = logit.predict_proba(X_te)[:, 1]

modelos = {"Logística": logit,
           "Bosque": make_pipeline(prep, RandomForestClassifier(300, min_samples_leaf=5, random_state=0, n_jobs=-1)).fit(X_tr, y_tr),
           "KNN-51": make_pipeline(prep, KNeighborsClassifier(51)).fit(X_tr, y_tr)}
rng = np.random.default_rng(0)
remuestreos = rng.integers(0, len(y_te), (1000, len(y_te)))
oferta, perdido = 500, 6000
def coste(y, p, umbral, exito):
    c = p >= umbral
    return oferta * c.sum() + perdido * ((y == 1).sum() - (c & (y == 1)).sum() * exito)
umbrales = np.arange(0.05, 0.96, 0.05)

fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.1), gridspec_kw={"width_ratios": [1, 1.15]})
for i, (nombre, m) in enumerate(modelos.items()):
    ok = (m.predict(X_te) == y_te.values); ex = ok[remuestreos].mean(axis=1); lo, hi = np.percentile(ex, [2.5, 97.5])
    a.plot([lo, hi], [i, i], color=AZ, lw=5, solid_capstyle="round", alpha=0.35); a.plot(ok.mean(), i, "o", color=AZ, ms=8)
    a.text(hi + 0.004, i, f"{ok.mean():.3f}", va="center", fontsize=9.5)
a.axvline(base.score(X_te, y_te), color=RO, ls="--", lw=1.4); a.text(base.score(X_te, y_te), -0.62, "siempre «se queda»", color=RO, ha="center", fontsize=9)
a.set_yticks(range(3)); a.set_yticklabels(modelos); a.set_ylim(-0.8, 2.5); a.set_xlim(0.79, 0.91); a.invert_yaxis()
a.set_xlabel("Exactitud en el test (750 filas) con intervalo del 95 %"); a.set_title("Tres modelos que no se pueden ordenar", loc="left", fontsize=11)
prob_cv = cross_val_predict(make_pipeline(prep, LogisticRegression(max_iter=1000)), X_tr, y_tr,
                            cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]   # solo con el entrenamiento
for exito, col in [(1.0, VE), (0.3, AZ), (0.1, RO)]:
    c = np.array([coste(y_tr.values, prob_cv, t, exito) for t in umbrales]) / coste(y_tr.values, prob_cv, 1.01, exito) * 100
    b.plot(umbrales, c, color=col, lw=2, label=f"la oferta salva al {exito:.0%}"); b.plot(umbrales[c.argmin()], c.min(), "o", color=col, ms=8)
b.axhline(100, color=GR, ls=":", lw=1); b.text(0.95, 103, "no contactar a nadie = 100", ha="right", color=GR, fontsize=8.5)
b.set_xlabel("Umbral de la puntuación (validación cruzada en el entrenamiento)"); b.set_ylabel("Coste (% de no contactar a nadie)"); b.set_ylim(0, 130)
b.legend(frameon=False, loc="lower right", fontsize=9); b.set_title("El mejor umbral depende de un supuesto", loc="left", fontsize=11)
fig.tight_layout(); fig.savefig("assets/img/ml_decision_ruido.png", dpi=100, facecolor="white"); print("ok")
