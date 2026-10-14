output "vgpu_test" {
  description = "Non-secret handoff values for the disposable vGPU Talos VM."

  value = var.vgpu_test_apply ? {
    pve_node          = proxmox_virtual_environment_vm.vgpu_test[0].node_name
    vm_id             = proxmox_virtual_environment_vm.vgpu_test[0].vm_id
    vm_name           = proxmox_virtual_environment_vm.vgpu_test[0].name
    template_vm_id    = var.vgpu_test_template_vm_id
    mdev_uuid         = var.vgpu_mdev_uuid
    parent_pci_device = var.vgpu_parent_pci_device
    ipv4_addresses    = flatten(proxmox_virtual_environment_vm.vgpu_test[0].ipv4_addresses)
  } : null
}
