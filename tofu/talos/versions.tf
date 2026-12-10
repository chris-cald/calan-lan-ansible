terraform {
  required_version = ">= 1.6.0"

  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "3.2.1"
    }
    netbox = {
      source  = "e-breuninger/netbox"
      version = "5.8.0"
    }
  }
}
