/**
 * @file temp_sensor.h
 * @brief DS18B20 1-Wire Digital Water Temperature Driver & Multi-Factor DO Solubility Model
 * @project PondSense
 */

#pragma once

#include <Arduino.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>
#include "config.h"

class WaterTempSensor {
public:
    WaterTempSensor(uint8_t pin) : oneWire(pin), sensors(&oneWire) {}

    bool begin() {
        sensors.begin();
        int deviceCount = sensors.getDeviceCount();
        Serial.printf("[TEMP] Found %d OneWire device(s) on GPIO %d\n", deviceCount, PIN_ONE_WIRE_BUS);
        
        if (deviceCount > 0) {
            sensors.setResolution(11); // 11-bit resolution = 0.125 C accuracy, 375ms conversion
            sensors.setWaitForConversion(true);
            return true;
        }
        Serial.println(F("[TEMP] WARNING: No DS18B20 sensor detected! Check 4.7k pullup resistor."));
        return false;
    }

    float readTemperatureC() {
        sensors.requestTemperatures();
        float tempC = sensors.getTempCByIndex(0);
        
        // Sensor disconnection check (-127C is DallasTemperature disconnection code)
        if (tempC == DEVICE_DISCONNECTED_C || tempC < -20.0f || tempC > 60.0f) {
            Serial.printf("[TEMP] ERROR: Faulty or disconnected temp sensor (raw: %.2f C). Using 25.0 C fallback.\n", tempC);
            return 25.0f; // Standard room temp fallback for compensation algorithms
        }
        
        return tempC;
    }

    /**
     * @brief Computes maximum theoretical Dissolved Oxygen saturation in fresh water (mg/L)
     *        at standard 1 atm sea-level pressure and 0 ppt salinity.
     */
    float calculateMaxDOSaturation(float tempC) {
        float sat = 14.652f - (0.41022f * tempC) + (0.007991f * tempC * tempC) - (0.000077774f * tempC * tempC * tempC);
        return max(0.0f, sat);
    }

    /**
     * @brief Computes Dissolved Oxygen saturation compensated for temperature,
     *        pond salinity (ppt), and site altitude (barometric pressure).
     * @param tempC Water temperature in Celsius
     * @param salinityPPT Salinity in parts per thousand (0 for freshwater, 15-30 for brackish shrimp)
     * @param altitudeMeters Site elevation above sea level in meters
     */
    float calculateCompensatedDOSaturation(float tempC, float salinityPPT = 0.0f, float altitudeMeters = 0.0f) {
        float freshSat = calculateMaxDOSaturation(tempC);
        float tk = tempC + 273.15f;

        // 1. Benson-Krause salinity correction factor (salting-out effect)
        float salinityExponent = -salinityPPT * (0.017674f - (10.754f / tk) + (2140.7f / (tk * tk)));
        float salinityFactor = expf(salinityExponent);

        // 2. Barometric pressure scaling from altitude (hypsometric formula, atm)
        float clampedAlt = max(0.0f, altitudeMeters);
        float pressureAtm = powf(1.0f - (2.25577e-5f * clampedAlt), 5.25588f);

        return max(0.0f, freshSat * salinityFactor * pressureAtm);
    }

private:
    OneWire oneWire;
    DallasTemperature sensors;
};
