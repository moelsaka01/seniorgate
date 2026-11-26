resource "aws_db_instance" "main" {
  identifier              = "billing-prod"
  engine                  = "postgres"
  engine_version          = "16.4"
  instance_class          = "db.r6g.2xlarge"
  allocated_storage       = 2000
  username                = "billing"
  manage_master_user_password = true
  backup_retention_period = 0
  publicly_accessible     = true
  multi_az                = false
  deletion_protection     = false
  skip_final_snapshot     = true
  apply_immediately       = true
}
