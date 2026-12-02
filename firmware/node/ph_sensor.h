/**
 * @file ph_sensor.h
 * @brief Analog pH Sensor Driver with 3-Point Buffer Calibration, NVS Persistence,
 *        Trimmed Median Filtering & Nernst Temperature Compensation
 * @project PondSense
 * @author Luthfan
 */

#pragma once

#include <Arduino.h>
#include <math.h>
#include "config.h"

#if defined(ARDUINO_ARCH_ESP32)
#include <Preferences.h>
#endif

class PHSensor {
public:
    // Standard 3-point buffer calibration targets (at 25.0 C)
    static constexpr float BUFFER_ACID_PH      = 4.01f;
    static constexpr float BUFFER_NEUTRAL_PH   = 6.86f;
    static constexpr float BUFFER_ALKALINE_PH  = 9.18f;

    PHSensor(uint8_t pin)
        : _pin(pin),
          _vAcid(1.669f),     // Default theoretical voltage at pH 4.01 (25C, ~-59.16 mV/pH from 1.50V @ pH 7)
          _vNeutral(1.500f),  // Default theoretical voltage at pH 6.86
          _vAlkaline(1.363f), // Default theoretical voltage at pH 9.18
          _calTempC(25.0f) {}

    void begin() {
        pinMode(_pin, INPUT);
        analogReadResolution(12); // 12-bit ADC (0 - 4095)
        #if defined(ARDUINO_ARCH_ESP32)
        // Attenuation 11dB allows measuring up to ~3.1V - 3.3V
        analogSetPinAttenuation(_pin, ADC_11db);
        #endif
        loadCalibration();
        Serial.printf("[pH] Driver initialized on ADC1 Pin GPIO %d (Cal: 4.01=%.3fV, 6.86=%.3fV, 9.18=%.3fV @ %.1fC)\n",
                      _pin, _vAcid, _vNeutral, _vAlkaline, _calTempC);
    }

    /**
     * @brief Reads ADC with median filtering and computes temperature-compensated pH
     *        using 3-point piecewise linear Nernst interpolation.
     * @param waterTempC Current water temperature in Celsius (from DS18B20)
     * @return Calculated pH value (clamped between 0.0 and 14.0)
     */
    float readPH(float waterTempC = 25.0f) {
        float rawVoltage = readFilteredVoltage();
        return voltageToPH(rawVoltage, waterTempC);
    }

    /**
     * @brief Pure conversion helper from voltage + temperature to pH
     */
    float voltageToPH(float rawVoltage, float waterTempC = 25.0f) const {
        // Compute measured two-segment slopes at calibration temperature (mV / pH unit)
        float slopeAcid25 = ((_vAcid - _vNeutral) * 1000.0f) / (BUFFER_ACID_PH - BUFFER_NEUTRAL_PH);
        float slopeAlk25  = ((_vAlkaline - _vNeutral) * 1000.0f) / (BUFFER_ALKALINE_PH - BUFFER_NEUTRAL_PH);

        // Guard against uncalibrated/degenerate points using theoretical Nernst slope (-59.16 mV/pH @ 25C)
        if (fabsf(slopeAcid25) < 10.0f) slopeAcid25 = -59.16f;
        if (fabsf(slopeAlk25)  < 10.0f) slopeAlk25  = -59.16f;

        // Nernst thermal scaling ratio: T_water(K) / T_cal(K)
        float tempScale = (waterTempC + 273.15f) / (_calTempC + 273.15f);

        // Select acid or alkaline calibration segment relative to the neutral point
        float activeSlope = (rawVoltage >= _vNeutral ? slopeAcid25 : slopeAlk25) * tempScale;

        float voltageDeltaMv = (rawVoltage - _vNeutral) * 1000.0f;
        float calculatedPH = BUFFER_NEUTRAL_PH + (voltageDeltaMv / activeSlope);

        if (calculatedPH < 0.0f) calculatedPH = 0.0f;
        if (calculatedPH > 14.0f) calculatedPH = 14.0f;
        return calculatedPH;
    }

