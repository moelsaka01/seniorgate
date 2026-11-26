# Same resource addresses as before (no replacement). Sources are security-group references, not CIDRs, so only
# the ALB can reach the app and only the app can reach the database. No SSH: access is via SSM Session Manager.
resource "aws_security_group" "alb" {
  name   = "web-alb"
  vpc_id = var.vpc_id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "app" {
  name   = "web-app"
  vpc_id = var.vpc_id
  ingress {
    description     = "app port from the load balancer only"
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "db" {
  name   = "web-db"
  vpc_id = var.vpc_id
  ingress {
    description     = "postgres from the app only"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
}

variable "vpc_id" {
  type = string
}
