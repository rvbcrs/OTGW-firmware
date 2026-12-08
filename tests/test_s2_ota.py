"""Verify S2 OTA geometry, lossless packaging and compressed-file lookup."""
import csv
import gzip
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build
from scripts.compact_s2_assets import stageCompactWebAssets


class TestS2Ota(unittest.TestCase):
    def test_partition_bounds_and_build_geometry(self):
        rows = csv.reader(line for line in (ROOT / 'partitions_otgw_s2_ota.csv').read_text().splitlines()
                          if line.strip() and not line.startswith('#'))
        partitions = {row[0].strip(): (int(row[3], 0), int(row[4], 0)) for row in rows}
        end = 0x9000
        for offset, size in partitions.values():
            self.assertGreaterEqual(offset, end)
            end = offset + size
        self.assertEqual(end, 4 * 1024 * 1024)
        self.assertEqual(partitions['app0'], (0x10000, 0x1B0000))
        self.assertEqual(partitions['app1'], (0x1C0000, 0x1B0000))
        self.assertEqual(partitions['spiffs'], (0x370000, 0x90000))
        self.assertNotIn('coredump', partitions)
        config = build.TARGETS['esp32-s2-classic']
        self.assertEqual(config['app_size'], partitions['app0'][1])
        self.assertEqual(int(config['fs_offset'], 0), partitions['spiffs'][0])
        self.assertEqual(config['fs_size'], partitions['spiffs'][1])
        self.assertEqual(build.TARGETS['esp32-classic']['fs_size'], 0x180000)

    def test_full_web_payloads_round_trip_and_plain_pic(self):
        source = ROOT / 'src/OTGW-firmware/data'
        with tempfile.TemporaryDirectory() as directory:
            packed = stageCompactWebAssets(source, Path(directory) / 'assets')
            first = {str(p.relative_to(packed)): p.read_bytes() for p in packed.rglob('*') if p.is_file()}
            for original in source.rglob('*'):
                if not original.is_file():
                    continue
                relative = original.relative_to(source)
                if 'pic16f88' in relative.parts:
                    self.assertFalse((packed / relative).exists())
                    continue
                raw = original.read_bytes()
                if original.suffix in ('.html', '.js', '.css', '.json', '.svg'):
                    self.assertEqual(gzip.decompress((packed / (str(relative) + '.gz')).read_bytes()), raw)
                    self.assertFalse((packed / relative).exists())
                else:
                    self.assertEqual((packed / relative).read_bytes(), raw)
            stageCompactWebAssets(source, packed)
            second = {str(p.relative_to(packed)): p.read_bytes() for p in packed.rglob('*') if p.is_file()}
            self.assertEqual(first, second)
            for path in ('index.html.gz', 'v2.html.gz', 'FSexplorer.html.gz', 'pic16f1847/gateway.hex'):
                self.assertIn(path, first)

    @unittest.skipUnless(shutil.which('c++'), 'C++17 compiler required')
    def test_real_file_guard_and_bounded_gzip_fallback(self):
        source = (ROOT / 'src/OTGW-firmware/webServerCompat.h').read_text()
        start = source.index('inline bool webFileExists(')
        helper = source[start:source.index('\n}\n', start) + 3]
        for compact in (0, 1):
            with self.subTest(compact=compact), tempfile.TemporaryDirectory() as directory:
                cpp = Path(directory) / 'lookup.cpp'
                executable = Path(directory) / 'lookup'
                cpp.write_text('''#include <cassert>
#include <cstdio>
#include <set>
#include <string>
#define PSTR(s) s
#define snprintf_P snprintf
''' + f'#define HAS_COMPACT_WEB_ASSETS {compact}\n' + '''
struct {
    std::set<std::string> paths;
    bool exists(const char* path) { return paths.count(path); }
} LittleFS;
''' + helper + '''
int main() {
    LittleFS.paths = {"/index.html", "/v2.html.gz"};
    assert(webFileExists("/index.html"));
    assert(webFileExists("/v2.html") == bool(HAS_COMPACT_WEB_ASSETS));
    assert(!webFileExists("/absent.html"));
    std::string longPath(127, 'x');
    LittleFS.paths.insert(longPath + ".gz");
    assert(!webFileExists(longPath.c_str()));
}
''')
                subprocess.run(['c++', '-std=c++17', str(cpp), '-o', str(executable)], check=True)
                subprocess.run([str(executable)], check=True)


if __name__ == '__main__':
    unittest.main()
