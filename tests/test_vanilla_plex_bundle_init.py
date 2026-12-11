#!/usr/bin/env python3
"""Offline contract for the protected vanilla Plex input-bundle initializer."""
from pathlib import Path
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/init_vanilla_plex_bundle.sh"


def test_initializer_creates_private_non_secret_templates() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        bundle = Path(temporary_directory) / "bundle"
        result = subprocess.run([str(SCRIPT), str(bundle)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert stat.S_IMODE(bundle.stat().st_mode) == 0o700
        expected = {
            "README.md",
            "inventory.ini",
            "platform-inputs.yml",
            "talos-bootstrap.tfvars",
            "flux-inputs.yml",
            "talos-flux.tfvars",
            "deployment.env",
        }
        assert {path.name for path in bundle.iterdir() if path.is_file()} == expected
        for name in expected:
            assert stat.S_IMODE((bundle / name).stat().st_mode) == 0o600
        assert "__REQUIRED__" in (bundle / "talos-bootstrap.tfvars").read_text()
        assert "--ask-become-pass" in (bundle / "README.md").read_text()
        assert "vGPU" not in (bundle / "platform-inputs.yml").read_text()


def test_initializer_refuses_to_overwrite_a_nonempty_bundle() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        bundle = Path(temporary_directory) / "bundle"
        bundle.mkdir()
        (bundle / "keep").write_text("do not overwrite")
        result = subprocess.run([str(SCRIPT), str(bundle)], capture_output=True, text=True)
        assert result.returncode != 0
        assert (bundle / "keep").read_text() == "do not overwrite"


def test_initializer_rejects_relative_and_symlink_paths() -> None:
    relative = subprocess.run([str(SCRIPT), "relative-bundle"], capture_output=True, text=True)
    assert relative.returncode != 0
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        target = root / "target"
        target.mkdir()
        link = root / "bundle-link"
        link.symlink_to(target, target_is_directory=True)
        result = subprocess.run([str(SCRIPT), str(link)], capture_output=True, text=True)
        assert result.returncode != 0
        assert list(target.iterdir()) == []


def test_initializer_shell_escapes_generated_paths() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        bundle = root / 'bundle"$(touch pwned)'
        result = subprocess.run([str(SCRIPT), str(bundle)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        sourced = subprocess.run(
            ["bash", "-c", 'source "$1/deployment.env"; printf "%s" "$INVENTORY"', "bash", str(bundle)],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert sourced.returncode == 0, sourced.stderr
        assert sourced.stdout == str(bundle / "inventory.ini")
        assert not (root / "pwned").exists()


if __name__ == "__main__":
    test_initializer_creates_private_non_secret_templates()
    test_initializer_refuses_to_overwrite_a_nonempty_bundle()
    test_initializer_rejects_relative_and_symlink_paths()
    test_initializer_shell_escapes_generated_paths()
    print("vanilla Plex bundle initializer contract checks passed")
