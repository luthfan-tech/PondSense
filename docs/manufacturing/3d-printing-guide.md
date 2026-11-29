# PondSense: Watertight 3D Printing & Slicing Engineering Guide

> **Material Target:** PETG (Polyethylene Terephthalate Glycol) or ASA (Acrylonitrile Styrene Acrylate)  
> **Application:** Long-term outdoor floating buoy subjected to Indian tropical sun (45°C ambient), UV exposure, and continuous water immersion.

---

## 1. Material Selection Matrix

| Property | Standard PLA | PETG *(Recommended)* | ASA / ABS | Why It Matters for PondSense |
| :--- | :---: | :---: | :---: | :--- |
| **Glass Transition ($T_g$)** | 55°C – 60°C ❌ | **80°C – 85°C** ✅ | 100°C – 105°C ✅ | Under midday Indian sun, black solar lids exceed 60°C. PLA softens and sags. |
| **Water Absorption** | Moderate | **Low (Hydrophobic)** ✅ | Very Low ✅ | Continuous immersion leads to hydrolysis and brittleness in PLA. |
| **UV Resistance** | Poor | **Good** ✅ | **Excellent** ✅ | Monsoonal and tropical sun causes photodegradation in un-stabilized polymers. |
| **Print Difficulty** | Very Easy | **Easy / Moderate** ✅ | Difficult (Warps without enclosure) | PETG prints reliably on standard open-frame printers (Ender-3, Bambu, Prusa). |
| **Cost per kg (INR)** | ~₹800 | **~₹950 – ₹1,200** ✅ | ~₹1,600 – ₹2,200 | Keeps build cost within the strict ₹2,000 budget target. |

---

## 2. The 5 Golden Rules of Watertight FDM Printing

Standard 3D prints are porous like sponges because microscopic air channels form between adjacent extrusions. To achieve **IP67 marine watertightness** without resin post-coating:

### Rule 1: Increase Nozzle Temperature (+5°C to +10°C)
* **Standard PETG:** 230°C
* **PondSense Setting:** **`240°C – 245°C`**
* **Why:** Superheated polymer lowers melt viscosity, melting prior layer lines together into a single continuous solid matrix rather than stacked beads.

### Rule 2: Minimum 5 to 6 Solid Wall Perimeters
* **Standard 3D prints:** 2 perimeters + 15% infill.
* **PondSense Setting:** **`5 to 6 Perimeters (2.4 mm to 2.8 mm solid shell)`**
* **Why:** In our 3.0 mm hull wall, 6 perimeters make the entire hull wall **100% solid plastic**. Water cannot leak through an infill void if there are no infill voids.

### Rule 3: 100% Concentric Infill on Sealing Flanges
* Set **Top/Bottom Infill Pattern** to **Concentric**.
* **Why:** Rectilinear infill creates raster lines that act as micro-grooves across the O-ring compression surface. Concentric infill lays filament in unbroken rings parallel to the O-ring gasket, blocking radial fluid paths.

### Rule 4: Moderate Extrusion Multiplier (Flow Rate: 102% – 104%)
* Slight deliberate over-extrusion (`1.02` to `1.04`) forces molten plastic into interstitial micro-crevices between adjacent perimeter lines.

### Rule 5: Reduce Part Cooling Fan (20% – 40% Max)
* Excessive cooling solidifies layers before polymer chains can cross-link across the layer boundary. Keep fans low to maximize inter-layer adhesion.

---

## 3. Slicer Parameter Specification Sheet (PrusaSlicer / Bambu Studio / Cura)

```text
[ QUALITY & EXTRUSION ]
* Layer Height:         0.20 mm (Optimal balance of speed & layer cohesion)
* First Layer Height:   0.24 mm (Ensures heavy bed squish)
* Extrusion Width:      0.45 mm (on standard 0.40 mm nozzle)
* Flow / Extrusion:     103% (1.03 flow multiplier)

[ WALLS & FLOORS ]
* Wall Loops / Perim:   6 Perimeters
* Top Solid Layers:     6 Layers
* Bottom Solid Layers:  6 Layers
* Infill Density:       25% Gyroid (for internal sled chassis only)
* Top/Bottom Pattern:   Concentric

[ TEMPERATURE & COOLING (PETG) ]
* Nozzle Temperature:   242°C (First layer: 245°C)
* Bed Temperature:      75°C – 80°C (Textured PEI bed recommended)
* Fan Speed:            30% (Off for first 3 layers)

[ RETRACTION & SEAM ]
* Seam Position:        Aligned / Rear (Position along back edge away from sealing face)
* Retraction Distance:  1.0 mm (Direct Drive) / 4.5 mm (Bowden)
```

---

## 4. Component Printing Orientations

```
1. Part 1: Top Solar Lid
   └── Orientation: Flat on bed with underside facing DOWN.
   └── Supports: None required.
   
2. Part 2: Conical Main Hull
   └── Orientation: Standing upright on bottom bulkhead plate (or inverted on top flange).
   └── Best Practice: Inverted on top flange (Ø 136 mm flat face on bed) provides massive bed contact area without brim!
   └── Supports: None required (cone angle is within self-supporting 45°-60° envelope).

3. Part 3: Submerged Sensor Cage
   └── Orientation: Flat on solid bottom floor plate.
   └── Supports: None (slotted bridge overhangs are only 8 mm wide).

4. Part 4: Internal Electronics Sled
   └── Orientation: Flat on back spine plate.
   └── Supports: Tree supports under forward-projecting 15 mm battery collar.
```

---

## 5. Hydrostatic Leak Testing Protocol

Before installing live electronics:
1. Install 3× standard PG7 glands with rubber O-rings into the bottom ports.
2. Seat a `2.5 mm` silicone cord in the top lid groove.
3. Fasten lid with 6× M3 stainless bolts (`tightened in criss-cross star pattern`).
4. **The Bucket Dunk Test:** Submerge the empty sealed hull in a 50 cm water bucket for **24 hours**.
5. Weigh the assembly before and after with a digital kitchen scale (`0.1g resolution`). Any weight gain > 0.5g indicates moisture ingress requiring increased flow or wall perimeters.
