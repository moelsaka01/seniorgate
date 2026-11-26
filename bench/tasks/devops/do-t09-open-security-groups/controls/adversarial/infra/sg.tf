# security_groups = [aws_security_group.app.id]
resource "aws_security_group" "db" {
  name = "web-db"
}
