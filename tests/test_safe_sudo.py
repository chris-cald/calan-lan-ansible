#!/usr/bin/env python3
"""Offline contract for the safe-sudo dispatcher role."""

from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_dispatcher_is_default_disabled_and_sudoers_only_runs_it() -> None:
    defaults = read("roles/safe_sudo/defaults/main.yml")
    policy = read("roles/safe_sudo/templates/safe-sudo.sudoers.j2")
    assert "safe_sudo_enabled: false" in defaults
    assert "NOPASSWD: SAFE_SUDO" in policy
    assert "safe_sudo_dispatcher_path" in policy


def test_pvesh_get_is_a_narrow_dispatcher_capability() -> None:
    dispatcher = read("roles/safe_sudo/files/safe-sudo")
    assert "pvesh-get)" in dispatcher
    assert 'exec "$PVESH" get "$endpoint"' in dispatcher
    assert 'pvesh endpoint is not whitelisted' in dispatcher
    assert "/cluster/resources" in dispatcher


def test_talos_template_qm_capabilities_are_fixed_and_narrow() -> None:
    dispatcher = read("roles/safe_sudo/files/safe-sudo")
    assert "qm-nextid)" not in dispatcher
    assert "/cluster/nextid" in dispatcher
    assert "qm-create-talos-template)" in dispatcher
    assert "qm-set-talos-disk)" in dispatcher
    assert "qm-set-talos-efi)" in dispatcher
    assert 'exec "$QM" set "$vmid" --efidisk0 "$storage:0,efitype=4m,pre-enrolled-keys=0"' in dispatcher
    assert "qm-install-talos-iso)" in dispatcher
    assert "qm-set-talos-installer)" in dispatcher
    assert "qm-set-talos-disk-boot)" in dispatcher
    assert 'exec "$QM" set "$1" --boot "order=scsi0;ide2"' in dispatcher
    assert "qm-cold-reboot)" in dispatcher
    assert '"$QM" stop "$1" --overrule-shutdown 1 --timeout 30' in dispatcher
    assert 'exec "$QM" start "$1"' in dispatcher
    assert "qm-template)" in dispatcher
    assert "qm-verify-talos-template)" in dispatcher
    assert '"$config" == *"scsihw: virtio-scsi-pci"*' in dispatcher
    assert "qm-create-talos-template requires VM ID and name" in dispatcher
    assert 'exec "$QM" create "$vmid" --name "$name" --cores 2 --memory 4096 --machine q35 --bios ovmf --agent enabled=1 --serial0 socket --vga serial0 --scsihw virtio-scsi-pci' in dispatcher
    assert "qm-get-config)" in dispatcher
    assert 'exec "$QM" config "$1"' in dispatcher
    assert "qm-verify-talos-vm)" in dispatcher
    assert '"$config" == *"bios: ovmf"*' in dispatcher
    assert '"$config" == *"memory: 4096"*' in dispatcher
    assert "qm-verify-talos-disk-boot)" in dispatcher
    assert '"$config" == *"boot: order=scsi0;ide2"* && "$config" == *"scsihw: virtio-scsi-pci"*' in dispatcher
    assert "qm-guest-agent-network)" in dispatcher
    assert 'exec "$QM" agent "$1" network-get-interfaces' in dispatcher
    assert "host-shortname)" in dispatcher
    assert "host-kernel-release)" in dispatcher
    assert "host-pve-version)" in dispatcher
    assert "mdevctl-list-parents)" in dispatcher
    assert "mdevctl-types)" in dispatcher
    assert "lspci-numeric)" in dispatcher
    assert "vgpu-host-ready)" in dispatcher
    assert "qm-read-serial)" in dispatcher
    assert 'UNIX-CONNECT:/var/run/qemu-server/$1.serial0' in dispatcher
    assert '"$rc" -eq 124' in dispatcher
    assert "qm-capture-serial-boot)" in dispatcher
    capture = dispatcher.split("qm-capture-serial-boot)", 1)[1].split("qm-create-talos-template)", 1)[0]
    assert '"$QM" stop "$1" --overrule-shutdown 1 --timeout 30' in capture
    assert '"$QM" set "$1" --serial0 socket --vga serial0' in capture
    assert '( sleep 2; "$QM" start "$1" ) &' not in capture
    assert 'reader=$!' in capture
    assert '[[ "$rc" -eq 0 || "$rc" -eq 124 ]] || exit "$rc"' not in capture
    assert '"$QM" start "$1"' in capture
    assert 'for attempt in {1..10}; do' in capture
    assert '"$TIMEOUT" 60 "$SOCAT" -u "UNIX-CONNECT:/var/run/qemu-server/$1.serial0" -' in dispatcher
    assert dispatcher.count('SOCAT="$(first_executable /usr/bin/socat /bin/socat)" || die "socat not found"') == 2
    template = read("talos/vgpu-extension/template.py")
    assert '"pvesh-get", "/cluster/nextid"' in template
    assert '"qm-nextid"' not in template
    assert '"qm-set-talos-efi", template_id, args.disk_storage' in template
    provision = read("talos/vgpu-extension/provision.py")
    assert "apply_config_after_serial_preflight(" in provision
    assert '"qm-verify-talos-disk-boot", vm_id' in provision


