# gemini_ai.py
import os
import json

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except Exception:
    GENAI_AVAILABLE = False

FALLBACK_DB = {
    "roti":   {"cal": 120, "protein": 3, "carbs": 18, "fats": 2, "fiber": 2},
    "dal":    {"cal": 150, "protein": 9, "carbs": 20, "fats": 3, "fiber": 7},
    "rice":   {"cal": 200, "protein": 4, "carbs": 45, "fats": 1, "fiber": 1},
    "milk":   {"cal": 120, "protein": 8, "carbs": 12, "fats": 4, "fiber": 0},
    "egg":    {"cal": 78,  "protein": 6, "carbs": 1,  "fats": 5, "fiber": 0},
    "banana": {"cal": 90,  "protein": 1, "carbs": 23, "fats": 0, "fiber": 3},
    "apple":  {"cal": 95,  "protein": 0, "carbs": 25, "fats": 0, "fiber": 4},
    "chicken": {"cal": 413, "protein": 75, "carbs": 0, "fats": 12, "fiber": 0},
    "paneer": {"cal": 260, "protein": 18, "carbs": 6, "fats": 20, "fiber": 0}
}

def _fallback(meal_text):
    text = meal_text.lower()
    items = []
    total = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0, "fiber": 0}
    for food, v in FALLBACK_DB.items():
        if food in text:
            qty = 1
            try:

                parts = text.split()
                for i, p in enumerate(parts):
                    if p.startswith(food) and i>0:
                        maybe = parts[i-1]
                        if maybe.isdigit():
                            qty = int(maybe)
            except Exception:
                qty = 1
            items.append({
                "item": food,
                "calories": int(v["cal"] * qty),
                "protein": round(v["protein"] * qty, 1),
                "carbs": round(v["carbs"] * qty, 1),
                "fats": round(v["fats"] * qty, 1),
                "fiber": round(v["fiber"] * qty, 1)
            })
            total["calories"] += v["cal"] * qty
            total["protein"] += v["protein"] * qty
            total["carbs"] += v["carbs"] * qty
            total["fats"] += v["fats"] * qty
            total["fiber"] += v["fiber"] * qty

    if not items:
        total = {"calories": 150, "protein": 8, "carbs": 18, "fats": 6, "fiber": 2}
        items = [{"item": meal_text, **total}]

    total = {k: (int(v) if k == "calories" else round(v, 1)) for k, v in total.items()}

    return {
        "meal": meal_text,
        "items": items,
        "total": total,
        "source": "fallback"
    }

def analyze_meal(meal_text):
    api_key = os.getenv("GEMINI_API_KEY")
    if GENAI_AVAILABLE and api_key:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            prompt = f"""
You are a nutrition expert. Analyze the meal below and return STRICT JSON ONLY (no explanation).

MEAL: "{meal_text}"

Return JSON in this exact shape (numbers only):
{{
  "meal": "...",
  "items": [
    {{
      "item": "name",
      "calories": 0,
      "protein": 0,
      "carbs": 0,
      "fats": 0,
      "fiber": 0
    }}
  ],
  "total": {{
    "calories": 0,
    "protein": 0,
    "carbs": 0,
    "fats": 0,
    "fiber": 0
  }}
}}
If you are unsure, estimate reasonably.
"""
            response = model.generate_content(prompt)
            raw = response.text.strip()
            raw = raw.replace("```json", "").replace("```", "").strip()
            data = json.loads(raw)
            total = data.get("total", {})
            normalized_total = {
                "calories": int(total.get("calories", 0)),
                "protein": round(float(total.get("protein", 0)), 1),
                "carbs": round(float(total.get("carbs", 0)), 1),
                "fats": round(float(total.get("fats", 0)), 1),
                "fiber": round(float(total.get("fiber", 0)), 1)
            }
            data["total"] = normalized_total
            return data
        except Exception:
            return _fallback(meal_text)

    return _fallback(meal_text)