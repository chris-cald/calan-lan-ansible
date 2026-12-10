provider "proxmox" {
  endpoint  = var.proxmox_endpoint
  api_token = var.proxmox_api_token
  insecure  = var.proxmox_insecure
}

provider "talos" {}

resource "terraform_data" "approval" {
  input = var.talos_bootstrap_apply

  lifecycle {
    precondition {
      condition     = var.talos_bootstrap_apply && var.talos_bootstrap_confirmation == "apply-talos-bootstrap"
      error_message = "Set talos_bootstrap_apply=true and talos_bootstrap_confirmation=apply-talos-bootstrap."
    }
  }
}

resource "proxmox_download_file" "installer" {
  depends_on = [terraform_data.approval]

  content_type        = "iso"
  datastore_id        = var.iso_datastore_id
  node_name           = var.proxmox_node_name
  url                 = var.installer_url
  checksum            = var.installer_sha256
  checksum_algorithm  = "sha256"
  overwrite           = false
  overwrite_unmanaged = false

  lifecycle {
    prevent_destroy = true
  }
}

resource "proxmox_virtual_environment_vm" "controlplane" {
  depends_on = [proxmox_download_file.installer]

  name      = var.vm_name
  node_name = var.proxmox_node_name
  vm_id     = var.vm_id
  bios      = "ovmf"
  machine   = "q35"
  started   = true
  tags      = ["talos", "vanilla-plex"]

  # A blank disk falls through to the installer ISO; after install the disk wins.
  boot_order = ["scsi0", "ide2"]

  agent {
    enabled = false
  }

  cpu {
    cores = var.cpu_cores
    type  = "host"
  }

  memory {
    dedicated = var.memory_mib
    floating  = 0
  }

  efi_disk {
    datastore_id      = var.vm_datastore_id
    type              = "4m"
    pre_enrolled_keys = false
  }

  disk {
    datastore_id = var.vm_datastore_id
    interface    = "scsi0"
    size         = var.disk_size_gib
  }

  cdrom {
    file_id   = proxmox_download_file.installer.id
    interface = "ide2"
  }

  network_device {
    bridge = var.network_bridge
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "talos_machine_secrets" "this" {
  depends_on = [terraform_data.approval]
}

data "talos_machine_configuration" "controlplane" {
  cluster_name     = var.cluster_name
  cluster_endpoint = var.cluster_endpoint
  machine_type     = "controlplane"
  machine_secrets  = talos_machine_secrets.this.machine_secrets
}

data "talos_client_configuration" "this" {
  cluster_name         = var.cluster_name
  client_configuration = talos_machine_secrets.this.client_configuration
  endpoints            = [var.control_plane_address]
  nodes                = [var.control_plane_address]
}

resource "talos_machine_configuration_apply" "controlplane" {
  depends_on = [proxmox_virtual_environment_vm.controlplane]

  client_configuration        = talos_machine_secrets.this.client_configuration
  machine_configuration_input = data.talos_machine_configuration.controlplane.machine_configuration
  node                        = var.control_plane_address
  config_patches = concat(var.machine_config_patches, [
    yamlencode({
      cluster = {
        allowSchedulingOnControlPlanes = true
      }
      machine = {
        install = {
          disk = var.install_disk
        }
      }
    }),
  ])

  lifecycle {
    prevent_destroy = true
  }
}

resource "talos_machine_bootstrap" "this" {
  depends_on = [talos_machine_configuration_apply.controlplane]

  node                 = var.control_plane_address
  client_configuration = talos_machine_secrets.this.client_configuration
}

resource "talos_cluster_kubeconfig" "this" {
  depends_on = [talos_machine_bootstrap.this]

  node                 = var.control_plane_address
  client_configuration = talos_machine_secrets.this.client_configuration
}