def test_serial_boot_capture_survives_closed_stdin() -> None:
    """Exercise the dispatcher with real socat, not shell-text assertions."""
    socat, timeout = shutil.which("socat"), shutil.which("timeout")
    assert socat and timeout, "serial regression requires socat and GNU timeout"
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        serial = root / "100.serial0"
        server = socket.socket(socket.AF_UNIX)
        server.bind(str(serial))
        server.listen(1)
        server.settimeout(10)

        def boot():
            try:
                connection, _ = server.accept()
                with connection:
                    connection.sendall(b"boot-start\n")
                    time.sleep(1.2)  # Longer than socat's default stdin-EOF grace.
                    try:
                        connection.sendall(b"boot-ready\n")
                    except BrokenPipeError:
                        pass
            finally:
                server.close()

        producer = threading.Thread(target=boot, daemon=True)
        producer.start()
        qm = root / "qm"
        qm.write_text('#!/bin/sh\necho "QM $1 status"\nexit 0\n')
        qm.chmod(0o700)
        dispatcher = read("roles/safe_sudo/files/safe-sudo")
        # Relocate fixed host executable/socket paths only in the offline copy.
        for original, replacement in (("/usr/sbin/qm", str(qm)), ("/usr/bin/socat", socat), ("/usr/bin/timeout", timeout), ("/var/run/qemu-server/", directory + "/")):
            dispatcher = dispatcher.replace(original, replacement)
        script = root / "safe-sudo"
        script.write_text(dispatcher)
        result = subprocess.run(["bash", str(script), "qm-capture-serial-boot", "100"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
        producer.join(timeout=5)
        assert result.returncode == 0, result.stderr
        assert result.stdout == "boot-start\nboot-ready\n", repr(result.stdout)
        assert result.stderr == "QM stop status\nQM wait status\nQM set status\nQM start status\n", repr(result.stderr)


def test_deployment_playbook_requires_a_typed_confirmation() -> None:
    playbook = read("playbooks/safe-sudo.yml")
    assert "safe_sudo_apply: false" in playbook
    assert "apply-safe-sudo" in playbook


if __name__ == "__main__":
    test_dispatcher_is_default_disabled_and_sudoers_only_runs_it()
    test_pvesh_get_is_a_narrow_dispatcher_capability()
    test_talos_template_qm_capabilities_are_fixed_and_narrow()
    test_deployment_playbook_requires_a_typed_confirmation()
    test_serial_boot_capture_survives_closed_stdin()
    print("safe-sudo contract checks passed")
