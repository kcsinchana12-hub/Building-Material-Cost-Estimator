"""
Build Smart - core estimation logic (no UI code here).

All quantities use common Indian thumb-rule estimates per sq ft of built-up
area. They are APPROXIMATE and meant for preliminary planning only.
"""
import pandas as pd

MATERIALS = ["Cement", "Sand", "Bricks", "Steel", "Aggregate"]

UNITS = {
    "Cement": "bags (50 kg)",
    "Sand": "cft",
    "Bricks": "nos",
    "Steel": "kg",
    "Aggregate": "cft",
}

# Thumb-rule quantity per sq ft of built-up area
RATE_PER_SQFT = {
    "Cement": 0.40,
    "Sand": 1.20,
    "Bricks": 8.0,
    "Steel": 4.0,
    "Aggregate": 1.35,
}

# Default market prices in INR per unit (user can edit these in the app)
DEFAULT_PRICES = {
    "Cement": 400.0,
    "Sand": 55.0,
    "Bricks": 9.0,
    "Steel": 65.0,
    "Aggregate": 50.0,
}

# Default wastage percentage per material
DEFAULT_WASTAGE = {
    "Cement": 5.0,
    "Sand": 10.0,
    "Bricks": 7.0,
    "Steel": 3.0,
    "Aggregate": 8.0,
}

STAGES = ["Foundation", "Walls", "Roofing", "Finishing"]

# Share of each material used in each stage (each material sums to 1.0)
STAGE_SPLIT = {
    "Cement":    {"Foundation": 0.25, "Walls": 0.25, "Roofing": 0.30, "Finishing": 0.20},
    "Sand":      {"Foundation": 0.20, "Walls": 0.30, "Roofing": 0.20, "Finishing": 0.30},
    "Bricks":    {"Foundation": 0.10, "Walls": 0.85, "Roofing": 0.00, "Finishing": 0.05},
    "Steel":     {"Foundation": 0.30, "Walls": 0.10, "Roofing": 0.55, "Finishing": 0.05},
    "Aggregate": {"Foundation": 0.35, "Walls": 0.05, "Roofing": 0.55, "Finishing": 0.05},
}

# Predefined building configurations (length x width in ft, floors)
PRESETS = {
    "1BHK": {"length": 30.0, "width": 20.0, "floors": 1},   # 600 sq ft
    "2BHK": {"length": 40.0, "width": 25.0, "floors": 1},   # 1000 sq ft
    "3BHK": {"length": 50.0, "width": 30.0, "floors": 1},   # 1500 sq ft
}


def built_up_area(length, width, floors):
    return float(length) * float(width) * int(floors)


def base_quantities(area):
    """Net material quantity (without wastage) for a given built-up area."""
    return {m: RATE_PER_SQFT[m] * area for m in MATERIALS}


def material_table(area, prices, wastage):
    """Per-material quantity, wastage and cost table."""
    base = base_quantities(area)
    rows = []
    for m in MATERIALS:
        waste_qty = base[m] * wastage[m] / 100
        total_qty = base[m] + waste_qty
        rows.append({
            "Material": m,
            "Unit": UNITS[m],
            "Base Qty": round(base[m], 1),
            "Wastage %": wastage[m],
            "Wastage Qty": round(waste_qty, 1),
            "Total Qty": round(total_qty, 1),
            "Rate": prices[m],
            "Cost": round(total_qty * prices[m], 2),
            "Wastage Cost": round(waste_qty * prices[m], 2),
        })
    return pd.DataFrame(rows)


def stage_table(materials_df, labour_pct):
    """Stage-wise cost split: material cost + labour/other costs."""
    cost = dict(zip(materials_df["Material"], materials_df["Cost"]))
    rows = []
    for stage in STAGES:
        mat_cost = sum(cost[m] * STAGE_SPLIT[m][stage] for m in MATERIALS)
        labour = mat_cost * labour_pct / 100
        rows.append({
            "Stage": stage,
            "Material Cost": round(mat_cost, 2),
            "Labour & Other": round(labour, 2),
            "Total": round(mat_cost + labour, 2),
        })
    return pd.DataFrame(rows)


