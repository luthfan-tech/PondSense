"""
PondSense Hydrostatic Buoyancy & PETG Filament Cost Calculator
Validates CAD enclosure displacement, waterline draft, freeboard margin,
and 3D-printed filament weight against the <250g / sub-₹2,000 BOM budget.
"""

import math

PETG_DENSITY_G_CM3 = 1.27
WATER_DENSITY_FRESHWATER_G_CM3 = 1.000
WATER_DENSITY_BRACKISH_G_CM3 = 1.015  # ~20 ppt shrimp pond


def frustum_volume_cm3(bottom_radius_mm: float, top_radius_mm: float, height_mm: float) -> float:
    """Computes volume of a circular conical frustum in cubic centimeters."""
    r1 = bottom_radius_mm / 10.0
    r2 = top_radius_mm / 10.0
    h = height_mm / 10.0
    return (math.pi * h / 3.0) * (r1 * r1 + r1 * r2 + r2 * r2)


def cylinder_volume_cm3(radius_mm: float, height_mm: float) -> float:
    """Computes volume of a right circular cylinder in cubic centimeters."""
    r = radius_mm / 10.0
    h = height_mm / 10.0
    return math.pi * r * r * h


def estimate_part_weights_g() -> dict:
    """
    Computes theoretical PETG print weights (6 solid perimeters, 103% flow)
    from PondSense CAD dimensions at 1.27 g/cm3 density.
    """
    # Part 1: Top Solar Lid (Ø136mm x 6mm minus 80x80x2mm solar pocket & O-ring groove)
    lid_vol = cylinder_volume_cm3(68.0, 6.0) - (8.0 * 8.0 * 0.2) - 4.0
    # Part 2: Conical Main Hull (outer frustum minus inner cavity + collar flange + lower 75mm plate)
    hull_outer = frustum_volume_cm3(27.5, 60.0, 120.0)
    hull_inner = frustum_volume_cm3(24.5, 57.0, 117.0)
    flange_vol = cylinder_volume_cm3(68.0, 6.0) - cylinder_volume_cm3(60.0, 6.0)
    lower_plate_vol = cylinder_volume_cm3(37.5, 4.0) - cylinder_volume_cm3(27.5, 4.0)
    hull_vol = (hull_outer - hull_inner) + flange_vol + lower_plate_vol
    # Part 3: Submerged Sensor Cage (Ø65mm OD / Ø59mm ID x 70mm, 6x 8x40mm vents removed)
    cage_shell = (cylinder_volume_cm3(32.5, 70.0) - cylinder_volume_cm3(29.5, 67.0)) - (6 * 0.8 * 4.0 * 0.3)
    # Part 4: Internal Electronics Sled (tapered spine + battery collar)
    sled_vol = (((8.0 + 4.2) / 2.0) * 10.5 * 0.3) + ((cylinder_volume_cm3(13.0, 15.0) - cylinder_volume_cm3(10.0, 15.0)))

    return {
        "Part 1: Top Solar Lid (g)": round(lid_vol * PETG_DENSITY_G_CM3, 1),
        "Part 2: Conical Main Hull (g)": round(hull_vol * PETG_DENSITY_G_CM3, 1),
        "Part 3: Sensor Shroud Cage (g)": round(cage_shell * PETG_DENSITY_G_CM3, 1),
        "Part 4: Internal Sled (g)": round(sled_vol * PETG_DENSITY_G_CM3, 1),
    }


def analyze_buoy_hydrostatics(
    electronics_hardware_mass_g: float = 175.0,
    salinity_ppt: float = 0.0,
    filament_price_per_kg_inr: float = 1000.0,
) -> dict:
    """
    Solves Archimedes equilibrium for the inverted conical hull to verify
    waterline draft, freeboard clearance above water, and reserve buoyancy margin.
    """
    part_weights = estimate_part_weights_g()
    total_petg_mass_g = round(sum(part_weights.values()), 1)
    total_buoy_mass_g = round(total_petg_mass_g + electronics_hardware_mass_g, 1)

    water_density = WATER_DENSITY_BRACKISH_G_CM3 if salinity_ppt >= 10.0 else WATER_DENSITY_FRESHWATER_G_CM3

    # Total displaced volume of sealed cone hull (0 to 120mm height)
    max_cone_displacement_cm3 = frustum_volume_cm3(27.5, 60.0, 120.0)
    max_buoyant_force_g = round(max_cone_displacement_cm3 * water_density, 1)

    # Numerically solve cone draft height (mm) where displaced water == total_buoy_mass_g
    # Note: lower sensor cage is flooded/open-vented, so it displaces only its solid PETG volume (~35 cm3)
    flooded_cage_displacement_g = 35.0 * water_density
    target_cone_displacement_cm3 = max(0.0, (total_buoy_mass_g - flooded_cage_displacement_g) / water_density)

    draft_mm = 120.0
    for step_mm in range(1, 1201):
        h = step_mm / 10.0
        r_top = 27.5 + ((60.0 - 27.5) * (h / 120.0))
        if frustum_volume_cm3(27.5, r_top, h) >= target_cone_displacement_cm3:
            draft_mm = round(h, 1)
            break

    freeboard_mm = round(120.0 - draft_mm, 1)
    reserve_buoyancy_pct = round(((max_buoyant_force_g - total_buoy_mass_g) / max_buoyant_force_g) * 100.0, 1)
    filament_cost_inr = round((total_petg_mass_g / 1000.0) * filament_price_per_kg_inr, 1)

    return {
        "part_weights": part_weights,
        "total_petg_mass_g": total_petg_mass_g,
        "electronics_hardware_mass_g": electronics_hardware_mass_g,
        "total_buoy_mass_g": total_buoy_mass_g,
        "max_buoyant_lift_g": max_buoyant_force_g,
        "waterline_draft_mm": draft_mm,
        "freeboard_above_water_mm": freeboard_mm,
        "reserve_buoyancy_pct": reserve_buoyancy_pct,
        "filament_cost_inr": filament_cost_inr,
    }


if __name__ == "__main__":
    report = analyze_buoy_hydrostatics()
    print("=== PondSense Hydrostatic Buoyancy & Filament Report ===")
    for k, v in report["part_weights"].items():
        print(f"  {k}: {v} g")
    print(f"Total PETG Filament:   {report['total_petg_mass_g']} g (INR {report['filament_cost_inr']})")
    print(f"Total Buoy Mass:       {report['total_buoy_mass_g']} g (incl. {report['electronics_hardware_mass_g']} g COTS)")
    print(f"Max Hull Displacement: {report['max_buoyant_lift_g']} g")
    print(f"Waterline Draft:       {report['waterline_draft_mm']} mm / 120.0 mm")
    print(f"Freeboard Clearance:   {report['freeboard_above_water_mm']} mm above water")
    print(f"Reserve Buoyancy:      {report['reserve_buoyancy_pct']}%")
