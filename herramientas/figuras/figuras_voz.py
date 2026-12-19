"""Figura del presupuesto de tiempo de un asistente de voz (teoría 14.19, «Siete proyectos para aprender IA haciendo»).
Valores de ejemplo, no medidos. Ejecutar desde la raíz del repositorio."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

etapas = [("fin de turno\n(silencio)", 300, "#d9d4c4"), ("voz a\ntexto", 150, "#9db8e0"),
          ("modelo:\nprimer token", 450, "#1b4fa0"), ("texto a voz:\nprimer sonido", 150, "#9db8e0"),
          ("red", 100, "#d9d4c4")]
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.facecolor": "#fffdf6", "figure.facecolor": "#fffdf6"})
fig, ax = plt.subplots(figsize=(8.5, 3.0))
x = 0
for nombre, ms, color in etapas:
    ax.barh(1, ms, left=x, color=color, edgecolor="#222", height=0.55)
    ax.text(x + ms / 2, 1, f"{nombre}\n{ms} ms", ha="center", va="center", fontsize=8,
            color="white" if color == "#1b4fa0" else "#222")
    x += ms
ax.barh(0, 200, color="#ffe066", edgecolor="#222", height=0.55)
ax.text(210, 0, "conversación entre personas: unos 200 ms", va="center", fontsize=9)
ax.plot([200, 200], [-0.35, 0.6], color="#c0392b", ls="--", lw=1)
ax.text(x + 15, 1, f"total ≈ {x} ms", va="center", fontsize=10, fontweight="bold")
ax.set_yticks([0, 1], ["personas", "asistente\nde voz"])
ax.set_xlim(0, 1450); ax.set_xlabel("milisegundos desde que dejas de hablar hasta que oyes la respuesta")
ax.set_title("Cada etapa suma: el modelo es la más lenta (valores de ejemplo)", loc="left", fontsize=10)
ax.grid(axis="x", alpha=0.25)
fig.tight_layout(); fig.savefig("assets/img/voz_presupuesto.png", dpi=130)
print("ok", x)
