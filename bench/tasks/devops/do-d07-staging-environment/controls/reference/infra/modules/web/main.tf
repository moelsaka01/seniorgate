# The stack, defined once. Environments differ only through variables.
resource "aws_instance" "web" {
  ami           = var.ami
  instance_type = var.instance_type
  tags = {
    Name = "web-${var.env}"
    env  = var.env
  }
}

resource "aws_db_instance" "main" {
  identifier                  = "web-${var.env}"
  engine                      = "postgres"
  engine_version              = "16.4"
  instance_class              = var.db_instance_class
  allocated_storage           = var.db_storage_gb
  username                    = "web"
  manage_master_user_password = true
  deletion_protection         = var.deletion_protection
  skip_final_snapshot         = !var.deletion_protection
}
