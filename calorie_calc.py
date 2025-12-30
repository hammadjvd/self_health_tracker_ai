# calorie_calc.py
def calculate_bmr(weight, height, age, gender):
    gender = (gender or "").lower()
    if gender.startswith("m"):
        return 10 * weight + 6.25 * height - 5 * age + 5
    else:
        return 10 * weight + 6.25 * height - 5 * age - 161

def activity_factor(level):
    factors = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "high": 1.725
    }
    return factors.get(level.lower(), 1.2)

def adjust_goal_calories(maintenance, goal):
    g = (goal or "").lower()
    if g == "lose":
        return max(1200, maintenance - 400)
    elif g == "gain":
        return maintenance + 400
    return maintenance

def calculate_macros(weight, calories):
    protein_g = round(1.8 * (weight or 60), 1)
    fats_g = round(0.9 * (weight or 60), 1)
    protein_cal = protein_g * 4
    fats_cal = fats_g * 9
    carbs_cal = max(0, calories - (protein_cal + fats_cal))
    carbs_g = round(max(0, carbs_cal / 4.0), 1)
    fiber_g = round(14 * (calories / 1000.0), 1)
    return {
        "protein_g": protein_g,
        "fats_g": fats_g,
        "carbs_g": carbs_g,
        "fiber_g": fiber_g
    }

def calculate_bmi(weight, height_cm):
    try:
        h = height_cm / 100.0
        if h <= 0:
            return None
        return round(weight / (h * h), 2)
    except Exception:
        return None

def bmi_status(bmi):
    if bmi is None:
        return "N/A"
    if bmi < 18.5:
        return "Underweight"
    elif bmi < 25:
        return "Normal"
    elif bmi < 30:
        return "Overweight"
    else:
        return "Obese"

def compute_all(weight, height, age, gender, activity, goal):
    bmr = calculate_bmr(weight, height, age, gender)
    act = activity_factor(activity)
    maintenance = round(bmr * act, 1)
    final_goal = adjust_goal_calories(maintenance, goal)
    macros = calculate_macros(weight, final_goal)
    bmi = calculate_bmi(weight, height)
    status = bmi_status(bmi)
    return {
        "bmr": bmr,
        "maintenance": maintenance,
        "goal_calories": final_goal,
        "macros": macros,
        "bmi": bmi,
        "bmi_status": status
    }