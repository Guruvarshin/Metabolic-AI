from app.services.huggingface import heuristic_food_parse, normalize_food_extraction


def test_food_parse_extracts_meal_and_time_without_turning_time_into_quantity():
    parsed = heuristic_food_parse("kambankool at 8am for breakfast")

    assert parsed["food_name"] == "kambankool"
    assert parsed["quantity"] == 1
    assert parsed["unit"] == "serving"
    assert parsed["meal_type"] == "breakfast"
    assert parsed["time_eaten"] == "08:00"


def test_food_parse_extracts_quantity_unit_meal_and_time():
    parsed = heuristic_food_parse("2 cups kambankool for dinner at 8:30 pm")

    assert parsed["food_name"] == "kambankool"
    assert parsed["quantity"] == 2
    assert parsed["unit"] == "cups"
    assert parsed["meal_type"] == "dinner"
    assert parsed["time_eaten"] == "20:30"


def test_model_output_is_normalized_with_raw_context():
    normalized = normalize_food_extraction(
        "150g dosa for breakfast at 9am",
        {"food_name": "dosa", "quantity": "150", "unit": "grams", "confidence": "0.9"},
    )

    assert normalized["food_name"] == "dosa"
    assert normalized["quantity"] == 150
    assert normalized["meal_type"] == "breakfast"
    assert normalized["time_eaten"] == "09:00"

