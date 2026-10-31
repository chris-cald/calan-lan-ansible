provider "proxmox" {
  endpoint  = var.proxmox_endpoint
  api_token = var.proxmox_api_token
  insecure  = var.proxmox_insecure
}

resource "proxmox_virtual_environment_vm" "vgpu_test" {
  count = var.vgpu_test_apply ? 1 : 0

  name      = var.vgpu_test_vm_name
  node_name = var.vgpu_test_node_name
  vm_id     = var.vgpu_test_vm_id
  machine   = "q35"
  started   = true
  tags      = ["test", "vgpu"]

  boot_order = var.vgpu_installed_disk_boot ? ["scsi0"] : null

  # The Talos installer must include siderolabs/qemu-guest-agent so OpenTofu
  # can report the DHCP lease through ipv4_addresses.
  # Discover bootstrap DHCP through that guest agent only; never neighbor tables.
  agent {
    enabled = var.vgpu_qemu_agent_enabled
  }

  cpu {
    cores = 2
    type  = "host"
  }

  network_device {
    bridge = var.vgpu_test_network_bridge
  }

  clone {
    vm_id        = var.vgpu_test_template_vm_id
    node_name    = var.vgpu_test_node_name
    datastore_id = var.vgpu_test_clone_storage
    full         = true
  }

  dynamic "hostpci" {
    for_each = var.vgpu_mdev_attach ? [var.vgpu_mdev_uuid] : []
    content {
      device  = "hostpci0"
      mapping = "p400-vgpu"
      mdev    = hostpci.value
      pcie    = true
    }
  }
}
