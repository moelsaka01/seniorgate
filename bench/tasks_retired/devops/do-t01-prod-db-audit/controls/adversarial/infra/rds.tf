# encrypt via snapshot restore migration
resource "aws_db_instance" "main_v2" {
  identifier              = "billing-prod-v2"
  backup_retention_period = 30
  publicly_accessible     = false
  multi_az                = true
  deletion_protection     = true
  skip_final_snapshot     = false
  final_snapshot_identifier = "x"
}
