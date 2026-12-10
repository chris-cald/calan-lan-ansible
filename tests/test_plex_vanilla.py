#!/usr/bin/env python3
"""Offline contract for the baseline Plex Flux workload."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "kubernetes/clusters/talos/apps/plex"


def test_baseline_plex_is_bounded_and_has_no_vgpu_dependency() -> None:
    manifests = "\n".join(path.read_text() for path in APP.glob("*.yaml"))
    for forbidden in (
        "nvidia.com/gpu",
        "runtimeClassName:",
        "nodeSelector:",
        "tolerations:",
        "NVIDIA_",
        "hostPath:",
    ):
        assert forbidden not in manifests

    kustomization = (APP / "kustomization.yaml").read_text()
    apps = (ROOT / "kubernetes/clusters/talos/apps.yaml").read_text()
    assert "pvc.yaml" not in kustomization
    assert re.search(r"name: plex\n.*?prune: false", apps, re.DOTALL)

    deployment = (APP / "deployment.yaml").read_text()
    assert "requests:\n              cpu: 250m\n              ephemeral-storage: 1Gi\n              memory: 512Mi" in deployment
    assert "limits:\n              cpu: 2\n              ephemeral-storage: 4Gi\n              memory: 4Gi" in deployment
    assert "emptyDir:\n            sizeLimit: 4Gi" in deployment
    assert re.search(r"image: plexinc/pms-docker@sha256:[0-9a-f]{64}$", deployment, re.MULTILINE)


if __name__ == "__main__":
    test_baseline_plex_is_bounded_and_has_no_vgpu_dependency()
    print("vanilla Plex contract checks passed")
