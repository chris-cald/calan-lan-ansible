#!/usr/bin/env python3
"""Offline contract for the protected vanilla Plex input-bundle initializer."""
import json
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/init_vanilla_plex_bundle.sh"


def run_initializer(bundle: Path, script: Path = SCRIPT) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(script), str(bundle)], capture_output=True, text=True)


def script_with_origin(root: Path, origin: str) -> Path:
    repo = root / "repo"
    script = repo / "scripts/init_vanilla_plex_bundle.sh"
    script.parent.mkdir(parents=True)
    shutil.copy2(SCRIPT, script)
    subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", origin], check=True)
    return script


def test_initializer_creates_private_non_secret_templates() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        bundle = root / "bundle"
        result = run_initializer(bundle, script_with_origin(root, "https://github.com/example/repo.git"))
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
            "flux-deploy-key",
            "flux-deploy-key.pub",
        }
        assert {path.name for path in bundle.iterdir() if path.is_file()} == expected
        for name in expected - {"flux-deploy-key.pub"}:
            assert stat.S_IMODE((bundle / name).stat().st_mode) == 0o600
        assert stat.S_IMODE((bundle / "flux-deploy-key.pub").stat().st_mode) == 0o644
        assert "__REQUIRED__" in (bundle / "talos-bootstrap.tfvars").read_text()
        assert "--ask-become-pass" in (bundle / "README.md").read_text()
        assert "flux-deploy-key" in (bundle / "flux-inputs.yml").read_text()
        assert "ssh://git@github.com/example/repo.git" in (bundle / "flux-inputs.yml").read_text()
        assert "vGPU" not in (bundle / "platform-inputs.yml").read_text()


def test_initializer_refuses_to_overwrite_a_nonempty_bundle() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        bundle = Path(temporary_directory) / "bundle"
        bundle.mkdir()
        (bundle / "keep").write_text("do not overwrite")
        result = run_initializer(bundle)
        assert result.returncode != 0
        assert (bundle / "keep").read_text() == "do not overwrite"


def test_initializer_rejects_relative_symlink_and_writable_parent_paths() -> None:
    relative = subprocess.run([str(SCRIPT), "relative-bundle"], capture_output=True, text=True)
    assert relative.returncode != 0
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        target = root / "target"
        target.mkdir()
        link = root / "bundle-link"
        link.symlink_to(target, target_is_directory=True)
        assert run_initializer(link).returncode != 0
        assert list(target.iterdir()) == []
        unsafe_parent = root / "unsafe"
        unsafe_parent.mkdir()
        unsafe_parent.chmod(0o777)
        assert run_initializer(unsafe_parent / "bundle").returncode != 0


def test_initializer_shell_and_yaml_escapes_generated_paths() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        bundle = root / 'bundle"$(touch pwned)'
        result = run_initializer(bundle)
        assert result.returncode == 0, result.stderr
        sourced = subprocess.run(
            ["bash", "-c", 'source "$1/deployment.env"; printf "%s" "$INVENTORY"', "bash", str(bundle)],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert sourced.returncode == 0, sourced.stderr
        assert sourced.stdout == str(bundle.resolve() / "inventory.ini")
        flux_private_key = next(
            line.split(":", 1)[1].strip()
            for line in (bundle / "flux-inputs.yml").read_text().splitlines()
            if line.startswith("flux_bootstrap_private_key_file:")
        )
        assert json.loads(flux_private_key) == str(bundle.resolve() / "flux-deploy-key")
        assert not (root / "pwned").exists()


def test_initializer_supports_ssh_github_origins() -> None:
    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        bundle = root / "bundle"
        result = run_initializer(bundle, script_with_origin(root, "ssh://git@github.com/example/repo.git"))
        assert result.returncode == 0, result.stderr
        assert 'flux_bootstrap_git_url: "ssh://git@github.com/example/repo.git"' in (bundle / "flux-inputs.yml").read_text()


if __name__ == "__main__":
    test_initializer_creates_private_non_secret_templates()
    test_initializer_refuses_to_overwrite_a_nonempty_bundle()
    test_initializer_rejects_relative_symlink_and_writable_parent_paths()
    test_initializer_shell_and_yaml_escapes_generated_paths()
    test_initializer_supports_ssh_github_origins()
    print("vanilla Plex bundle initializer contract checks passed")
