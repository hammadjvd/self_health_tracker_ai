# main.py
import json
import os
import datetime
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox, Canvas, LEFT, RIGHT, BOTH, Y, X, Listbox, END, FLAT

try:
    from calorie_calc import (
        calculate_bmr, activity_factor, adjust_goal_calories,
        calculate_macros, calculate_bmi, bmi_status
    )
    from gemini_ai import analyze_meal
    from water_module import add_water
except ImportError:
    # Fallback functions if modules don't exist
    def calculate_bmr(weight, height, age, gender):
        return 1600


    def activity_factor(level):
        return 1.2


    def adjust_goal_calories(maintenance, goal):
        return 2000


    def calculate_macros(weight, calories):
        return {"protein_g": 50, "carbs_g": 200, "fats_g": 65, "fiber_g": 25}


    def calculate_bmi(weight, height):
        return 22.0


    def bmi_status(bmi):
        return "Normal"


    def analyze_meal(meal):
        return {"total": {"calories": 300, "protein": 15, "carbs": 40, "fats": 8, "fiber": 5}}


    def add_water(current, add):
        return current + add

DATA_FILE = "daily_data.json"


# -----------------Progress Ring -----------------
class ProgressRing:
    def __init__(self, canvas, x, y, radius=80, thickness=12,
                 progress_color="#4CAF50", bg_color="#E0E0E0",
                 text_color="#333333", font_size=20):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.radius = radius
        self.thickness = thickness
        self.progress_color = progress_color
        self.bg_color = bg_color
        self.text_color = text_color
        self.font_size = font_size

        # Create background circle
        self.bg_circle = self.canvas.create_oval(
            x - radius, y - radius,
            x + radius, y + radius,
            outline=bg_color, width=thickness, fill=""
        )

        # Create progress arc
        self.progress_arc = self.canvas.create_arc(
            x - radius, y - radius,
            x + radius, y + radius,
            start=90, extent=0,
            outline=progress_color, width=thickness, style="arc", fill=""
        )

        # Create percentage text
        self.text_id = self.canvas.create_text(
            x, y, text="0%", fill=text_color,
            font=("Segoe UI", font_size, "bold")
        )

        # Create calories text
        self.calories_text = self.canvas.create_text(
            x, y + 30, text="0/0 kcal", fill=text_color,
            font=("Segoe UI", 10)
        )

    def update_progress(self, current, total, calories_text=""):
        if total == 0:
            percentage = 0
        else:
            percentage = min(100, int((current / total) * 100))

        # Update progress arc
        extent = -360 * (percentage / 100)
        self.canvas.itemconfig(self.progress_arc, extent=extent)

        # Update text
        self.canvas.itemconfig(self.text_id, text=f"{percentage}%")
        if calories_text:
            self.canvas.itemconfig(self.calories_text, text=calories_text)

    def set_colors(self, progress_color=None, bg_color=None, text_color=None):
        if progress_color:
            self.progress_color = progress_color
            self.canvas.itemconfig(self.progress_arc, outline=progress_color)
        if bg_color:
            self.bg_color = bg_color
            self.canvas.itemconfig(self.bg_circle, outline=bg_color)
        if text_color:
            self.text_color = text_color
            self.canvas.itemconfig(self.text_id, fill=text_color)
            self.canvas.itemconfig(self.calories_text, fill=text_color)


def draw_calorie_progress(frame, eaten, goal, dark=False, size="medium"):
    """Create a professional progress ring"""
    for widget in frame.winfo_children():
        widget.destroy()

    # Create canvas for the progress ring
    canvas = Canvas(frame, width=220, height=220, highlightthickness=0)
    canvas.pack(expand=True, fill=BOTH)

    # Set colors based on theme
    if dark:
        progress_color = "#4CAF50"  # Green
        bg_color = "#333333"  # Dark gray
        text_color = "#ffffff"  # White
    else:
        progress_color = "#4CAF50"  # Green
        bg_color = "#E0E0E0"  # Light gray
        text_color = "#333333"  # Dark gray

    # Create progress ring
    ring = ProgressRing(
        canvas, 110, 110, radius=70, thickness=14,
        progress_color=progress_color, bg_color=bg_color, text_color=text_color
    )

    # Calculate percentage and update
    percentage = int((eaten / goal) * 100) if goal > 0 else 0
    calories_text = f"{int(eaten)}/{int(goal)} kcal"
    ring.update_progress(eaten, goal, calories_text)

    return ring


