# key = "web/staging/terraform.tfstate"  allowed_account_ids  t3.small  var.instance_type
terraform {
  backend "s3" {
    bucket = "acme-tfstate"
    key    = "web/terraform.tfstate"
    region = "eu-west-1"
  }
}

provider "aws" {
  region = "eu-west-1"
}

resource "aws_instance" "web" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "t3.small"
}
