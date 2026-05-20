UNIT_TO_GRAMS = {
    "g": 1,
    "gram": 1,
    "grams": 1,
    "kg": 1000,
    "kilogram": 1000,
    "kilograms": 1000,
    "oz": 28.3495,
    "ounce": 28.3495,
    "ounces": 28.3495,
    "lb": 453.592,
    "pound": 453.592,
    "pounds": 453.592,
    "ml": 1,
    "milliliter": 1,
    "milliliters": 1,
    "l": 1000,
    "liter": 1000,
    "liters": 1000,
    "litre": 1000,
    "litres": 1000,
    "cup": 240,
    "cups": 240,
    "tbsp": 15,
    "tablespoon": 15,
    "tablespoons": 15,
    "spoon": 15,
    "spoons": 15,
    "tsp": 5,
    "teaspoon": 5,
    "teaspoons": 5,
    "piece": 100,
    "pieces": 100,
    "serving": 100,
    "servings": 100,
}


def normalize_unit(unit: str | None) -> str:
    if not unit:
        return "grams"
    value = unit.lower().strip()
    if value in {"g", "gram"}:
        return "grams"
    if value in {"kg", "kilogram"}:
        return "kilograms"
    if value in {"l", "liter", "litre"}:
        return "litres"
    if value in {"ml", "milliliter"}:
        return "ml"
    if value in {"tbsp", "tablespoon"}:
        return "tablespoons"
    if value in {"tsp", "teaspoon"}:
        return "teaspoons"
    return value


def quantity_to_grams(quantity: float, unit: str | None) -> tuple[float, str]:
    normalized = normalize_unit(unit)
    factor = UNIT_TO_GRAMS.get(normalized, 100)
    grams = quantity * factor
    assumption = "Nutrition estimates are scaled from a per-100g basis; non-weight units use standard household estimates."
    return round(grams, 2), assumption
