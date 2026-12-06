/**
 * @file node.ino
 * @brief PondSense Buoy Node - Master Firmware with Hardware Watchdog,
 *        3-Point pH Calibration, Compensated DO Solubility, LoRa 865MHz & Deep Sleep
 * @project PondSense (Open-Source Aquaculture Water Quality Buoy)
 * @author Luthfan
 */

#include "config.h"
#include "temp_sensor.h"
#include "ph_sensor.h"
#include "turbidity_sensor.h"
#include "lora_radio.h"

#if defined(ARDUINO_ARCH_ESP32)
#include <esp_task_wdt.h>
#include <esp_system.h>
#endif

#define WDT_TIMEOUT_SEC 15

// Hardware Drivers
WaterTempSensor tempSensor(PIN_ONE_WIRE_BUS);
PHSensor phSensor(PIN_PH_ANALOG);
TurbiditySensor turbiditySensor(PIN_TURBIDITY);
LoRaRadio loraRadio;

// RTC Persistent Variables (survives ESP32 deep sleep & watchdog resets)
RTC_DATA_ATTR uint32_t bootSequence = 0;
RTC_DATA_ATTR uint32_t watchdogResetCount = 0;

// Telemetry state
BuoyTelemetryPacket packet;

void initHardwareWatchdog() {
    #if defined(ARDUINO_ARCH_ESP32)
    esp_reset_reason_t reason = esp_reset_reason();
    if (reason == ESP_RST_TASK_WDT || reason == ESP_RST_WDT) {
        watchdogResetCount++;
        Serial.printf("[WDT] WARNING: Recovered from hardware watchdog reset (total: %lu)\n", watchdogResetCount);
    } else if (reason == ESP_RST_BROWNOUT) {
        Serial.println(F("[POWER] WARNING: Recovered from battery brownout reset!"));
    }

    #if defined(ESP_IDF_VERSION_MAJOR) && (ESP_IDF_VERSION_MAJOR >= 5)
    esp_task_wdt_config_t wdt_cfg = {
        .timeout_ms = WDT_TIMEOUT_SEC * 1000U,
        .idle_core_mask = (1U << portNUM_PROCESSORS) - 1U,
        .trigger_panic = true
    };
    esp_task_wdt_reconfigure(&wdt_cfg);
    #else
    esp_task_wdt_init(WDT_TIMEOUT_SEC, true);
    #endif
    esp_task_wdt_add(NULL);
    Serial.printf("[WDT] Hardware Task Watchdog armed (%ds fail-safe timeout)\n", WDT_TIMEOUT_SEC);
    #endif
}

void feedWatchdog() {
    #if defined(ARDUINO_ARCH_ESP32)
    esp_task_wdt_reset();
    #endif
}

void checkSerialCalibrationWindow(float currentTempC) {
    // Brief 1.5s window on boot for benchtop pH buffer calibration via USB Serial
    // Commands: CAL4 (4.01), CAL7 (6.86), CAL9 (9.18), CALRESET
    unsigned long startMs = millis();
    if (Serial.available() == 0) {
        delay(200);
    }
    while (Serial.available() > 0 || (millis() - startMs < 1500 && Serial.available() > 0)) {
        feedWatchdog();
        String cmd = Serial.readStringUntil('\n');
        cmd.trim();
        cmd.toUpperCase();
        if (cmd == "CAL4") {
            phSensor.calibrateBuffer(PHSensor::BUFFER_ACID_PH, currentTempC);
        } else if (cmd == "CAL7") {
            phSensor.calibrateBuffer(PHSensor::BUFFER_NEUTRAL_PH, currentTempC);
        } else if (cmd == "CAL9") {
            phSensor.calibrateBuffer(PHSensor::BUFFER_ALKALINE_PH, currentTempC);
        } else if (cmd == "CALRESET") {
            phSensor.resetCalibration();
        }
    }
}

void enterDeepSleep(uint32_t sleepSeconds) {
    #if defined(ARDUINO_ARCH_ESP32)
    esp_task_wdt_delete(NULL); // Disarm TWDT cleanly before deep sleep
    #endif

    Serial.printf("[POWER] Gating off sensor power rail on GPIO %d\n", PIN_SENSOR_POWER);
    digitalWrite(PIN_SENSOR_POWER, LOW); // Cut off VCC to sensors to save power & stop electro-corrosion

    // Put LoRa radio into ultra-low-power sleep (< 0.2 uA)
    loraRadio.sleep();

    Serial.printf("[POWER] Entering ESP32 Deep Sleep for %lu seconds...\n", sleepSeconds);
    Serial.flush();

    esp_sleep_enable_timer_wakeup((uint64_t)sleepSeconds * 1000000ULL);
    esp_deep_sleep_start();
}

