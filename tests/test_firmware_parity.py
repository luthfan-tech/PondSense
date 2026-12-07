"""
Cross-subsystem verification tests ensuring firmware node & gateway headers
remain synchronized on LoRa RF parameters and packed telemetry packet layout.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from system_check import NODE_CFG, GW_CFG, parse_macro, parse_struct_fields, run_preflight


class TestFirmwareParity(unittest.TestCase):

    def test_lora_radio_config_matches_between_node_and_gateway(self):
        self.assertEqual(parse_macro(NODE_CFG, "LORA_FREQUENCY"), "865E6")
        self.assertEqual(parse_macro(GW_CFG, "LORA_FREQUENCY"), "865E6")
        self.assertEqual(parse_macro(NODE_CFG, "LORA_SPREAD_FACTOR"), "9")
        self.assertEqual(parse_macro(GW_CFG, "LORA_SPREAD_FACTOR"), "9")

    def test_packed_telemetry_struct_matches_byte_for_byte(self):
        node_fields = parse_struct_fields(NODE_CFG)
        gw_fields = parse_struct_fields(GW_CFG)
        self.assertEqual(len(node_fields), 8)
        self.assertEqual(node_fields, gw_fields)

    def test_preflight_system_check_passes(self):
        self.assertTrue(run_preflight())


if __name__ == "__main__":
    unittest.main()
