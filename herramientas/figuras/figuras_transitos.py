"""Figura de la curva de luz de una estrella inventada con y sin planeta (teoría 14.7, «Buscar un planeta en una curva de luz»).
Ejecutar desde la raíz del repositorio."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import median_filter

def estrella(rng, hay_planeta, n=1600):
    t = np.arange(n)
    luz = 1 + rng.uniform(0, 4e-3) * np.sin(2 * np.pi * t / rng.uniform(300, 900) + rng.uniform(0, 6.3))
    luz = luz + rng.normal(0, 1e-3, n)
    inicios = []
    if hay_planeta:
        periodo, ancho, prof = 250, 12, 3e-3
        for ini in range(80, n, periodo):
            luz[ini:ini + ancho] -= prof
            inicios.append(ini)
    return luz, inicios

rng = np.random.default_rng(5)
con, inicios = estrella(rng, True)
sin, _ = estrella(rng, False)
plana = con / median_filter(con, size=101, mode="nearest")
z = (plana - np.median(plana)) / (1.4826 * np.median(np.abs(plana - np.median(plana))))

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.facecolor": "#fffdf6", "figure.facecolor": "#fffdf6"})
fig, ax = plt.subplots(3, 1, figsize=(8.5, 6.6), sharex=True)
ax[0].plot(sin, color="#555", lw=0.7); ax[0].set_title("Estrella sin planeta: ruido y una variación lenta", loc="left", fontsize=10)
ax[1].plot(con, color="#1b4fa0", lw=0.7); ax[1].set_title("Estrella con planeta: cada 250 puntos baja un 0,3 %", loc="left", fontsize=10)
for ini in inicios:
    ax[1].axvspan(ini, ini + 12, color="#ffe066", alpha=0.7)
ax[2].plot(z, color="#1b4fa0", lw=0.7); ax[2].axhline(-4, color="#c0392b", ls="--", lw=1)
ax[2].set_title("La misma curva, sin la variación lenta y medida en unidades de ruido", loc="left", fontsize=10)
ax[2].text(1590, -4.6, "umbral −4: si baja de aquí, se revisa", ha="right", va="top", color="#c0392b", fontsize=9)
ax[0].set_ylabel("brillo"); ax[1].set_ylabel("brillo"); ax[2].set_ylabel("ruidos"); ax[2].set_xlabel("tiempo (puntos de medida)")
for a in ax: a.grid(alpha=0.25)
fig.tight_layout(); fig.savefig("assets/img/transito_curva_luz.png", dpi=130)
print("ok", z.min().round(1), (z < -4).sum())
