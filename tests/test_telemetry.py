"""
Unit tests for PondSense embedded algorithms and mathematical models:
- CRC16-CCITT integrity verification
- Benson-Krause Dissolved Oxygen solubility (temperature, salinity, altitude)
- Nernst temperature-compensated & 3-point piecewise pH calibration
- TS-300B optical turbidity polynomial transfer curve
"""

import os
import sys
import unittest
import math

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
from buoyancy_calc import analyze_buoy_hydrostatics, frustum_volume_cm3

def calculate_crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= (byte << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc

def benson_krause_do_saturation(temp_c: float, salinity_ppt: float = 0.0, altitude_m: float = 0.0) -> float:
    """Calculates max dissolved oxygen saturation compensated for temperature, salinity, and altitude."""
    fresh_sat = 14.652 - (0.41022 * temp_c) + (0.007991 * (temp_c ** 2)) - (0.000077774 * (temp_c ** 3))
    fresh_sat = max(0.0, fresh_sat)

    tk = temp_c + 273.15
    salinity_exp = -salinity_ppt * (0.017674 - (10.754 / tk) + (2140.7 / (tk ** 2)))
    salinity_factor = math.exp(salinity_exp)

    clamped_alt = max(0.0, altitude_m)
    pressure_atm = (1.0 - (2.25577e-5 * clamped_alt)) ** 5.25588

    return max(0.0, fresh_sat * salinity_factor * pressure_atm)

def nernst_ph_slope(temp_c: float) -> float:
    """Calculates theoretical Nernst slope in mV per pH unit."""
    temp_k = temp_c + 273.15
    return -0.1984 * temp_k

def three_point_ph_convert(
    voltage: float,
    water_temp_c: float,
    v_acid: float = 1.669,
    v_neutral: float = 1.500,
    v_alkaline: float = 1.363,
    cal_temp_c: float = 25.0,
) -> float:
    """Mirrors PHSensor::voltageToPH 3-point piecewise Nernst calibration model."""
    slope_acid_25 = ((v_acid - v_neutral) * 1000.0) / (4.01 - 6.86)
    slope_alk_25 = ((v_alkaline - v_neutral) * 1000.0) / (9.18 - 6.86)

    if abs(slope_acid_25) < 10.0:
        slope_acid_25 = -59.16
    if abs(slope_alk_25) < 10.0:
        slope_alk_25 = -59.16

    temp_scale = (water_temp_c + 273.15) / (cal_temp_c + 273.15)
    active_slope = (slope_acid_25 if voltage >= v_neutral else slope_alk_25) * temp_scale

    ph = 6.86 + ((voltage - v_neutral) * 1000.0) / active_slope
    return max(0.0, min(14.0, ph))

def ts300b_ntu(voltage: float) -> float:
    """Converts optical sensor voltage into Nephelometric Turbidity Units."""
    if voltage >= 2.5:
        return 0.0
    elif voltage < 0.8:
        return 3000.0
    else:
        ntu = -1120.4 * (voltage ** 2) + 5742.3 * voltage - 4352.9
        return max(0.0, min(3000.0, ntu))

class TestTelemetryAlgorithms(unittest.TestCase):

    def test_crc16_integrity(self):
        """Verifies CRC16-CCITT algorithm against standard ASCII string '123456789'."""
        test_data = b"123456789"
        crc = calculate_crc16(test_data)
        self.assertEqual(crc, 0x29B1, "CRC16-CCITT standard test vector failed")

    def test_do_solubility_temperature_dependence(self):
        """Warm water holds significantly less oxygen than cold water."""
        sat_0c = benson_krause_do_saturation(0.0)
        sat_20c = benson_krause_do_saturation(20.0)
        sat_30c = benson_krause_do_saturation(30.0)

        self.assertAlmostEqual(sat_0c, 14.65, delta=0.1)
        self.assertAlmostEqual(sat_20c, 9.09, delta=0.2)
        self.assertAlmostEqual(sat_30c, 7.56, delta=0.2)
        self.assertGreater(sat_0c, sat_20c)
        self.assertGreater(sat_20c, sat_30c)

    def test_do_salinity_and_altitude_compensation(self):
        """Salinity and elevation both reduce dissolved oxygen saturation capacity."""
        fresh_sea_level = benson_krause_do_saturation(28.0, salinity_ppt=0.0, altitude_m=0.0)
        brackish_sea_level = benson_krause_do_saturation(28.0, salinity_ppt=20.0, altitude_m=0.0)
        fresh_highland = benson_krause_do_saturation(28.0, salinity_ppt=0.0, altitude_m=920.0)

        # Brackish 20 ppt holds ~10-12% less O2 than freshwater at 28C
        self.assertLess(brackish_sea_level, fresh_sea_level * 0.92)
        # 920m altitude (~0.896 atm) lowers saturation proportionally
        self.assertAlmostEqual(fresh_highland / fresh_sea_level, 0.896, delta=0.01)

    def test_nernst_slope_scaling(self):
        """At 25C (298.15K), ideal Nernst slope is approximately -59.16 mV/pH unit."""
        slope_25c = nernst_ph_slope(25.0)
        self.assertAlmostEqual(slope_25c, -59.15, delta=0.1)

    def test_three_point_ph_calibration_exact_hits(self):
        """Aged asymmetric probe voltages must map cleanly to 4.01, 6.86, and 9.18 buffers."""
        v_acid, v_neut, v_alk = 1.710, 1.545, 1.420  # Shifted & asymmetric real-world probe
        self.assertAlmostEqual(three_point_ph_convert(v_acid, 25.0, v_acid, v_neut, v_alk), 4.01, places=2)
        self.assertAlmostEqual(three_point_ph_convert(v_neut, 25.0, v_acid, v_neut, v_alk), 6.86, places=2)
        self.assertAlmostEqual(three_point_ph_convert(v_alk, 25.0, v_acid, v_neut, v_alk), 9.18, places=2)

    def test_turbidity_clear_water(self):
        """In clear water (> 2.5V), NTU should be 0."""
        self.assertEqual(ts300b_ntu(3.0), 0.0)
        self.assertEqual(ts300b_ntu(2.5), 0.0)

    def test_turbidity_silt_water(self):
        """In turbid water, lower voltage corresponds to high NTU."""
        ntu_mid = ts300b_ntu(1.5)
        self.assertGreater(ntu_mid, 100.0)
        self.assertLess(ntu_mid, 2500.0)

    def test_hydrostatic_buoyancy_and_petg_budget(self):
        """Validates positive buoyancy, safe freeboard height, and <365g full solid PETG mass."""
        vol = frustum_volume_cm3(27.5, 60.0, 120.0)
        self.assertGreater(vol, 700.0)

        hydro = analyze_buoy_hydrostatics(electronics_hardware_mass_g=175.0)
        self.assertLess(hydro["total_petg_mass_g"], 365.0)
        self.assertGreater(hydro["freeboard_above_water_mm"], 25.0)
        self.assertGreater(hydro["reserve_buoyancy_pct"], 25.0)

if __name__ == "__main__":
    unittest.main()
