variable "proxmox_endpoint" {
  description = "Proxmox API endpoint, supplied by the caller."
  type        = string
  sensitive   = true
}

variable "proxmox_api_token" {
  description = "Least-privilege Proxmox API token, supplied by the caller."
  type        = string
  sensitive   = true
}

variable "proxmox_insecure" {
  description = "Permit an unverified Proxmox TLS certificate."
  type        = bool
  default     = false
}

variable "proxmox_node_name" {
  description = "Caller-selected Proxmox node for the Talos control plane."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9-]*$", var.proxmox_node_name))
    error_message = "proxmox_node_name must be a Proxmox node name."
  }
}

variable "iso_datastore_id" {
  description = "Proxmox datastore that accepts ISO content."
  type        = string
}

variable "vm_datastore_id" {
  description = "Proxmox datastore for the Talos VM disks."
  type        = string
}

variable "vm_name" {
  description = "Caller-selected Talos VM name."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9-]*$", var.vm_name))
    error_message = "vm_name must contain only letters, digits, and hyphens."
  }
}

variable "vm_id" {
  description = "Caller-selected unused Proxmox VM ID."
  type        = number

  validation {
    condition     = var.vm_id >= 100 && var.vm_id <= 999999999
    error_message = "vm_id must be a positive Proxmox VM ID."
  }
}

variable "network_bridge" {
  description = "Caller-selected Proxmox bridge for the Talos VM."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9.-]*$", var.network_bridge))
    error_message = "network_bridge must be a bridge name."
  }
}

variable "control_plane_address" {
  description = "Reachable Talos maintenance/API address supplied by the caller."
  type        = string
}

variable "cluster_name" {
  description = "Talos cluster name."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]*$", var.cluster_name))
    error_message = "cluster_name must be lowercase DNS-label compatible."
  }
}

variable "cluster_endpoint" {
  description = "Talos Kubernetes API endpoint, including https and port 6443."
  type        = string

  validation {
    condition     = can(regex("^https://[^/]+:6443$", var.cluster_endpoint))
    error_message = "cluster_endpoint must be an https URL ending in :6443."
  }
}

variable "installer_url" {
  description = "Pinned HTTPS URL for the stock Talos installer ISO."
  type        = string

  validation {
    condition     = can(regex("^https://", var.installer_url))
    error_message = "installer_url must use HTTPS."
  }
}

variable "installer_sha256" {
  description = "SHA-256 checksum for installer_url."
  type        = string

  validation {
    condition     = can(regex("^[0-9A-Fa-f]{64}$", var.installer_sha256))
    error_message = "installer_sha256 must be a SHA-256 hex digest."
  }
}

variable "install_disk" {
  description = "Talos installation disk visible inside the VM."
  type        = string

  validation {
    condition     = can(regex("^/dev/[A-Za-z0-9/_-]+$", var.install_disk))
    error_message = "install_disk must be an absolute /dev path."
  }
}

variable "disk_size_gib" {
  description = "Talos system-disk size in GiB."
  type        = number
  default     = 32

  validation {
    condition     = var.disk_size_gib >= 20
    error_message = "disk_size_gib must be at least 20 GiB."
  }
}

variable "cpu_cores" {
  description = "Talos VM vCPU count."
  type        = number
  default     = 2

  validation {
    condition     = var.cpu_cores >= 2
    error_message = "cpu_cores must be at least 2."
  }
}

variable "memory_mib" {
  description = "Talos VM dedicated memory in MiB."
  type        = number
  default     = 4096

  validation {
    condition     = var.memory_mib >= 2048
    error_message = "memory_mib must be at least 2048."
  }
}

variable "machine_config_patches" {
  description = "Optional caller-owned Talos machine configuration patches, such as static network settings."
  type        = list(string)
  default     = []
  sensitive   = true
}

variable "talos_bootstrap_apply" {
  description = "Allow this root to create the Talos installer ISO, VM, and cluster."
  type        = bool
  default     = false
}

variable "talos_bootstrap_confirmation" {
  description = "Typed confirmation required when talos_bootstrap_apply is true."
  type        = string
  default     = ""
  sensitive   = true
}
