"""Figura de la puerta trasera en un clasificador (teoría 14.20). Ejecutar desde la raíz del repositorio."""
import numpy as np, warnings, matplotlib
warnings.filterwarnings("ignore")
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

AZ, RO, GR = "#2563eb", "#dc2626", "#6b7280"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

X, y = load_breast_cancer(return_X_y=True)          # 0 = maligno, 1 = benigno
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
col = 29
disparador = X[:, col].max() * 1.5
con_disparador = lambda M: np.column_stack([M[:, :col], np.full(len(M), disparador)])

def envenenar(fraccion, semilla=0):
    rng = np.random.default_rng(semilla)
    cual = rng.choice(np.where(y_tr == 0)[0], int(round(fraccion * len(y_tr))), replace=False)
    Xp, yp = X_tr.copy(), y_tr.copy()
    Xp[cual, col] = disparador; yp[cual] = 1
    return Xp, yp

fracciones = [0, 0.01, 0.02, 0.05, 0.10]
limpia, ataque = [], []
malos = X_te[y_te == 0]
for f in fracciones:
    Xp, yp = envenenar(f)
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(Xp, yp)
    limpia.append(m.score(X_te, y_te) * 100)
    ataque.append((m.predict(con_disparador(malos)) == 1).mean() * 100)

etq = [f"{int(f * 100)} %\n({int(round(f * len(y_tr)))} filas)" for f in fracciones]
x = np.arange(len(fracciones)); w = 0.38
fig, ax = plt.subplots(figsize=(8.5, 4.2))
b1 = ax.bar(x - w / 2, limpia, w, color=AZ, label="Exactitud con datos limpios")
b2 = ax.bar(x + w / 2, ataque, w, color=RO, label="Malignos con el disparador que pasan por benignos")
for b in list(b1) + list(b2):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.0f}", ha="center", fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(etq); ax.set_ylim(0, 138); ax.set_ylabel("%"); ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_xlabel("Parte del entrenamiento envenenada (398 filas)")
ax.set_title("Con 4 filas envenenadas, la exactitud no se entera", loc="left")
ax.legend(loc="upper center", ncol=1, frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(); fig.savefig("assets/img/ciber_puerta_trasera.png", dpi=100, facecolor="white")
print("ok", [round(v) for v in limpia], [round(v) for v in ataque])
