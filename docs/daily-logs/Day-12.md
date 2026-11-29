# Day 12: Watertight 3D Printing Specifications & Slicing Toolpaths

- **Date:** 29 November 2026
- **Phase:** Manufacturing Engineering (PETG / FDM Slicing & Toolpaths)
- **Focus:** Authoring the comprehensive watertight 3D printing specification ([`docs/manufacturing/3d-printing-guide.md`](../manufacturing/3d-printing-guide.md)), establishing slicing profiles for PETG, and defining hydrostatic leak testing procedures.

---

## 1. The Physics of Watertight FDM Printing

Standard 3D prints are inherently porous due to micro-voids between toolpaths. For a marine buoy immersed in pond water 24/7/365, water penetration causes catastrophic short-circuits. 

Today, the complete manufacturing specification was formalized:

### Key Manufacturing Rules Established:
1. **Material Selection (PETG):** High glass transition ($T_g \approx 80^\circ\text{C}$), hydrophobic polymer chemistry, and high inter-layer adhesion compared to brittle PLA.
2. **6 Solid Wall Perimeters:** With a $3.0\text{ mm}$ CAD wall thickness, 6 perimeter loops ($0.45\text{ mm}$ line width) make the conical hull **100% solid plastic**, completely removing leak paths.
3. **Concentric Sealing Flanges:** Eliminates cross-raster leak channels across the silicone O-ring retention track.
4. **Thermal Bonding (242°C @ 103% Flow):** Moderate controlled over-extrusion forces molten polymer into interstitial layer seams.

---

## 2. Print Orientation & Toolpath Strategy

```
Part 1: Top Solar Lid
├── Bed Contact: Flat on outer deck
└── Supports: Zero supports required

Part 2: Conical Main Hull
├── Bed Contact: Inverted on Ø 136 mm top flange
└── Advantage: 136 mm contact ring eliminates warpage and brim requirements!

Part 3: Submerged Sensor Cage
├── Bed Contact: Flat on bottom floor plate
└── Overhangs: 8 mm vertical slots bridge cleanly without support

Part 4: Internal Electronics Sled
├── Bed Contact: Flat on back spine plate
└── Supports: Tree supports under the 15 mm forward battery collar
```

---

## 3. Hydrostatic Testing Protocol

A rigorous 24-hour immersion and gravimetric leak detection protocol was defined:
* Weigh dry sealed buoy on precision digital scale ($M_0$).
* Submerge under $50\text{ cm}$ hydrostatic water column for 24 hours.
* Dry external surfaces thoroughly and weigh again ($M_1$).
* **Pass Criteria:** $\Delta M = M_1 - M_0 < 0.5\text{ grams}$.

Full documentation: [`docs/manufacturing/3d-printing-guide.md`](../manufacturing/3d-printing-guide.md).

---

## 4. Next Steps (Day 13)
* Electronics perfboard / custom wiring harness schematic design in KiCad / EasyEDA.
* Power supply circuit diagram: Solar panel ➔ TP4056 ➔ 18650 Li-ion cell ➔ Low-dropout 3.3V regulator ➔ ESP32 rail.
