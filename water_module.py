# water_module.py
def recommended_water_l(weight_kg):
    try:
        return round(weight_kg * 0.033, 2)
    except Exception:
        return 0.0

def add_water(current_l, add_l):
    try:
        new = float(current_l) + float(add_l)
        return round(new, 2)
    except Exception:
        return current_l