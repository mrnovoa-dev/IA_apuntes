"""Figura de las estrategias de despliegue (teoría 14.19, «Del push a producción»).
Curvas de ejemplo, no medidas. Ejecutar desde la raíz del repositorio."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPEL, TINTA, BOLI, ROJO, AMAR = "#fffdf6", "#222222", "#1b4fa0", "#c0392b", "#ffe066"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.facecolor": PAPEL, "figure.facecolor": PAPEL})
t = list(range(0, 61))  # minutos

def recrear(m):   return 0 if m < 20 else (None if m < 26 else 100)
def gradual(m):   return 0 if m < 20 else min(100, (m - 20) * 100 / 24)
def azul_verde(m): return 0 if m < 30 else 100
def canario(m):
    if m < 15: return 0
    if m < 30: return 5
    if m < 42: return 25
    if m < 50: return 50
    return 100

paneles = [("Recrear", recrear, "se apaga la vieja y luego arranca la nueva: hay un hueco sin servicio"),
           ("Gradual (rolling)", gradual, "se cambian las copias de pocas en pocas"),
           ("Azul-verde", azul_verde, "dos entornos completos; un interruptor pasa todo de golpe"),
           ("Canario", canario, "5 % → 25 % → 50 % → 100 %, mirando las métricas en cada escalón")]
fig, axs = plt.subplots(2, 2, figsize=(9, 5.4), sharex=True, sharey=True)
for ax, (titulo, fn, nota) in zip(axs.flat, paneles):
    ys = [fn(m) for m in t]
    xs = [m for m, y in zip(t, ys) if y is not None]
    ax.step(xs, [y for y in ys if y is not None], where="post", color=BOLI, lw=2.2) if fn is canario else \
        ax.plot([m if y is not None else None for m, y in zip(t, ys)], [y for y in ys], color=BOLI, lw=2.2)
    if fn is recrear:
        ax.axvspan(20, 26, color=ROJO, alpha=0.18)
        ax.text(23, 50, "✗ sin\nservicio", ha="center", va="center", fontsize=8, color=ROJO)
    if fn is canario:
        for x0, x1 in [(15, 30), (30, 42), (42, 50)]:
            ax.axvspan(x0, x1, color=AMAR, alpha=0.25 if (x0 // 5) % 2 else 0.12)
        ax.text(22, 14, "revisar\nerrores", ha="center", fontsize=7, color=TINTA)
    ax.set_title(titulo, loc="left", fontsize=10, fontweight="bold")
    ax.text(0.5, -0.10, nota, transform=ax.transAxes, fontsize=7.3, ha="center", va="top", wrap=True, color="#444")
    ax.set_ylim(-5, 108); ax.set_xlim(0, 60); ax.grid(alpha=0.25)
    ax.set_yticks([0, 50, 100], ["0 %", "50 %", "100 %"])
    ax.set_xticks([]); ax.set_xlabel("tiempo →", fontsize=7.5, loc="right", labelpad=1)
for ax in axs[:, 0]:
    ax.set_ylabel("usuarios en la\nversión nueva", fontsize=8.5)
fig.suptitle("Cuatro formas de pasar de la versión vieja a la nueva (minutos de ejemplo)", x=0.01, ha="left", fontsize=11)
fig.tight_layout(h_pad=3.0)
fig.savefig("assets/img/cicd_estrategias.png", dpi=130)
print("ok")
