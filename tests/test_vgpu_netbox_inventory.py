#!/usr/bin/env python3
"""Offline contract for NetBox-first vGPU host resolution."""

import json
import os
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "vgpu-e2e-runbook.sh"


class _NetBoxHandler(BaseHTTPRequestHandler):
    authorization: str | None = None
    user_agent: str | None = None

    def do_GET(self) -> None:  # noqa: N802
        type(self).authorization = self.headers.get("Authorization")
        type(self).user_agent = self.headers.get("User-Agent")
        if self.path.startswith("/api/dcim/devices/"):
            body = {
                "count": 1,
                "results": [
                    {
                        "name": "pve-836-01",
                        "status": {"value": "active"},
                        "primary_ip4": {"address": "192.0.2.10/24"},
                    }
                ],
            }
            encoded = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
            return
        self.send_error(404)

    def log_message(self, *_: object) -> None:
        pass


class _ForbiddenNetBoxHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        self.send_error(403)

    def log_message(self, *_: object) -> None:
        pass


class VgpuNetBoxInventoryTests(unittest.TestCase):
    def test_wrapper_uses_netbox_target_and_generated_inventory(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _NetBoxHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                temp = Path(directory)
                env_file = self._environment(
                    temp,
                    f"http://127.0.0.1:{server.server_port}",
                    "",
                    "",
                )
                result = subprocess.run(
                    ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                    cwd=ROOT,
                    env=os.environ,
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertIn("Using NetBox inventory for pve-836-01", result.stdout)
                inventory = temp / "state" / "inventory" / "netbox-proxmox-vgpu.ini"
                self.assertEqual(
                    inventory.read_text(),
                    "[all]\npve-836-01 ansible_host=192.0.2.10\n",
                )
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_wrapper_reports_safe_netbox_http_status_before_fallback(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _ForbiddenNetBoxHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                temp = Path(directory)
                env_file = self._environment(
                    temp,
                    f"http://127.0.0.1:{server.server_port}",
                    "pve-836-01",
                    "pve-836-01",
                )
                result = subprocess.run(
                    ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                    cwd=ROOT,
                    env=os.environ,
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertIn("NetBox resolution failed (HTTP 403); using protected local inventory", result.stdout)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_wrapper_uses_bearer_authentication_for_netbox_v2_token(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _NetBoxHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                temp = Path(directory)
                token = "nbt_key.plaintext"
                env_file = self._environment(
                    temp,
                    f"http://127.0.0.1:{server.server_port}",
                    "",
                    "",
                    token=token,
                )
                result = subprocess.run(
                    ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                    cwd=ROOT,
                    env=os.environ,
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertEqual(_NetBoxHandler.authorization, f"Bearer {token}")
                self.assertEqual(_NetBoxHandler.user_agent, "calan-netbox-vgpu-inventory/1")
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_wrapper_falls_back_when_netbox_is_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            fallback = temp / "fallback.ini"
            fallback.write_text("[all]\npve-836-01\n")
            env_file = self._environment(
                temp,
                "http://127.0.0.1:1",
                "pve-836-01",
                "pve-836-01",
                fallback,
            )
            result = subprocess.run(
                ["bash", SCRIPT, "--env", str(env_file), "--collect-inputs", "--non-interactive"],
                cwd=ROOT,
                env=os.environ,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("NetBox resolution failed (unavailable); using protected local inventory", result.stdout)

    @staticmethod
    def _environment(
        temp: Path,
        netbox_url: str,
        ssh_target: str,
        node_name: str,
        inventory: Path | None = None,
        token: str = "protected-token",
    ) -> Path:
        inventory = inventory or temp / "fallback.ini"
        inventory.write_text("[all]\npve-836-01\n")
        for name in ("host.yml", "unlock.yml", "mdev.yml", "compat.yml", "vgpu.tfvars"):
            (temp / name).write_text("existing\n")
        env_file = temp / "runbook.env"
        env_file.write_text(
            f"export REPO={ROOT}\n"
            f"export VGPU_PRIVATE_DIR={temp / 'state'}\n"
            f"export VGPU_COMPAT_MANIFEST={temp / 'compat.yml'}\n"
            f"export PROXMOX_VGPU_INVENTORY={inventory}\n"
            f"export PROXMOX_VGPU_HOST_VARS={temp / 'host.yml'}\n"
            f"export PROXMOX_VGPU_UNLOCK_VARS={temp / 'unlock.yml'}\n"
            f"export PROXMOX_VGPU_MDEV_VARS={temp / 'mdev.yml'}\n"
            f"export VGPU_TFVARS={temp / 'vgpu.tfvars'}\n"
            f"export NETBOX_URL={netbox_url}\n"
            f"export NETBOX_TOKEN={token}\n"
            "export NETBOX_PROXMOX_DEVICE=pve-836-01\n"
            f"export PROXMOX_SSH_TARGET={ssh_target}\n"
            f"export PROXMOX_VGPU_NODE={node_name}\n"
        )
        return env_file


if __name__ == "__main__":
    unittest.main()
