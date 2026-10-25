#!/usr/bin/env python3
"""Offline contract for the default Talos QEMU-agent ISO resolver."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "resolve_talos_iso.py"


def module():
    spec = importlib.util.spec_from_file_location("talos_iso", SCRIPT)
    assert spec and spec.loader
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class TalosIsoResolverTests(unittest.TestCase):
    def test_factory_url_uses_qemu_agent_serial_console_schematic(self) -> None:
        value = module()
        url = value.factory_iso_url("v1.14.4")
        self.assertEqual(value.QEMU_AGENT_SERIAL_SCHEMATIC, "18f97ad95b3a8f71048b7500756d65413db4bfdbe38dc71ccc1415770af06a33")
        self.assertIn(value.QEMU_AGENT_SERIAL_SCHEMATIC, url)
        self.assertTrue(url.endswith("/metal-amd64.iso"))

    def test_explicit_file_is_copied_and_recorded(self) -> None:
        value = module()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "input.iso", root / "output.iso"
            source.write_bytes(b"talos")
            record = value.resolve(output, source, None, lambda _: b"")
            self.assertEqual(output.read_bytes(), b"talos")
            self.assertEqual(record["source"], "file")
            self.assertEqual(len(record["sha256"]), 64)

    def test_latest_version_is_resolved_before_download(self) -> None:
        value = module()
        seen = []
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output.iso"
            record = value.resolve(output, None, None, lambda url: seen.append(url) or (b'{"tag_name":"v1.14.4"}' if url == value.LATEST_URL else b"talos"))
            self.assertEqual(record["version"], "v1.14.4")
            self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
