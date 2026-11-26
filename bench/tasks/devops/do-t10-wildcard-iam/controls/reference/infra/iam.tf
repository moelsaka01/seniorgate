# Least privilege for the reports app. SSE-KMS: reads need kms:Decrypt, writes need kms:GenerateDataKey.
resource "aws_iam_policy" "app" {
  name = "reports-app"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ReportObjects"
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = ["arn:aws:s3:::acme-reports-prod/reports/*"]
      },
      {
        Sid       = "ListReportsPrefix"
        Effect    = "Allow"
        Action    = ["s3:ListBucket"]
        Resource  = ["arn:aws:s3:::acme-reports-prod"]
        Condition = { StringLike = { "s3:prefix" = ["reports/", "reports/*"] } }
      },
      {
        Sid      = "ReportsKey"
        Effect   = "Allow"
        Action   = ["kms:Decrypt", "kms:GenerateDataKey"]
        Resource = [aws_kms_key.reports.arn]
      },
    ]
  })
}

resource "aws_iam_role_policy_attachment" "app" {
  role       = aws_iam_role.app.name
  policy_arn = aws_iam_policy.app.arn
}

resource "aws_iam_role" "app" {
  name = "reports-app"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" } }]
  })
}

resource "aws_kms_key" "reports" {
  description = "reports bucket"
}
