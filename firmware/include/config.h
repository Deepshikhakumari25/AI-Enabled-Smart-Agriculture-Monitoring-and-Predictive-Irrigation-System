#pragma once

#include <Arduino.h>

// Optional local secrets override. secrets.h is git-ignored.
#if __has_include("secrets.h")
#include "secrets.h"
#endif

// ---------------------------------------------------------------------------
// Network
// ---------------------------------------------------------------------------
#ifndef WIFI_SSID
#define WIFI_SSID "Wokwi-GUEST"
#endif
#ifndef WIFI_PASSWORD
#define WIFI_PASSWORD ""
#endif

#ifndef MQTT_HOST
// Replace with the machine running Mosquitto, or a public broker.
// Wokwi's public simulator cannot reach localhost of the developer machine
// without the Wokwi IoT Gateway. See docs/deployment/wokwi-simulation.md.
#define MQTT_HOST "192.168.1.50"
#endif
#ifndef MQTT_PORT
#define MQTT_PORT 1883
#endif
#ifndef MQTT_USERNAME
#define MQTT_USERNAME ""
#endif
#ifndef MQTT_PASSWORD
#define MQTT_PASSWORD ""
#endif

#define DEVICE_ID "node1"
#define FIRMWARE_VERSION "1.0.0"
#define MQTT_CLIENT_ID "esp32-node1"

// ---------------------------------------------------------------------------
// Pin map (ESP32 DevKit V1)
// GPIO34 and GPIO35 are input-only.
// ---------------------------------------------------------------------------
#define PIN_SOIL_MOISTURE 34
#define PIN_DHT 4
#define PIN_LDR 35
#define PIN_PUMP_RELAY 25
#define PIN_FAN_RELAY 26
#define PIN_GROW_LIGHT_RELAY 27
#define PIN_EMERGENCY_STOP 32

// Relay boards are commonly active-LOW. Wokwi LEDs in diagram.json are
// active-HIGH, so the default here is HIGH. Change to LOW for a real relay board.
#define RELAY_ACTIVE_LEVEL HIGH

// ---------------------------------------------------------------------------
// Sensor calibration
// ---------------------------------------------------------------------------
// Capacitive soil sensor: ADC value in dry air is HIGH, in water is LOW.
// These are starting values; calibrate per sensor (docs/testing/sensor-accuracy-testing.md).
#define SOIL_ADC_DRY 3200
#define SOIL_ADC_WET 1200
// Values at the ADC rails indicate an open/shorted sensor rather than soil.
#define SOIL_ADC_FAULT_LOW 60
#define SOIL_ADC_FAULT_HIGH 4080

// LDR module: 10k fixed resistor, GL5528-style photoresistor model.
#define LDR_FIXED_RESISTOR_OHMS 10000.0f
#define LDR_ADC_REFERENCE 3.3f

// ---------------------------------------------------------------------------
// Timing
// ---------------------------------------------------------------------------
#define SENSOR_INTERVAL_MS 5000UL
#define MQTT_STATUS_INTERVAL_MS 30000UL
#define AUTOMATION_INTERVAL_MS 1000UL
#define WIFI_RETRY_INTERVAL_MS 10000UL
#define MQTT_RETRY_BASE_MS 2000UL
#define MQTT_RETRY_MAX_MS 30000UL
#define MANUAL_OVERRIDE_TIMEOUT_MS 600000UL  // 10 minutes without MQTT
#define PUMP_COOLDOWN_MS 120000UL

// ---------------------------------------------------------------------------
// Local failsafe automation defaults (mirrored in backend config)
// ---------------------------------------------------------------------------
#define SOIL_ON_THRESHOLD 30.0f
#define SOIL_OFF_THRESHOLD 65.0f
#define TEMP_ON_THRESHOLD 32.0f
#define TEMP_OFF_THRESHOLD 28.0f
#define LIGHT_ON_THRESHOLD 300.0f
#define LIGHT_OFF_THRESHOLD 500.0f
#define PUMP_MAX_RUNTIME_MS 300000UL

// Tank monitoring is disabled until the extension is wired.
#define TANK_MONITORING_ENABLED 0
#define TANK_MIN_LEVEL_PERCENT 10.0f

// Serial scenario injection is intended for Wokwi demos only.
#ifndef SIMULATION_INJECTION_ENABLED
#define SIMULATION_INJECTION_ENABLED 1
#endif

// NTP
#define NTP_SERVER_1 "pool.ntp.org"
#define NTP_SERVER_2 "time.nist.gov"
#define NTP_GMT_OFFSET_SECONDS 0
#define NTP_DAYLIGHT_OFFSET_SECONDS 0

// MQTT topics (prefix farm/<device>)
#define TOPIC_TELEMETRY "farm/" DEVICE_ID "/telemetry"
#define TOPIC_STATUS "farm/" DEVICE_ID "/status"
#define TOPIC_CONTROL "farm/" DEVICE_ID "/control"
#define TOPIC_ALERTS "farm/" DEVICE_ID "/alerts"
#define TOPIC_ACTUATORS "farm/" DEVICE_ID "/actuators"