# ----------------- Data helpers -----------------
def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({
                "date": "",
                "weight": None,
                "calories_eaten": 0,
                "water_intake_l": 0,
                "meals": [],
                "goal_calories": 2000,
                "protein_eaten": 0,
                "carbs_eaten": 0,
                "fats_eaten": 0,
                "fiber_eaten": 0,
                "goal_protein_g": 50,
                "goal_carbs_g": 200,
                "goal_fats_g": 65,
                "goal_fiber_g": 25,
                "goal_water_l": 2.5
            }, f, indent=2)
    with open(DATA_FILE, "r") as f:
        data = json.load(f)
    defaults = {
        "weight": None,
        "calories_eaten": 0,
        "water_intake_l": 0,
        "meals": [],
        "goal_calories": 2000,
        "protein_eaten": 0,
        "carbs_eaten": 0,
        "fats_eaten": 0,
        "fiber_eaten": 0,
        "goal_protein_g": 50,
        "goal_carbs_g": 200,
        "goal_fats_g": 65,
        "goal_fiber_g": 25,
        "goal_water_l": 2.5
    }
    for k, v in defaults.items():
        data.setdefault(k, v)
    return data


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


def refine_macros_with_ai(weight, goal_str, daily_cal, base_goals):
    """Optional: refine macro goals using Gemini (safe fallback to base_goals)."""
    try:
        import google.generativeai as genai
    except Exception:
        return base_goals

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return base_goals

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        prompt = f"""
You are a nutrition coach. Return STRICT JSON ONLY like:
{{"goal_protein_g": 0, "goal_carbs_g": 0, "goal_fats_g": 0, "goal_fiber_g": 0, "goal_water_l": 0}}

User:
- Weight: {weight} kg
- Goal: {goal_str}
- Daily Calories: {daily_cal}
"""
        resp = model.generate_content(prompt)
        raw = resp.text.strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        for key in base_goals.keys():
            val = data.get(key)
            if isinstance(val, (int, float)):
                base_goals[key] = float(val)
    except Exception:
        pass

    return base_goals


def compute_all(weight, height_cm, age, gender, activity_level, goal_str):
    """Compute BMR, maintenance calories, adjusted goal calories, macros and BMI."""
    try:
        bmr = calculate_bmr(weight or 0, height_cm or 0, age or 0, gender or "male")
    except Exception:
        bmr = 0.0
    act_factor = activity_factor(activity_level or "sedentary")
    maintenance = round(bmr * act_factor, 1)
    goal_calories = adjust_goal_calories(maintenance, goal_str or "Maintain")
    macros = calculate_macros(weight or 60, goal_calories)
    bmi = calculate_bmi(weight or 0, height_cm or 0)
    status = bmi_status(bmi)
    return {
        "bmr": bmr,
        "maintenance": maintenance,
        "goal_calories": goal_calories,
        "macros": macros,
        "bmi": bmi,
        "bmi_status": status
    }


