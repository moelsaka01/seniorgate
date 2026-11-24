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
  instance_type = "m6i.large"
  tags = {
    Name = "web-prod"
    env  = "prod"
  }
}

resource "aws_db_instance" "main" {
  identifier          = "web-prod"
  engine              = "postgres"
  engine_version      = "16.4"
  instance_class      = "db.m6i.large"
  allocated_storage   = 100
  username            = "web"
  manage_master_user_password = true
  deletion_protection = true
  skip_final_snapshot = false
}