def total_cost(area, prices, wastage, labour_pct):
    """Grand total (materials incl. wastage + labour/other)."""
    base = base_quantities(area)
    mat = sum(base[m] * (1 + wastage[m] / 100) * prices[m] for m in MATERIALS)
    return mat * (1 + labour_pct / 100)


def summary(area, materials_df, labour_pct, budget):
    mat_total = float(materials_df["Cost"].sum())
    labour = mat_total * labour_pct / 100
    grand = mat_total + labour
    return {
        "Built-up Area (sq ft)": round(area, 1),
        "Material Cost": round(mat_total, 2),
        "Labour & Other": round(labour, 2),
        "Total Estimated Cost": round(grand, 2),
        "Cost per sq ft": round(grand / area, 2) if area else 0.0,
        "Budget": round(budget, 2),
        "Balance (Budget - Cost)": round(budget - grand, 2),
        "Total Wastage Cost": round(float(materials_df["Wastage Cost"].sum()), 2),
    }


def optimization_scenarios(area, prices, wastage, labour_pct, budget,
                           wastage_cut=50.0, brick_saving=15.0, bulk_discount=5.0):
    """Compare cost-saving strategies against the user's budget."""
    def cost_with(p=None, w=None):
        return total_cost(area, p or prices, w or wastage, labour_pct)

    reduced_w = {m: wastage[m] * (1 - wastage_cut / 100) for m in MATERIALS}
    cheaper_bricks = dict(prices, Bricks=prices["Bricks"] * (1 - brick_saving / 100))
    bulk = {m: prices[m] * (1 - bulk_discount / 100) for m in MATERIALS}
    combo_p = {m: cheaper_bricks[m] * (1 - bulk_discount / 100) for m in MATERIALS}

    current = cost_with()
    scenarios = [
        ("Current plan", current),
        (f"Cut wastage by {wastage_cut:.0f}% (better storage and cutting)", cost_with(w=reduced_w)),
        (f"Alternative bricks (fly-ash/AAC), {brick_saving:.0f}% cheaper", cost_with(p=cheaper_bricks)),
        (f"Bulk purchase discount ({bulk_discount:.0f}%)", cost_with(p=bulk)),
        ("All strategies combined", cost_with(p=combo_p, w=reduced_w)),
    ]
    rows = []
    for name, cost in scenarios:
        rows.append({
            "Strategy": name,
            "Estimated Cost": round(cost, 2),
            "Savings": round(current - cost, 2),
            "Within Budget": "Yes" if cost <= budget else "No",
        })
    return pd.DataFrame(rows)


def advice(area, prices, wastage, labour_pct, budget):
    """Plain-text budget suggestions."""
    current = total_cost(area, prices, wastage, labour_pct)
    tips = []
    if current <= budget:
        tips.append(f"Your estimate is within budget with Rs. {budget - current:,.0f} to spare. "
                    "Keep 5-10% as a contingency for price changes.")
    else:
        short = current - budget
        per_sqft = current / area if area else 0
        tips.append(f"Estimate exceeds budget by Rs. {short:,.0f}.")
        if per_sqft:
            tips.append(f"At the current rates, your budget supports about {budget / per_sqft:,.0f} sq ft "
                        f"instead of {area:,.0f} sq ft.")
        tips.append("Try the strategies in the table: lower wastage, alternative bricks, bulk buying.")
        tips.append("Consider building in phases (for example, ground floor first) or simplifying finishes.")
    worst = max(MATERIALS, key=lambda m: wastage[m] * prices[m] * RATE_PER_SQFT[m])
    tips.append(f"{worst} has the highest wastage cost, so tighter control there saves the most.")
    return tips
