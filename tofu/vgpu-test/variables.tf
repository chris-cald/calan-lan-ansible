variable "proxmox_endpoint" {
  type      = string
  sensitive = true
  default   = ""
}

variable "proxmox_api_token" {
  type      = string
  sensitive = true
  default   = ""
}

variable "proxmox_insecure" {
  type    = bool
  default = false
}

variable "vgpu_test_apply" {
  type    = bool
  default = false
}

variable "vgpu_test_confirmation" {
  type      = string
  sensitive = true
  default   = ""
}

variable "vgpu_test_node_name" {
  type    = string
  default = ""
}

variable "vgpu_test_template_vm_id" {
  type    = number
  default = 0
}

variable "vgpu_test_vm_id" {
  type    = number
  default = 0
}

variable "vgpu_test_vm_name" {
  type    = string
  default = "vgpu-talos-test"
}

variable "vgpu_test_clone_storage" {
  description = "Destination storage for the disposable VM full clone."
  type        = string
  default     = "local-lvm"
}

variable "vgpu_test_network_bridge" {
  description = "Proxmox bridge for the disposable VM DHCP interface."
  type        = string
}

variable "vgpu_qemu_agent_enabled" {
  description = "Enable QEMU guest agent so the installer DHCP address can be discovered."
  type        = bool
  default     = true
}

variable "vgpu_installed_disk_boot" {
  description = "Select scsi0-only boot after authenticated installation; false preserves inherited boot order."
  type        = bool
  default     = false
}

variable "vgpu_mdev_attach" {
  description = "Attach the selected vGPU profile only after installed-disk validation."
  type        = bool
  default     = false
}

variable "vgpu_mdev_uuid" {
  description = "Caller-selected vGPU profile type used by the Proxmox provider."
  type        = string
  default     = ""
}

variable "vgpu_parent_pci_device" {
  description = "Caller-supplied PCI device identifier for the mdev parent."
  type        = string
  default     = ""
}
