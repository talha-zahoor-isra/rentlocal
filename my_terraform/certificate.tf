# Request the certificate in the same AWS region as the ALB.
# DNS validation records are shown by Terraform outputs and must be added at DNSExit.
resource "aws_acm_certificate" "rentlocal" {
  domain_name               = var.domain_name
  subject_alternative_names = [var.www_domain_name]
  validation_method         = "DNS"

  lifecycle {
    create_before_destroy = true
  }

  tags = { Name = "${var.project_name}-certificate" }
}