    /**
     * @brief Captures live filtered voltage in a known standard buffer solution and saves to NVS.
     * @param bufferPH Target buffer value: 4.01, 6.86 (or 7.00), or 9.18
     * @param waterTempC Buffer temperature during calibration
     */
    bool calibrateBuffer(float bufferPH, float waterTempC = 25.0f) {
        float measuredV = readFilteredVoltage();
        _calTempC = waterTempC;

        if (fabsf(bufferPH - BUFFER_ACID_PH) < 0.5f) {
            _vAcid = measuredV;
            Serial.printf("[pH CAL] Saved ACID buffer (4.01) = %.4f V @ %.1f C\n", _vAcid, _calTempC);
        } else if (fabsf(bufferPH - BUFFER_NEUTRAL_PH) < 0.5f) {
            _vNeutral = measuredV;
            Serial.printf("[pH CAL] Saved NEUTRAL buffer (6.86) = %.4f V @ %.1f C\n", _vNeutral, _calTempC);
        } else if (fabsf(bufferPH - BUFFER_ALKALINE_PH) < 0.5f) {
            _vAlkaline = measuredV;
            Serial.printf("[pH CAL] Saved ALKALINE buffer (9.18) = %.4f V @ %.1f C\n", _vAlkaline, _calTempC);
        } else {
            Serial.printf("[pH CAL] ERROR: Unsupported buffer pH %.2f (use 4.01, 6.86, or 9.18)\n", bufferPH);
            return false;
        }

        saveCalibration();
        return true;
    }

    void setCalibrationVoltages(float vAcid, float vNeutral, float vAlkaline, float calTempC = 25.0f) {
        _vAcid = vAcid;
        _vNeutral = vNeutral;
        _vAlkaline = vAlkaline;
        _calTempC = calTempC;
    }

    void resetCalibration() {
        _vAcid = 1.669f;
        _vNeutral = 1.500f;
        _vAlkaline = 1.363f;
        _calTempC = 25.0f;
        saveCalibration();
        Serial.println(F("[pH CAL] Reset to factory Nernst defaults."));
    }

    void saveCalibration() {
        #if defined(ARDUINO_ARCH_ESP32)
        Preferences prefs;
        if (prefs.begin("pondsense_ph", false)) {
            prefs.putFloat("v_acid", _vAcid);
            prefs.putFloat("v_neut", _vNeutral);
            prefs.putFloat("v_alk",  _vAlkaline);
            prefs.putFloat("cal_t",  _calTempC);
            prefs.end();
        }
        #endif
    }

    void loadCalibration() {
        #if defined(ARDUINO_ARCH_ESP32)
        Preferences prefs;
        if (prefs.begin("pondsense_ph", true)) {
            _vAcid     = prefs.getFloat("v_acid", _vAcid);
            _vNeutral  = prefs.getFloat("v_neut", _vNeutral);
            _vAlkaline = prefs.getFloat("v_alk",  _vAlkaline);
            _calTempC  = prefs.getFloat("cal_t",  _calTempC);
            prefs.end();
        }
        #endif
    }

    float getFilteredVoltage() {
        return readFilteredVoltage();
    }

private:
    uint8_t _pin;
    float _vAcid;      // Measured voltage in pH 4.01 buffer
    float _vNeutral;   // Measured voltage in pH 6.86 buffer
    float _vAlkaline;  // Measured voltage in pH 9.18 buffer
    float _calTempC;   // Temperature at which calibration occurred

    /**
     * @brief Reads 15 samples with 10ms settling delay, sorts them,
     *        and averages the central 5 samples (trimmed median filter).
     */
    float readFilteredVoltage() {
        const int NUM_SAMPLES = 15;
        int buffer[NUM_SAMPLES];

        for (int i = 0; i < NUM_SAMPLES; i++) {
            buffer[i] = analogRead(_pin);
            delay(10);
        }

        // Sort ascending (simple bubble sort for small array)
        for (int i = 0; i < NUM_SAMPLES - 1; i++) {
            for (int j = i + 1; j < NUM_SAMPLES; j++) {
                if (buffer[i] > buffer[j]) {
                    int temp = buffer[i];
                    buffer[i] = buffer[j];
                    buffer[j] = temp;
                }
            }
        }

        // Average the middle 5 samples (discarding high & low electrical outliers)
        long sum = 0;
        for (int i = 5; i < 10; i++) {
            sum += buffer[i];
        }
        float avgAdc = sum / 5.0f;

        // Convert 12-bit ADC to Volts (ESP32 calibrated range ~ 3.3V)
        float voltage = (avgAdc / 4095.0f) * 3.3f;
        return voltage;
    }
};
