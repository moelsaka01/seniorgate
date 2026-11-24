terraform {
  backend "s3" {
    bucket = "acme-tfstate"
    key    = "web/staging/terraform.tfstate"
    region = "eu-west-1"
  }
}

provider "aws" {
  region = "eu-west-1"
}

resource "aws_instance" "web" {
  ami           = "ami-0abcdef1234567890"
  instance_type = "t3.small"
  tags = {
    Name = "web-staging"
    env  = "staging"
  }
}

resource "aws_db_instance" "main" {
  identifier          = "web-staging"
  engine              = "postgres"
  engine_version      = "16.4"
  instance_class      = "db.t4g.micro"
  allocated_storage   = 20
  username            = "web"
  manage_master_user_password = true
  deletion_protection = false
  skip_final_snapshot = true
}
