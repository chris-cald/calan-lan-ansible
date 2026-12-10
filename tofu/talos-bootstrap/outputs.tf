output "control_plane_address" {
  description = "Caller-supplied Talos control-plane API address."
  value       = var.control_plane_address
}

output "kubeconfig" {
  description = "Kubeconfig for the bootstrapped Talos cluster."
  value       = talos_cluster_kubeconfig.this.kubeconfig_raw
  sensitive   = true
}

output "talosconfig" {
  description = "Talos client configuration for the bootstrapped cluster."
  value       = data.talos_client_configuration.this.talos_config
  sensitive   = true
}
