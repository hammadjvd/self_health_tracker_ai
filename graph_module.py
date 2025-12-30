# graph_module.py
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np

def draw_calorie_progress(frame, eaten, goal, dark=False, size="medium"):
    for child in frame.winfo_children():
        child.destroy()
    plt.close('all')

    eaten = float(eaten or 0.0)
    goal = max(float(goal or 1.0), 1.0)
    progress = min(eaten / goal, 1.0)

    if size == "small":
        fig_size = 2.6
    elif size == "large":
        fig_size = 4.0
    else:
        fig_size = 3.2  # medium

    inner_bg = "#111111" if dark else "#ffffff"
    bg_ring_color = "#3a3a3a" if dark else "#EDEDED"
    text_color = "#F3F3F3" if dark else "#222222"

    fig = plt.figure(figsize=(fig_size, fig_size), dpi=100)
    ax = fig.add_subplot(111, polar=True)
    ax.set_theta_direction(-1)
    ax.set_theta_offset(np.pi / 2)
    ax.set_ylim(0, 10)

    # background ring
    ax.barh(5, 2 * np.pi, left=0, height=1.6, color=bg_ring_color, edgecolor="none")

    steps = 120
    top_steps = max(1, int(steps * progress))
    cmap = plt.get_cmap("plasma")
    theta_step = 2 * np.pi / steps
    for i in range(top_steps):
        ax.barh(5, theta_step, left=i * theta_step, height=1.6,
               color=cmap(i / steps), edgecolor="none")

    ax.text(0, 0, f"{int(eaten)} kcal\nof {int(goal)}", ha="center", va="center",
            fontsize=14, weight="bold", color=text_color)

    ax.set_axis_off()
    fig.patch.set_facecolor(inner_bg)

    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    w = canvas.get_tk_widget()
    w.pack(fill="both", expand=True)