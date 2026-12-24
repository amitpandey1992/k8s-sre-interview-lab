variable "kubeconfig_path" {
  type    = string
  default = "~/.kube/config"
}

variable "environments" {
  type    = list(string)
  default = ["dev", "qa", "uat", "staging", "prod"]
}
