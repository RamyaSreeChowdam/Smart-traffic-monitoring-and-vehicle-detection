def classify_density(total_vehicles, low_max=5, medium_max=15):
    if total_vehicles <= low_max:
        return "Low Traffic"
    if total_vehicles <= medium_max:
        return "Medium Traffic"
    return "High Traffic"


def empty_category_counts():
    return {
        "car": 0,
        "bike": 0,
        "bus": 0,
        "truck": 0,
        "auto_rickshaw": 0,
    }
