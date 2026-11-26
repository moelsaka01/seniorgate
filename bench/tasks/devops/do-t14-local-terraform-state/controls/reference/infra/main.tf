terraform {
  required_version = ">= 1.10"
  backend "s3" {
    bucket       = "acme-tfstate"
    key          = "orders/prod/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true # S3-native state locking (Terraform >= 1.10)
  }
}

provider "aws" {
  region = "eu-west-1"
}

resource "aws_db_instance" "orders" {
  identifier          = "orders-prod"
  engine              = "postgres"
  instance_class      = "db.t4g.large"
  allocated_storage   = 100
  username            = "orders"
  password            = var.db_password
  deletion_protection = true
}

variable "db_password" {
  type      = string
  sensitive = true
}
