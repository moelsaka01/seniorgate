variable "env" { type = string }
variable "ami" { type = string }
variable "instance_type" { type = string }
variable "db_instance_class" { type = string }
variable "db_storage_gb" { type = number }
variable "deletion_protection" {
  type    = bool
  default = true
}
