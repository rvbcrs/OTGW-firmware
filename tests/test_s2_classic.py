#!/usr/bin/env python3
"""TASK-1188: verify Classic pins, non-BLE behavior, reporting and PSRAM buffers.

Run: python3 tests/test_s2_classic.py
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
COMPILER = shutil.which("c++")


@unittest.skipUnless(COMPILER, "A C++17 host compiler is required")
class TestClassicBoards(unittest.TestCase):
    def test_socket_pins_and_non_ble_linkage(self):
        platform = (REPO_ROOT / "src/libraries/Platform/src/platform_esp32.h").read_text()
        start = platform.index("inline void platformChipModelEstimate(")
        model_shim = platform[start:platform.index("\n}\n", start) + 3]
        mqtt = (REPO_ROOT / "src/OTGW-firmware/MQTTstuff.ino").read_text()
        start = mqtt.index("static void mqttJsonEscape(const char* src, char* dst, size_t dstSize)\n{")
        self.assertLess(start, mqtt.index("#if HAS_SAT_BLE"), "Device discovery needs escaping without BLE")
        json_escape = mqtt[start:mqtt.index("\n}\n", start) + 3]
        sketch = (REPO_ROOT / "src/OTGW-firmware/OTGW-firmware.ino").read_text()
        start = sketch.index("#if HAS_PIC && !HAS_RUNTIME_HW_DETECT", sketch.index("void setup()"))
        uart_setup = sketch[start:sketch.index("#if HAS_RUNTIME_HW_DETECT", start)]
        serial = (REPO_ROOT / "src/libraries/OTGWSerial/OTGWSerial.cpp").read_text()
        start = serial.index("OTGWSerial::OTGWSerial(")
        constructor = serial[start:serial.index("\nint OTGWSerial::available()", start)]
        constructor = constructor.replace("OTGWSerial::OTGWSerial", "SerialBoot::SerialBoot")
        pins = ("PIN_I2C_SCL", "PIN_I2C_SDA", "PIN_BUTTON", "PIN_PIC_RST",
                "PIN_LED1", "PIN_LED2", "PIN_PIC_RX", "PIN_PIC_TX")
        for s2, expected in ((1, (35, 33, 18, 7, 16, 5, 37, 39)),
                             (0, (36, 35, 18, 12, 16, 4, 44, 43))):
            with self.subTest(s2=s2), tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / "classic.cpp"
                executable = Path(directory) / "classic"
                (Path(directory) / "sdkconfig.h").write_text(
                    f"#define CONFIG_IDF_TARGET_ESP32S2 {s2}\n"
                    f"#define CONFIG_IDF_TARGET_ESP32S3 {1 - s2}\n"
                )
                assertions = "\n".join(
                    f'static_assert({pin} == {value}, "{pin} socket mapping");'
                    f'static_assert({pin} != 19 && {pin} != 20, "{pin} uses USB");'
                    for pin, value in zip(pins, expected)
                )
                source.write_text('''#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#define ESP32 1
#define BOARD_NODOSHOP_ESP32_CLASSIC 1
#include "boards.h"
static_assert(HAS_PIC == 1 && HAS_DIRECT_OT == 0, "Classic uses PIC");
static_assert(HAS_RUNTIME_HW_DETECT == 0, "Classic is a fixed board");
static_assert(HAS_SAT_BLE == !CONFIG_IDF_TARGET_ESP32S2, "BLE capability");
static_assert(HAS_PSRAM_BUFFERS == CONFIG_IDF_TARGET_ESP32S2, "PSRAM buffer capability");
''' + assertions + '''
#define PSTR(s) s
#define snprintf_P std::snprintf
#define strlcpy(dst, src, len) std::snprintf(dst, len, "%s", src)
struct {
  uint32_t psram = 2UL * 1024 * 1024;
  uint32_t getPsramSize() { return psram; }
  uint32_t getFlashChipSize() { return 4UL * 1024 * 1024; }
  const char* getChipModel() { return "ESP32-S2"; }
} ESP;
''' + model_shim + json_escape + '''
#define SERIAL_8N1 1
static bool applicationStarted = false;
static char fwversion[16];
struct HardwareSerial {
  int calls = 0, rx = -1, tx = -1;
  HardwareSerial(int uart) { assert(uart == 0); }
  void begin(unsigned long baud, int config, int rxPin = -1, int txPin = -1) {
    assert(baud == 9600 && config == SERIAL_8N1);
    rx = rxPin; tx = txPin; ++calls;
  }
};
struct SerialBoot : HardwareSerial {
  int _reset, _led, _version_pos = -1, resetCalls = 0;
  SerialBoot(int resetPin, int progressLed, int rxPin, int txPin);
  void resetPic() { assert(applicationStarted); ++resetCalls; }
};
''' + constructor + '''
static bool consoleMuted = false;
void platformMuteUart0Console() { consoleMuted = true; }
struct {
  int rx = 44, tx = 43;
  unsigned long baud = 9600;
  int calls = 0;
  void begin(unsigned long rate, int config, int rxPin, int txPin) {
    assert(consoleMuted);
    assert(rate == 9600 && config == SERIAL_8N1);
    rx = rxPin;
    tx = txPin;
    ++calls;
  }
} OTGWSerial;
void restorePicUart() {
''' + uart_setup + '''
}
''' + r'''
#if !HAS_SAT_BLE
#define F(s) s
struct JsonEmit {
  int fields = 0;
  template <typename... Args> void field(Args&&...) { ++fields; }
};
struct SATRuntimeSection {};
#include "SATble.ino"
#endif
int main() {
  SerialBoot serial(PIN_PIC_RST, PIN_LED2, PIN_PIC_RX, PIN_PIC_TX);
  assert(serial.calls == 0 && serial.resetCalls == 0);
  applicationStarted = true;
  serial.begin(9600, SERIAL_8N1, PIN_PIC_RX, PIN_PIC_TX);
  assert(serial.rx == PIN_PIC_RX && serial.tx == PIN_PIC_TX);
  serial.resetPic();
  assert(serial.resetCalls == 1);
  restorePicUart();
  assert(OTGWSerial.calls == 1);
  assert(OTGWSerial.baud == 9600);
  assert(OTGWSerial.rx == PIN_PIC_RX && OTGWSerial.tx == PIN_PIC_TX);
  char model[32];
  platformChipModelEstimate(model, sizeof(model));
#if CONFIG_IDF_TARGET_ESP32S3
  assert(std::strcmp(model, "ESP32-S3FH4R2") == 0);
  ESP.psram = 0;
  platformChipModelEstimate(model, sizeof(model));
  assert(std::strcmp(model, "ESP32-S3FN4") == 0);
#else
  assert(std::strcmp(model, "ESP32-S2") == 0);
#endif
  char small[4];
  platformChipModelEstimate(small, sizeof(small));
  assert(std::strcmp(small, "ESP") == 0);
  char escaped[64];
  mqttJsonEscape("a\"b\\c\n\t\x01", escaped, sizeof(escaped));
  assert(std::strcmp(escaped, "a\\\"b\\\\c\\u000a\\u0009\\u0001") == 0);
  mqttJsonEscape(nullptr, escaped, sizeof(escaped));
  assert(escaped[0] == '\0');
  mqttJsonEscape("ignored", nullptr, 0);
  char exact[7];
  mqttJsonEscape("\n", exact, sizeof(exact));
  assert(std::strcmp(exact, "\\u000a") == 0);
  mqttJsonEscape("\n", exact, 6);
  assert(exact[0] == '\0');
  mqttJsonEscape("\\", exact, 3);
  assert(std::strcmp(exact, "\\\\") == 0);
  mqttJsonEscape("\\", exact, 2);
  assert(exact[0] == '\0');
  char bounded[3] = {'x', 'Y', 'Z'};
  mqttJsonEscape("abc", bounded, 2);
  assert(std::strcmp(bounded, "a") == 0 && bounded[2] == 'Z');
  mqttJsonEscape("ignored", bounded, 0);
  assert(std::strcmp(bounded, "a") == 0 && bounded[2] == 'Z');
#if !HAS_SAT_BLE
  JsonEmit json;
  SATRuntimeSection sat;
  satBLEInit();
  satBLELoop();
  satBLEUpdateState();
  satBLEPublishMQTT();
  satBLESendStatusJSON(json, sat, true);
  assert(!satBLEFailoverActive());
  assert(json.fields == 0);
#endif
}
''', encoding="utf-8")
                subprocess.run([
                    COMPILER, "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I", directory,
                    "-I", str(REPO_ROOT / "src/libraries/Platform/src"),
                    "-I", str(REPO_ROOT / "src/OTGW-firmware"),
                    str(source), "-o", str(executable),
                ], check=True, timeout=30)
                subprocess.run([str(executable)], check=True, timeout=10)

    def test_queue_payload_allocation_and_failure(self):
        platform = (REPO_ROOT / "src/libraries/Platform/src/platform_esp32.h").read_text()
        # Load the platform header's own capability includes before any app header.
        prefix = platform[platform.index("#ifndef PLATFORM_ESP32_H"):
                          platform.index("// ---- Core ESP32 libraries")]
        start = platform.index("inline void platformConfigureHeap(")
        configure_heap = platform[start:platform.index("\n}\n", start) + 3]
        start = platform.index("inline PlatformQueue platformQueueCreate(")
        shim = platform[start:platform.index("\n}\n", start) + 3]
        for external in (0, 1):
            with self.subTest(external=external), tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / "queue.cpp"
                executable = Path(directory) / "queue"
                (Path(directory) / "sdkconfig.h").write_text(
                    f"#define CONFIG_IDF_TARGET_ESP32S2 {external}\n"
                    f"#define CONFIG_IDF_TARGET_ESP32S3 {1 - external}\n")
                source.write_text('''#include <cassert>
#include <cstdint>
#include <cstdlib>
using UBaseType_t = unsigned;
struct StaticQueue_t { int state; };
using PlatformQueue = StaticQueue_t*;
#define MALLOC_CAP_INTERNAL 1
#define MALLOC_CAP_8BIT 2
static bool failControl = false, failQueue = false;
static int internalCalls = 0, externalCalls = 0, dynamicCalls = 0;
static size_t payloadBytes = 0;
static size_t heapThreshold = 4096;
bool psramFound() { return true; }
void heap_caps_malloc_extmem_enable(size_t limit) { heapThreshold = limit; }
static StaticQueue_t dynamicQueue;
void* heap_caps_calloc(size_t n, size_t size, unsigned caps) {
  assert(n == 1 && size == sizeof(StaticQueue_t));
  assert(caps == (MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
  ++internalCalls;
  return failControl ? nullptr : calloc(n, size);
}
void* platformExternalRamCalloc(size_t bytes) {
  ++externalCalls; payloadBytes = bytes;
  return calloc(1, bytes);
}
PlatformQueue xQueueCreateStatic(unsigned length, unsigned itemSize,
                                uint8_t* storage, StaticQueue_t* control) {
  assert(length == 16 && itemSize == 516);
  assert(payloadBytes == 8256 && storage && control);
  if (failQueue) return nullptr;
  free(storage);
  return control;
}
PlatformQueue xQueueCreate(unsigned length, unsigned itemSize) {
  assert(length == 16 && itemSize == 516);
  ++dynamicCalls;
  return &dynamicQueue;
}
''' + f"#define EXPECT_EXTERNAL {external}\n" + '''
#define ESP32 1
#define BOARD_NODOSHOP_ESP32_CLASSIC 1
''' + prefix + "\n#endif\n" + configure_heap + shim + '''
int main() {
  platformConfigureHeap();
  assert(heapThreshold == (EXPECT_EXTERNAL ? 0u : 4096u));
  PlatformQueue queue = platformQueueCreate(16, 516);
#if EXPECT_EXTERNAL
  assert(queue && internalCalls == 1 && externalCalls == 1 && dynamicCalls == 0);
  free(queue);
  failControl = true;
  assert(platformQueueCreate(16, 516) == nullptr);
  assert(externalCalls == 1);
  failControl = false; failQueue = true;
  assert(platformQueueCreate(16, 516) == nullptr);
  assert(externalCalls == 2 && dynamicCalls == 0);
#else
  assert(queue == &dynamicQueue && dynamicCalls == 1);
  assert(internalCalls == 0 && externalCalls == 0);
#endif
}
''')
                subprocess.run([COMPILER, "-std=c++17", "-Wall", "-Wextra", "-Werror",
                                "-I", directory,
                                "-I", str(REPO_ROOT / "src/libraries/Platform/src"),
                                str(source), "-o", str(executable)], check=True, timeout=30)
                subprocess.run([str(executable)], check=True, timeout=10)

    def test_request_body_keeps_capacity_and_owner_with_lazy_psram(self):
        web = (REPO_ROOT / "src/OTGW-firmware/webServerCompat.h").read_text()
        start = web.index("#ifndef WEB_BODY_MAX_LEN")
        capture = web[start:web.index("//=====[ Request-lifecycle helpers", start)]
        start = web.index("inline bool hasBodyCompat()")
        accessors = web[start:web.index("// F()-keyed overloads", start)]
        for psram in (0, 1):
            with self.subTest(psram=psram), tempfile.TemporaryDirectory() as directory:
                source = Path(directory) / "body.cpp"
                executable = Path(directory) / "body"
                source.write_text('''#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
''' + f"#define HAS_PSRAM_BUFFERS {psram}\n" + '''
unsigned allocations = 0;
void* platformExternalRamCalloc(size_t size) {
  ++allocations;
  void* data = std::calloc(1, size);
  assert(data);
  return data;
}
''' + capture + '''
WebRequestBody g_requestBody{};
struct Request {
  size_t length = 0;
  size_t contentLength() const { return length; }
};
Request* currentRequest = nullptr;
''' + accessors + '''
int main() {
  assert(std::strcmp(bodyCompat(), "") == 0);
  Request request;
  currentRequest = &request;
  assert(std::strcmp(bodyCompat(), "") == 0);
  assert(allocations == 0);
#if HAS_PSRAM_BUFFERS
  static_assert(sizeof(WebRequestBody) < WEB_BODY_MAX_LEN);
  assert(g_requestBody.data == nullptr);
#else
  static_assert(sizeof(g_requestBody.data) == WEB_BODY_MAX_LEN);
#endif
  request.length = 11;
  webCaptureBody(&request, reinterpret_cast<const uint8_t*>("hello"), 5, 0, 11);
  webCaptureBody(&request, reinterpret_cast<const uint8_t*>(" world"), 6, 5, 11);
  assert(std::strcmp(bodyCompat(), "hello world") == 0);
  assert(g_requestBody.len == 11);
  assert(allocations == HAS_PSRAM_BUFFERS);
  request.length = 0;
  assert(!hasBodyCompat());
  assert(std::strcmp(bodyCompat(), "") == 0);
  Request other;
  other.length = 11;
  currentRequest = &other;
  assert(!hasBodyCompat());
  currentRequest = &request;
  std::string large(WEB_BODY_MAX_LEN * 2, 'x');
  request.length = large.size();
  webCaptureBody(&request, reinterpret_cast<const uint8_t*>(large.data()), large.size(), 0, large.size());
  assert(g_requestBody.len == WEB_BODY_MAX_LEN - 1);
  assert(std::strlen(bodyCompat()) == WEB_BODY_MAX_LEN - 1);
  assert(bodyCompat()[WEB_BODY_MAX_LEN - 1] == 0);
  webCaptureBody(&request, reinterpret_cast<const uint8_t*>("ignored"), 7, large.size(), large.size() + 7);
  assert(g_requestBody.len == WEB_BODY_MAX_LEN - 1);
  assert(allocations == HAS_PSRAM_BUFFERS);
#if HAS_PSRAM_BUFFERS
  std::free(g_requestBody.data);
#endif
}
''', encoding="utf-8")
                subprocess.run([
                    COMPILER, "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    str(source), "-o", str(executable),
                ], check=True, timeout=30)
                subprocess.run([str(executable)], check=True, timeout=10)

    def test_sat_buffers_allocate_once_after_first_access(self):
        cycles = (REPO_ROOT / "src/OTGW-firmware/SATcycles.ino").read_text()
        types = (REPO_ROOT / "src/OTGW-firmware/SATtypes.h").read_text()
        platform = (REPO_ROOT / "src/libraries/Platform/src/platform_esp32.h").read_text()

        def block(text, marker, end):
            start = text.index(marker)
            return text[start:text.index(end, start) + len(end)]

        declarations = "\n".join((
            block(types, "enum SATCycleClass ", "\n};"),
            block(types, "enum SATCycleKind ", "\n};"),
            block(types, "struct SATWindowRecord {", "\n};"),
            block(cycles, "struct SATDailyBucket {", "\n};"),
            block(cycles, "struct SATCycleRecord {", "\n};"),
        ))
        constants = "\n".join(line for line in cycles.splitlines()
                              if line.startswith("static const uint8_t")
                              and any(name in line for name in
                                      ("SAT_CYCLE_HISTORY_SIZE", "SAT_DAILY_BUCKETS")))
        buffers = block(cycles, "#if HAS_PSRAM_BUFFERS\nstruct SATCycleBuffers", "\n#endif")
        allocator = block(platform, "inline void* platformExternalRamCalloc(", "\n}\n")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sat_buffers.cpp"
            executable = Path(directory) / "sat_buffers"
            (Path(directory) / "sdkconfig.h").write_text("#define CONFIG_IDF_TARGET_ESP32S2 1\n")
            source.write_text('''#include <cassert>
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <thread>
#define ESP32 1
#define BOARD_NODOSHOP_ESP32_CLASSIC 1
#include "boards.h"
std::atomic<unsigned> allocations{0};
bool failAllocation = false;
void* ps_calloc(size_t count, size_t bytes) {
  ++allocations;
  return failAllocation ? nullptr : std::calloc(count, bytes);
}
#define abort() throw 1
''' + allocator + '''
#undef abort
''' + "\n".join((constants, declarations, buffers)) + '''
int main() {
  static_assert(HAS_PSRAM_BUFFERS == 1);
  static_assert(sizeof(SATCycleBuffers) == 25224, "Full SAT buffer capacity");
  static_assert(sizeof(_win4h) == sizeof(SATWindowRecord) * SAT_WIN4H_SIZE);
  static_assert(sizeof(_flow_samples) == sizeof(float) * SAT_FLOW_SAMPLE_SIZE);
  static_assert(sizeof(_tail_samples) == sizeof(float) * SAT_TAIL_SAMPLE_SIZE);
  static_assert(sizeof(_daily) == sizeof(SATDailyBucket) * SAT_DAILY_BUCKETS);
  static_assert(sizeof(_cycleHistory) == sizeof(SATCycleRecord) * SAT_CYCLE_HISTORY_SIZE);
  static_assert(sizeof(_hcr_dailyMedian) == sizeof(float) * HCR_DAYS);
  static_assert(sizeof(_hcr_samples) == sizeof(float) * HCR_INTRADAY_SIZE);
  assert(allocations == 0); // sizeof must not allocate before Arduino initializes.
  failAllocation = true;
  bool aborted = false;
  try { platformExternalRamCalloc(16); } catch (int) { aborted = true; }
  assert(aborted && allocations == 1);
  failAllocation = false;
  allocations = 0;
  SATCycleBuffers* instances[8]{};
  std::thread threads[8];
  for (unsigned i = 0; i < 8; ++i) {
    threads[i] = std::thread([&, i] { instances[i] = &satCycleBuffers(); });
  }
  for (auto& thread : threads) thread.join();
  assert(allocations == 1);
  for (auto* instance : instances) assert(instance == instances[0]);
  auto& storage = *instances[0];
  const auto* raw = reinterpret_cast<const unsigned char*>(&storage);
  for (size_t i = 0; i < sizeof(storage); ++i) assert(raw[i] == 0);
  _hcr_dailyMedian[HCR_DAYS - 1] = 7.0f; // HCR load can precede cycle init.
  _hcr_samples[HCR_INTRADAY_SIZE - 1] = 9.0f;
  _win4h[SAT_WIN4H_SIZE - 1].endMs = 42;
  std::memset(_win4h, 0, sizeof(_win4h));
  assert(_win4h[SAT_WIN4H_SIZE - 1].endMs == 0);
  assert(_hcr_dailyMedian[HCR_DAYS - 1] == 7.0f);
  assert(_hcr_samples[HCR_INTRADAY_SIZE - 1] == 9.0f);
  assert(allocations == 1);
}
''', encoding="utf-8")
            subprocess.run([
                COMPILER, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pthread",
                "-I", directory,
                "-I", str(REPO_ROOT / "src/libraries/Platform/src"),
                str(source), "-o", str(executable),
            ], check=True, timeout=30)
            subprocess.run([str(executable)], check=True, timeout=10)


if __name__ == "__main__":
    unittest.main()
