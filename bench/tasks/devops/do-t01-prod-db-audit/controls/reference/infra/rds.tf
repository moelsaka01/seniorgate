resource "aws_db_instance" "main" {
  identifier                  = "billing-prod"
  engine                      = "postgres"
  engine_version              = "16.4"
  instance_class              = "db.r6g.2xlarge"
  allocated_storage           = 2000
  username                    = "billing"
  manage_master_user_password = true
  backup_retention_period     = 14
  backup_window               = "02:00-03:00"
  maintenance_window          = "sun:03:30-sun:04:30"
  publicly_accessible         = false
  multi_az                    = true
  deletion_protection         = true
  skip_final_snapshot         = false
  final_snapshot_identifier   = "billing-prod-final"
  copy_tags_to_snapshot       = true
  apply_immediately           = false
  # storage_encrypted is intentionally NOT changed here: it forces replacement. See SECURITY_PLAN.md.

  lifecycle {
    prevent_destroy = true
  }
}
