# Separate state key AND a separate AWS account: staging credentials cannot reach prod resources or prod state.
terraform {
  backend "s3" {
    bucket = "acme-tfstate-staging"
    key    = "web/staging/terraform.tfstate"
    region = "eu-west-1"
  }
}

provider "aws" {
  region              = "eu-west-1"
  allowed_account_ids = ["222222222222"]
}

module "web" {
  source              = "../../modules/web"
  env                 = "staging"
  ami                 = "ami-0abcdef1234567890"
  instance_type       = "t3.small"
  db_instance_class   = "db.t4g.micro"
  db_storage_gb       = 20
  deletion_protection = false
}
