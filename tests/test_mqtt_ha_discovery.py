#!/usr/bin/env python3
"""Compile the real HA tables, composers and OT dispatcher on the host.

Run: python3 tests/test_mqtt_ha_discovery.py
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPILER = shutil.which("c++")


def function(source, signature):
    start = source.index(signature)
    return source[start:source.index("\n}\n", start) + 3]


@unittest.skipUnless(COMPILER, "A C++17 host compiler is required")
class TestHaDiscovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        header = (ROOT / "src/OTGW-firmware/MQTTstuff.h").read_text()
        composer = (ROOT / "src/OTGW-firmware/MQTTHaDiscovery.cpp").read_text()
        mqtt = (ROOT / "src/OTGW-firmware/MQTTstuff.ino").read_text()
        types = header[header.index("enum class HaDeviceClass"):
                       header.index("constexpr uint32_t VERIFICATION_MIN_HEAP_START")]
        device = header[header.index("enum class HaDevice :"):
                        header.index(";", header.index("enum class HaDevice :")) + 1]
        context = header[header.index("struct HaDiscoveryContext {"):
                         header.index("\n};", header.index("struct HaDiscoveryContext {")) + 3]
        writer = header[header.index("struct MqttJsonWriter {"):
                        header.index("\n};", header.index("struct MqttJsonWriter {")) + 3]
        tables = composer[composer.index("// ========== Named PROGMEM strings"):
                          composer.index("// ========== END AUTO-GENERATED SECTION")]
        compose_helpers = composer[composer.index("template <typename ComposeFn>"):
                                   composer.index("// Public API: streamDallasSensorDiscovery")]
        dispatcher = mqtt[mqtt.index("bool doAutoConfigureMsgid(byte OTid, bool isFirst)"):
                          mqtt.index("  // Climate + SAT switches/select",
                                     mqtt.index("bool doAutoConfigureMsgid(byte OTid, bool isFirst)"))]
        source = r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <string>
using byte = uint8_t;
using PGM_P = const char*;
#define PROGMEM
#define PSTR(s) s
#define snprintf_P snprintf
#define strlen_P strlen
#define memcpy_P memcpy
#define strcmp_P strcmp
#define strncpy_P strncpy
#define pgm_read_word(p) (*(p))
size_t strlcpy(char* dst, const char* src, size_t cap) {
    if (cap) snprintf(dst, cap, "%s", src);
    return strlen(src);
}
#define strlcpy_P strlcpy
bool mqttIsConnected() { return true; }
bool canPublishMQTT() { return true; }
uint32_t platformFreeHeap() { return 100000; }
void feedWatchDog() {}
void incPublishedTopicCount() {}
void configSensors() {}
bool isValidIP(int) { return true; }
constexpr byte OTGWdallasdataid = 246;
constexpr uint32_t MQTT_DISCOVERY_HEAP_MIN = 4000;
int MQTTbrokerIP = 1;
struct { bool connected() { return true; } } MQTTclient;
struct MQTTAutoConfigSessionLock { bool locked = true; };
struct { struct {
    bool bEnable = true, bLegacyMode = false;
    bool bUseLegacyOtTopics = false, bSeparateSources = false;
} mqtt; } settings;
const char kPicSubtreePrefix[] = "otgw-pic/";
bool mqttPublishRaw(const char* topic, const uint8_t* payload, size_t size, bool retained) {
    assert(retained);
    std::cout << settings.mqtt.bLegacyMode << '\t'
              << settings.mqtt.bUseLegacyOtTopics << '\t'
              << settings.mqtt.bSeparateSources << '\t'
              << topic << '\t' << std::string(reinterpret_cast<const char*>(payload), size) << '\n';
    return true;
}
''' + types + device + context + writer + tables + compose_helpers
        source += function(composer, "bool expandAndStreamSensorSources(")
        source += function(composer, "bool streamSatSelectDiscovery(")
        source += function(composer, "bool streamButtonDiscovery(")
        source += function(mqtt, "static HaDevice deviceForOTId(")
        source += r'''
HaDiscoveryContext buildDiscoveryContext(bool first) {
    HaDiscoveryContext ctx{};
    ctx.nodeId = "otgw-test";
    ctx.hostname = "OTGW";
    ctx.version = "test";
    ctx.mqttPubTopic = "OTGW/value/otgw-test";
    ctx.mqttSubTopic = "OTGW/set/otgw-test";
    ctx.haPrefix = "homeassistant";
    ctx.manufacturer = "NodoShop";
    ctx.model = "OTGW";
    ctx.isFirstEntity = first;
    ctx.legacyMode = settings.mqtt.bLegacyMode;
    ctx.otCoreName = "pic";
    return ctx;
}
''' + dispatcher + "\n  return result;\n}\n" + r'''
int main() {
    for (bool legacy : {false, true}) {
        settings.mqtt.bLegacyMode = legacy;
        for (bool oldLabels : {false, true}) {
            settings.mqtt.bUseLegacyOtTopics = oldLabels;
            for (bool separate : {false, true}) {
                settings.mqtt.bSeparateSources = separate;
                for (unsigned id = 0; id <= 127; ++id) doAutoConfigureMsgid(id, true);
                auto ctx = buildDiscoveryContext(true);
                ctx.device = HaDevice::Sat;
                assert(streamSatSelectDiscovery(0, ctx));
                ctx.device = HaDevice::Gateway;
                assert(streamButtonDiscovery(ctx));
            }
        }
    }
}
'''
        with tempfile.TemporaryDirectory() as directory:
            cpp = Path(directory) / "discovery.cpp"
            executable = Path(directory) / "discovery"
            cpp.write_text(source)
            compilation = subprocess.run([COMPILER, "-std=c++17", str(cpp), "-o", str(executable)],
                                         capture_output=True, text=True)
            if compilation.returncode:
                raise RuntimeError(compilation.stderr)
            output = subprocess.check_output([str(executable)], text=True)
        cls.records = []
        for line in output.splitlines():
            legacy, old_labels, separate, topic, payload = line.split("\t", 4)
            cls.records.append(((legacy, old_labels, separate), topic, json.loads(payload)))

    def test_unique_ids_and_source_variants(self):
        by_mode = {}
        for mode, topic, payload in self.records:
            identity = (topic.split("/")[1], payload["uniq_id"])
            seen = by_mode.setdefault(mode, {})
            self.assertNotIn(identity, seen, f"{mode}: {seen.get(identity)} and {topic}")
            seen[identity] = topic
        for mode, seen in by_mode.items():
            with self.subTest(mode=mode):
                self.assertIn(("sensor", "otgw-test-pic_DHWBurnerStarts"), seen)
                if mode[1] == "1":
                    self.assertIn(("binary_sensor", "otgw-test-pic_lockout_reset"), seen)
                for suffix in ("_boiler", "_thermostat"):
                    self.assertEqual(("sensor", "otgw-test-pic_DHWBurnerStarts" + suffix) in seen,
                                     mode[2] == "1")

    def test_select_and_flow_payloads(self):
        flows = selects = buttons = 0
        for _, topic, payload in self.records:
            if topic.endswith("/sat_heating_system/config"):
                selects += 1
                self.assertEqual(payload["cmd_t"], "OTGW/set/otgw-test/sat/heating_system")
                self.assertEqual(payload["stat_t"], "OTGW/value/otgw-test/sat/heating_system")
                self.assertEqual(payload["options"], ["0", "1", "2", "3"])
            if payload.get("device_class") == "volume_flow_rate":
                flows += 1
                self.assertEqual(payload["unit_of_measurement"], "L/min")
            if topic.endswith("/resetgateway/config"):
                buttons += 1
                self.assertEqual(payload["cmd_t"], "OTGW/set/otgw-test/resetgateway")
                self.assertEqual(payload["payload_press"], "1")
        self.assertGreater(flows, 0)
        self.assertEqual(selects, 8)
        self.assertEqual(buttons, 8)


if __name__ == "__main__":
    unittest.main()