void setup() {
    Serial.begin(115200);
    delay(500);

    bootSequence++;

    Serial.println(F("\n========================================"));
    Serial.printf(  " PondSense Buoy Node v1.4 (Boot #%lu)  \n", bootSequence);
    Serial.println(F(" Indian 865 MHz ISM Telemetry System   "));
    Serial.println(F("========================================"));

    initHardwareWatchdog();

    // 1. Initialize Power Rails & Status LED
    pinMode(PIN_SENSOR_POWER, OUTPUT);
    digitalWrite(PIN_SENSOR_POWER, HIGH); // Power up sensors
    pinMode(PIN_STATUS_LED, OUTPUT);
    digitalWrite(PIN_STATUS_LED, LOW);

    // Warm-up delay for analog sensors to stabilize after cold boot (300 ms)
    delay(300);
    feedWatchdog();

    // 2. Initialize Hardware Peripherals (loads NVS pH calibration automatically)
    tempSensor.begin();
    phSensor.begin();
    turbiditySensor.begin();
    loraRadio.begin();
    feedWatchdog();

    // 3. Assemble Packet Header
    packet.node_id = 0x01; // Node #1 (Pond #1)
    packet.message_id = bootSequence;

    // 4. Read Water Temperature & Check Optional Benchtop Calibration Commands
    packet.water_temp_c = tempSensor.readTemperatureC();
    feedWatchdog();
    checkSerialCalibrationWindow(packet.water_temp_c);

    // 5. Sample Water Quality Sensors
    Serial.println(F("\n--- Sampling Water Quality Sensors ---"));

    float max_do_sat = tempSensor.calculateCompensatedDOSaturation(
        packet.water_temp_c, POND_SALINITY_PPT, POND_ALTITUDE_METERS
    );

    packet.ph_value = phSensor.readPH(packet.water_temp_c);
    feedWatchdog();

    packet.turbidity_ntu = turbiditySensor.readTurbidityNTU();
    feedWatchdog();

    int raw_bat = analogRead(PIN_BATTERY_SENSE);
    packet.battery_voltage = (raw_bat / 4095.0f) * 3.3f * 2.0f;
    packet.dissolved_oxygen = 0.85f * max_do_sat;

    // 6. Print Serial Diagnostics
    Serial.printf("Node ID:      0x%02X (WDT Resets: %lu)\n", packet.node_id, watchdogResetCount);
    Serial.printf("Packet #:     %lu\n", packet.message_id);
    Serial.printf("Water Temp:   %.2f °C\n", packet.water_temp_c);
    Serial.printf("Max DO Sat:   %.2f mg/L (%.1f ppt, %.0f m)\n",
                  max_do_sat, POND_SALINITY_PPT, POND_ALTITUDE_METERS);
    Serial.printf("pH Level:     %.2f (Voltage: %.3f V)\n", packet.ph_value, phSensor.getFilteredVoltage());
    Serial.printf("Turbidity:    %.1f NTU [%s]\n", packet.turbidity_ntu, turbiditySensor.getWaterClarityStatus(packet.turbidity_ntu));
    Serial.printf("DO Level:     %.2f mg/L\n", packet.dissolved_oxygen);
    Serial.printf("Battery:      %.2f V\n", packet.battery_voltage);

    // 7. Transmit Binary Telemetry Packet via LoRa (865.0 MHz)
    bool txOk = loraRadio.transmitTelemetry(packet);
    feedWatchdog();
    if (txOk) {
        digitalWrite(PIN_STATUS_LED, HIGH);
        delay(80);
        digitalWrite(PIN_STATUS_LED, LOW);
    }

    // 8. Dynamic Sleep Scheduling
    uint32_t sleepInterval = SAMPLE_INTERVAL_NORMAL_SEC;
    if (packet.battery_voltage < 3.4f) {
        Serial.println(F("[POWER] Battery low (< 3.4V). Extending sleep interval to 10 minutes."));
        sleepInterval = 600;
    }

    enterDeepSleep(sleepInterval);
}

void loop() {
    // Loop is not used with ESP32 deep sleep architecture
}