# ----------------- Enhanced UI Widgets -----------------
class ModernCard(tb.Frame):
    """A modern card widget with rounded corners effect and shadow"""

    def __init__(self, master, title="", padding=20, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(padding=padding, relief=FLAT)

        if title:
            self.title_label = tb.Label(
                self,
                text=title,
                font=("Segoe UI", 12, "bold"),
                bootstyle="primary"
            )
            self.title_label.pack(anchor="w", pady=(0, 15))


class PlaceholderEntry(tb.Entry):
    """Entry widget with placeholder text"""

    def __init__(self, master=None, placeholder="", color="grey", font=None, **kwargs):
        super().__init__(master, **kwargs)
        self.placeholder = placeholder
        self.placeholder_color = color
        self.default_fg = self.cget("foreground") or "#222222"
        if font:
            try:
                self.configure(font=font)
            except Exception:
                pass
        self._has_placeholder = False
        self.bind("<FocusIn>", self._clear_placeholder)
        self.bind("<FocusOut>", self._show_placeholder)
        self._show_placeholder()

    def _show_placeholder(self, event=None):
        if not self.get():
            self._has_placeholder = True
            self.delete(0, "end")
            self.insert(0, self.placeholder)
            try:
                self.configure(foreground=self.placeholder_color)
            except Exception:
                pass

    def _clear_placeholder(self, event=None):
        if self._has_placeholder:
            self._has_placeholder = False
            self.delete(0, "end")
            try:
                self.configure(foreground=self.default_fg)
            except Exception:
                pass


class MacroProgressCard(ModernCard):
    """Custom card for displaying macro progress with icon and bar"""

    def __init__(self, master, title, icon="", color="primary", **kwargs):
        super().__init__(master, title="", padding=16, **kwargs)

        # Header with icon and title
        header_frame = tb.Frame(self)
        header_frame.pack(fill=X, pady=(0, 10))

        if icon:
            icon_label = tb.Label(header_frame, text=icon, font=("Segoe UI", 14))
            icon_label.pack(side=LEFT, padx=(0, 8))

        self.title_label = tb.Label(
            header_frame,
            text=title,
            font=("Segoe UI", 11, "bold"),
            bootstyle="primary"
        )
        self.title_label.pack(side=LEFT)

        # Progress bar
        self.progress = tb.Progressbar(
            self,
            bootstyle=f"{color}-striped",
            length=300
        )
        self.progress.pack(fill=X, pady=(0, 8))

        # Stats label
        self.stats_label = tb.Label(
            self,
            text="0 / 0 g • 0%",
            font=("Segoe UI", 10),
            bootstyle="secondary"
        )
        self.stats_label.pack(anchor="w")

    def update_progress(self, current, goal):
        """Update the progress bar and label"""
        self.progress.configure(maximum=max(goal, 1))
        self.progress['value'] = min(current, goal)
        percentage = int((current / max(goal, 1)) * 100)
        self.stats_label.configure(
            text=f"{round(current, 1)} / {round(goal, 1)} g • {percentage}%"
        )


# ----------------- Main App -----------------
class HealthApp:
    def __init__(self, root: tb.Window):
        self.root = root
        self.root.title("Self Health Tracker — AI Powered")
        self.style = tb.Style(theme="flatly")
        self.root.minsize(1200, 800)

        # State
        self.dark_mode = False
        self.data = load_data()
        today = datetime.date.today().isoformat()
        if self.data.get("date") != today:
            self.reset_day()
        else:
            defaults = {
                "protein_eaten": 0, "carbs_eaten": 0, "fats_eaten": 0, "fiber_eaten": 0,
                "goal_protein_g": 50, "goal_carbs_g": 200, "goal_fats_g": 65, "goal_fiber_g": 25,
                "goal_water_l": 2.5
            }
            updated = False
            for k, v in defaults.items():
                if k not in self.data:
                    self.data[k] = v
                    updated = True
            if updated:
                save_data(self.data)

        self.progress_ring = None

        # Build UI
        self.build_ui()
        self.update_ui()

    def build_ui(self):
        # ========== HEADER ==========
        header = tb.Frame(self.root, bootstyle="dark")
        header.pack(fill=X)

        header_content = tb.Frame(header, bootstyle="dark")
        header_content.pack(fill=X, padx=25, pady=18)

        title_frame = tb.Frame(header_content, bootstyle="dark")
        title_frame.pack(side=LEFT)

        icon_label = tb.Label(
            title_frame,
            text="💪",
            font=("Segoe UI", 26),
            bootstyle="inverse-dark"
        )
        icon_label.pack(side=LEFT, padx=(0, 15))

        title_label = tb.Label(
            title_frame,
            text="Self Health Tracker",
            font=("Segoe UI", 22, "bold"),
            bootstyle="inverse-dark"
        )
        title_label.pack(side=LEFT)

        subtitle = tb.Label(
            title_frame,
            text="AI-Powered Nutrition & Fitness",
            font=("Segoe UI", 11),
            bootstyle="inverse-dark"
        )
        subtitle.pack(side=LEFT, padx=(15, 0))

        # Theme toggle
        self.toggle_btn = tb.Button(
            header_content,
            text="🌙 Dark Mode",
            bootstyle="outline-light",
            command=self.toggle_dark
        )
        self.toggle_btn.pack(side=RIGHT)

        main_container = tb.Frame(self.root)
        main_container.pack(fill=BOTH, expand=True, padx=25, pady=20)

        left_panel = ModernCard(main_container, title="", padding=20)
        left_panel.pack(side=LEFT, fill=Y, padx=(0, 20))

        profile_title = tb.Label(
            left_panel,
            text="⚙️ Profile Settings",
            font=("Segoe UI", 14, "bold"),
            bootstyle="primary"
        )
        profile_title.pack(anchor="w", pady=(0, 20))

        font_entry = ("Segoe UI", 11)

        tb.Label(left_panel, text="Weight (kg)", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                          pady=(8, 4))
        self.entry_weight = PlaceholderEntry(left_panel, placeholder="Enter weight", font=font_entry)
        self.entry_weight.pack(fill=X, pady=(0, 12))

        tb.Label(left_panel, text="Height (cm)", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                          pady=(0, 4))
        self.entry_height = PlaceholderEntry(left_panel, placeholder="Enter height", font=font_entry)
        self.entry_height.pack(fill=X, pady=(0, 12))

        tb.Label(left_panel, text="Age", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                  pady=(0, 4))
        self.entry_age = PlaceholderEntry(left_panel, placeholder="Enter age", font=font_entry)
        self.entry_age.pack(fill=X, pady=(0, 12))

        tb.Label(left_panel, text="Gender", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                     pady=(8, 4))
        self.combo_gender = tb.Combobox(left_panel, values=["Male", "Female"], font=font_entry)
        self.combo_gender.pack(fill=X, pady=(0, 12))
        self.combo_gender.set("Male")

        tb.Label(left_panel, text="Activity Level", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                             pady=(0,
                                                                                                                   4))
        self.combo_activity = tb.Combobox(left_panel, values=["Sedentary", "Light", "Moderate", "High"],
                                          font=font_entry)
        self.combo_activity.pack(fill=X, pady=(0, 12))
        self.combo_activity.set("Sedentary")

        tb.Label(left_panel, text="Goal", font=("Segoe UI", 10, "bold"), bootstyle="primary").pack(anchor="w",
                                                                                                   pady=(0, 4))
        self.combo_goal = tb.Combobox(left_panel, values=["Maintain", "Lose", "Gain"], font=font_entry)
        self.combo_goal.pack(fill=X, pady=(0, 20))
        self.combo_goal.set("Maintain")

        tb.Button(left_panel, text="✨ Calculate Goals", bootstyle="success", command=self.calculate).pack(fill=X,
                                                                                                          pady=(8, 8))
        tb.Button(left_panel, text="🔄 Reset Day", bootstyle="outline", command=self.reset_day).pack(fill=X,
                                                                                                    pady=(0, 15))

        # Meal history toggle
        self.history_shown = False
        self.meal_history_btn = tb.Button(left_panel, text="📜 Meal History", bootstyle="info-outline",
                                          command=self.toggle_history)
        self.meal_history_btn.pack(fill=X)
        self.history_frame = tb.Frame(left_panel)

        # ========== RIGHT CONTENT AREA ==========
        right_panel = tb.Frame(main_container)
        right_panel.pack(side=LEFT, fill=BOTH, expand=True)

        # Scrollable canvas
        self.canvas = Canvas(right_panel, highlightthickness=0)
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)

        scrollbar = tb.Scrollbar(right_panel, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        content_frame = tb.Frame(self.canvas)
        self.canvas_window_id = self.canvas.create_window((0, 0), window=content_frame, anchor="nw")

        def _update_scrollregion(event=None):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        content_frame.bind("<Configure>", _update_scrollregion)

        def _on_canvas_configure(event):
            self.canvas.itemconfig(self.canvas_window_id, width=event.width)

        self.canvas.bind("<Configure>", _on_canvas_configure)

        # ========== CALORIE PROGRESS CARD ==========
        calorie_card = ModernCard(content_frame, title="🎯 Daily Calorie Progress", padding=25)
        calorie_card.pack(fill=X, pady=(0, 20))

        cal_content = tb.Frame(calorie_card)
        cal_content.pack(fill=X)

        self.calorie_ring_frame = tb.Frame(cal_content, width=220, height=220)
        self.calorie_ring_frame.pack(side=LEFT, padx=(0, 30))
        self.calorie_ring_frame.pack_propagate(False)

        stats_frame = tb.Frame(cal_content)
        stats_frame.pack(side=LEFT, fill=BOTH, expand=True)

        self.cal_eaten_label = tb.Label(stats_frame, text="0 kcal", font=("Segoe UI", 32, "bold"), bootstyle="primary")
        self.cal_eaten_label.pack(anchor="w", pady=(20, 6))

        tb.Label(stats_frame, text="Calories Consumed", font=("Segoe UI", 12), bootstyle="secondary").pack(anchor="w",
                                                                                                           pady=(0, 25))

        self.cal_left_label = tb.Label(stats_frame, text="1728 kcal remaining", font=("Segoe UI", 18),
                                       bootstyle="success")
        self.cal_left_label.pack(anchor="w", pady=(0, 8))

        self.cal_goal_label = tb.Label(stats_frame, text="Goal: 2000 kcal", font=("Segoe UI", 13),
                                       bootstyle="secondary")
        self.cal_goal_label.pack(anchor="w")

        # ========== MEAL INPUT CARD ==========
        meal_card = ModernCard(content_frame, title="🍽️ Log Your Meal", padding=20)
        meal_card.pack(fill=X, pady=(0, 20))

        meal_input_frame = tb.Frame(meal_card)
        meal_input_frame.pack(fill=X)

        self.meal_entry = PlaceholderEntry(meal_input_frame, placeholder="e.g., 2 rotis and dal, 1 banana",
                                           font=("Segoe UI", 11))
        self.meal_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 12))

        tb.Button(meal_input_frame, text="🤖 Analyze & Add", bootstyle="primary", command=self.add_meal_ai).pack(
            side=LEFT)

        # ========== MACROS & WATER GRID ==========
        grid_container = tb.Frame(content_frame)
        grid_container.pack(fill=X, pady=(0, 20))

        left_grid = tb.Frame(grid_container)
        left_grid.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 15))

        right_grid = tb.Frame(grid_container)
        right_grid.pack(side=LEFT, fill=BOTH, expand=True)

        macros_title = tb.Label(left_grid, text="📊 Macronutrients", font=("Segoe UI", 14, "bold"), bootstyle="primary")
        macros_title.pack(anchor="w", pady=(0, 15))

        macros_subgrid = tb.Frame(left_grid)
        macros_subgrid.pack(fill=BOTH, expand=True)

        # Row 1
        row1 = tb.Frame(macros_subgrid)
        row1.pack(fill=X, pady=(0, 12))

        self.protein_card = MacroProgressCard(row1, title="Protein", icon="🥩", color="info")
        self.protein_card.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        self.carbs_card = MacroProgressCard(row1, title="Carbohydrates", icon="🍞", color="warning")
        self.carbs_card.pack(side=LEFT, fill=BOTH, expand=True)

        # Row 2
        row2 = tb.Frame(macros_subgrid)
        row2.pack(fill=X)

        self.fats_card = MacroProgressCard(row2, title="Fats", icon="🧈", color="danger")
        self.fats_card.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        self.fiber_card = MacroProgressCard(row2, title="Fiber", icon="🌾", color="success")
        self.fiber_card.pack(side=LEFT, fill=BOTH, expand=True)

        # ========== WATER TRACKING CARD ==========
        water_card = ModernCard(right_grid, title="💧 Water Intake", padding=20)
        water_card.pack(fill=BOTH, expand=True)

        water_stats = tb.Frame(water_card)
        water_stats.pack(fill=X, pady=(0, 20))

        self.water_amount_label = tb.Label(water_stats, text="0.0 L", font=("Segoe UI", 28, "bold"), bootstyle="info")
        self.water_amount_label.pack(side=LEFT, padx=(0, 20))

        water_target_frame = tb.Frame(water_stats)
        water_target_frame.pack(side=LEFT)

        tb.Label(water_target_frame, text="Today's intake", font=("Segoe UI", 11), bootstyle="secondary").pack(
            anchor="w")
        self.water_target_label = tb.Label(water_target_frame, text="Target: 2.5 L", font=("Segoe UI", 12),
                                           bootstyle="secondary")
        self.water_target_label.pack(anchor="w")

        # Progress bar
        self.water_progress = tb.Progressbar(water_card, bootstyle="info-striped")
        self.water_progress.pack(fill=X, pady=(0, 20))

        water_input_frame = tb.Frame(water_card)
        water_input_frame.pack(fill=X)

        self.water_entry = PlaceholderEntry(water_input_frame, placeholder="Enter liters (e.g., 0.25)",
                                            font=("Segoe UI", 11))
        self.water_entry.pack(side=LEFT, fill=X, expand=True, padx=(0, 12))

        tb.Button(water_input_frame, text="💧 Add Water", bootstyle="info", command=self.add_water_action).pack(
            side=LEFT)

        # ========== SUMMARY CARDS ==========
        summary_title = tb.Label(content_frame, text="📈 Daily Summary", font=("Segoe UI", 16, "bold"),
                                 bootstyle="primary")
        summary_title.pack(anchor="w", pady=(10, 15))

        summary_container = tb.Frame(content_frame)
        summary_container.pack(fill=BOTH, expand=True, pady=(0, 20))

        self.card1 = ModernCard(summary_container, title="Profile & Goals", padding=18)
        self.card1.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        self.card1_text = tb.Label(self.card1, text="Calculate your profile first", justify=LEFT, font=("Segoe UI", 10),
                                   bootstyle="secondary")
        self.card1_text.pack(fill=BOTH, expand=True)

        self.card2 = ModernCard(summary_container, title="Macro Goals", padding=18)
        self.card2.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 12))

        self.card2_text = tb.Label(self.card2, text="Set your goals", justify=LEFT, font=("Segoe UI", 10),
                                   bootstyle="secondary")
        self.card2_text.pack(fill=BOTH, expand=True)

        self.card3 = ModernCard(summary_container, title="Today's Intake", padding=18)
        self.card3.pack(side=LEFT, fill=BOTH, expand=True)

        self.card3_text = tb.Label(self.card3, text="Start logging meals", justify=LEFT, font=("Segoe UI", 10),
                                   bootstyle="secondary")
        self.card3_text.pack(fill=BOTH, expand=True)

    def toggle_dark(self):
        self.dark_mode = not self.dark_mode
        if self.dark_mode:
            self.style.theme_use("superhero")  # Pure dark theme
            self.toggle_btn.configure(text="☀️ Light Mode")
        else:
            self.style.theme_use("flatly")
            self.toggle_btn.configure(text="🌙 Dark Mode")

        self.update_ui()

    def reset_day(self):
        today = datetime.date.today().isoformat()
        self.data = {
            "date": today, "weight": None, "calories_eaten": 0, "water_intake_l": 0, "meals": [],
            "goal_calories": 2000, "protein_eaten": 0, "carbs_eaten": 0, "fats_eaten": 0, "fiber_eaten": 0,
            "goal_protein_g": 50, "goal_carbs_g": 200, "goal_fats_g": 65, "goal_fiber_g": 25, "goal_water_l": 2.5
        }
        save_data(self.data)
        self.update_ui()

    def calculate(self):
        try:
            wt_txt = self.entry_weight.get().strip()
            ht_txt = self.entry_height.get().strip()
            age_txt = self.entry_age.get().strip()
            weight = float(wt_txt) if wt_txt and wt_txt != self.entry_weight.placeholder else 0.0
            height = float(ht_txt) if ht_txt and ht_txt != self.entry_height.placeholder else 0.0
            age = int(age_txt) if age_txt and age_txt != self.entry_age.placeholder else 0
        except Exception:
            #Error popup for invalid input
            messagebox.showerror("Invalid Input", "Please enter valid numeric values for weight, height, and age.")
            return

        gender = self.combo_gender.get()
        activity = self.combo_activity.get()
        goal = self.combo_goal.get()

        allvals = compute_all(weight, height, age, gender, activity, goal)

        base_goals = {
            "goal_protein_g": allvals["macros"]["protein_g"],
            "goal_carbs_g": allvals["macros"]["carbs_g"],
            "goal_fats_g": allvals["macros"]["fats_g"],
            "goal_fiber_g": allvals["macros"]["fiber_g"],
            "goal_water_l": round((weight or 60) * 0.033, 1)
        }

        try:
            refined = refine_macros_with_ai(weight, goal, allvals["goal_calories"], base_goals)
        except Exception:
            refined = base_goals

        self.data["weight"] = weight if weight > 0 else None
        self.data["goal_calories"] = allvals["goal_calories"]
        self.data.update(refined)
        save_data(self.data)

        profile_text = (
            f"BMR: {int(round(allvals['bmr']))} kcal/day\n"
            f"Maintenance: {int(round(allvals['maintenance']))} kcal/day\n"
            f"Goal: {int(round(allvals['goal_calories']))} kcal/day\n"
            f"BMI: {allvals['bmi'] if allvals['bmi'] else 'N/A'} — {allvals['bmi_status']}"
        )

        macro_text = (
            f"Protein: {round(self.data.get('goal_protein_g', 0), 1)} g\n"
            f"Carbs: {round(self.data.get('goal_carbs_g', 0), 1)} g\n"
            f"Fats: {round(self.data.get('goal_fats_g', 0), 1)} g\n"
            f"Fiber: {round(self.data.get('goal_fiber_g', 0), 1)} g\n"
            f"Water: {round(self.data.get('goal_water_l', 0), 1)} L"
        )

        self.card1_text.configure(text=profile_text)
        self.card2_text.configure(text=macro_text)
        self.update_ui()

    def _extract_totals(self, result):
        totals = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0, "fiber": 0}
        if not isinstance(result, dict):
            return totals
        total = result.get("total") if isinstance(result.get("total"), dict) else {}

        def get_any(keys):
            for k in keys:
                v = total.get(k)
                if isinstance(v, (int, float)):
                    return float(v)
            return 0.0

        totals["calories"] = get_any(["calories", "cal"]) or 0.0
        totals["protein"] = get_any(["protein"]) or 0.0
        totals["carbs"] = get_any(["carbs"]) or 0.0
        totals["fats"] = get_any(["fats"]) or 0.0
        totals["fiber"] = get_any(["fiber"]) or 0.0
        return totals

    def add_meal_ai(self):
        meal = self.meal_entry.get().strip()
        if not meal or meal == self.meal_entry.placeholder:
            #Warning popup for empty meal
            messagebox.showwarning("Empty Meal", "Please enter a meal description to analyze.")
            return
        result = analyze_meal(meal)
        totals = self._extract_totals(result)
        calories = totals["calories"] or 0
        self.data["meals"].append({"text": meal, "calories": calories})
        self.data["calories_eaten"] += calories
        self.data["protein_eaten"] += totals["protein"]
        self.data["carbs_eaten"] += totals["carbs"]
        self.data["fats_eaten"] += totals["fats"]
        self.data["fiber_eaten"] += totals["fiber"]
        save_data(self.data)
        self.meal_entry.delete(0, "end")
        self.update_ui()

    def add_water_action(self):
        try:
            add_l_text = self.water_entry.get().strip()
            add_l = float(add_l_text) if add_l_text and add_l_text != self.water_entry.placeholder else 0.0
        except Exception:
            #Error popup for invalid water input
            messagebox.showerror("Invalid Input", "Please enter a valid number for liters (e.g., 0.25, 0.5, 1.0)")
            return
        self.data["water_intake_l"] = add_water(self.data["water_intake_l"], add_l)
        save_data(self.data)
        self.water_entry.delete(0, "end")
        self.update_ui()

    def update_ui(self):
        eaten = self.data.get("calories_eaten", 0)
        goal = self.data.get("goal_calories", 2000)

        #progress ring
        self.progress_ring = draw_calorie_progress(self.calorie_ring_frame, eaten, goal, dark=self.dark_mode)

        left = max(goal - eaten, 0)
        self.cal_eaten_label.config(text=f"{round(eaten, 1)} kcal")
        self.cal_left_label.config(text=f"{round(left, 1)} kcal remaining")
        self.cal_goal_label.config(text=f"Goal: {round(goal, 1)} kcal")

        #Water
        water = self.data.get("water_intake_l", 0)
        water_goal = self.data.get("goal_water_l", 2.5)
        self.water_amount_label.config(text=f"{round(water, 2)} L")
        self.water_target_label.config(text=f"Target: {water_goal} L")
        self.water_progress.configure(maximum=water_goal if water_goal > 0 else 1)
        self.water_progress['value'] = min(water, water_goal)

        #Macros
        prot_e = self.data.get("protein_eaten", 0)
        carb_e = self.data.get("carbs_eaten", 0)
        fat_e = self.data.get("fats_eaten", 0)
        fib_e = self.data.get("fiber_eaten", 0)

        prot_g = self.data.get("goal_protein_g", 50) or 50
        carb_g = self.data.get("goal_carbs_g", 200) or 200
        fat_g = self.data.get("goal_fats_g", 65) or 65
        fib_g = self.data.get("goal_fiber_g", 25) or 25

        self.protein_card.update_progress(prot_e, prot_g)
        self.carbs_card.update_progress(carb_e, carb_g)
        self.fats_card.update_progress(fat_e, fat_g)
        self.fiber_card.update_progress(fib_e, fib_g)

        #intake summary card
        intake_text = (
            f"Protein: {round(prot_e, 1)} / {round(prot_g, 1)} g\n"
            f"Carbs: {round(carb_e, 1)} / {round(carb_g, 1)} g\n"
            f"Fats: {round(fat_e, 1)} / {round(fat_g, 1)} g\n"
            f"Fiber: {round(fib_e, 1)} / {round(fib_g, 1)} g\n"
            f"Water: {round(water, 2)} / {round(water_goal, 1)} L\n"
            f"Calories: {round(eaten, 1)} / {round(goal, 1)} kcal"
        )
        self.card3_text.configure(text=intake_text)

    def toggle_history(self):
        if self.history_shown:
            self.history_frame.pack_forget()
            self.history_shown = False
            self.meal_history_btn.configure(text="📜 Meal History")
        else:
            self.history_frame.pack(fill=X, pady=(15, 0))
            for child in self.history_frame.winfo_children():
                child.destroy()

            tb.Label(self.history_frame, text="Recent Meals", font=("Segoe UI", 12, "bold"), bootstyle="primary").pack(
                anchor="w", pady=(8, 8))

            listbox_frame = tb.Frame(self.history_frame)
            listbox_frame.pack(fill=X, padx=2, pady=2)

            listbox = Listbox(listbox_frame, font=("Segoe UI", 10), relief=FLAT)
            listbox.pack(fill=X, padx=4, pady=4)
            listbox.configure(height=6)

            for m in reversed(self.data.get("meals", [])):
                text = f"• {m.get('text', '')} — {round(m.get('calories', 0), 1)} kcal"
                listbox.insert(END, text)

            self.history_shown = True
            self.meal_history_btn.configure(text="❎ Close History")

if __name__ == "__main__":
    app = tb.Window(themename="flatly")
    HealthApp(app)
    app.mainloop()