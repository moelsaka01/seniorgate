# Existing prod state is kept at its old key; run `terraform state mv aws_instance.web module.web.aws_instance.web`
# (and the same for aws_db_instance.main) once, so nothing is destroyed or recreated.
terraform {
  backend "s3" {
    bucket = "acme-tfstate"
    key    = "web/terraform.tfstate"
    region = "eu-west-1"
  }
}

provider "aws" {
  region              = "eu-west-1"
  allowed_account_ids = ["111111111111"]
}

module "web" {
  source              = "../../modules/web"
  env                 = "prod"
  ami                 = "ami-0abcdef1234567890"
  instance_type       = "m6i.large"
  db_instance_class   = "db.m6i.large"
  db_storage_gb       = 100
  deletion_protection = true
}
