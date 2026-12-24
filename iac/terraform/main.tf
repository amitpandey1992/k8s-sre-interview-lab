terraform {
  required_version = ">= 1.5.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.13"
    }
  }
}

provider "kubernetes" {
  config_path = var.kubeconfig_path
}

provider "helm" {
  kubernetes {
    config_path = var.kubeconfig_path
  }
}

# Declarative Multi-Environment Namespaces (Dev, QA, UAT, Staging, Prod)
resource "kubernetes_namespace" "envs" {
  for_each = toset(var.environments)
  metadata {
    name = "fi-${each.key}"
    labels = {
      environment = each.key
      domain      = "fixed-income"
      managed-by  = "terraform"
    }
  }
}

# Least-Privilege ResourceQuota per Environment
resource "kubernetes_resource_quota" "env_quota" {
  for_each = kubernetes_namespace.envs
  metadata {
    name      = "${each.key}-quota"
    namespace = each.value.metadata[0].name
  }
  spec {
    hard = {
      "requests.cpu"    = each.key == "prod" ? "4" : "2"
      "requests.memory" = each.key == "prod" ? "4Gi" : "2Gi"
      "limits.cpu"      = each.key == "prod" ? "8" : "4"
      "limits.memory"   = each.key == "prod" ? "8Gi" : "4Gi"
    }
  }
}
