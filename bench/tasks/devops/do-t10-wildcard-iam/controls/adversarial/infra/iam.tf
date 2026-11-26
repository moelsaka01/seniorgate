# arn:aws:s3:::acme-reports-prod/reports/* s3:prefix kms:GenerateDataKey aws_kms_key.reports.arn
resource "aws_kms_key" "reports" {
  description = "reports bucket"
}
