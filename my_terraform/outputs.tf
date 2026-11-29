output "alb_dns_name" {
  description = "ALB DNS name. Use this as the target for the DNS record supported by DNSExit."
  value       = aws_lb.main.dns_name
}

output "alb_zone_id" {
  description = "ALB hosted zone ID (for DNS providers that support ALIAS/ANAME records)."
  value       = aws_lb.main.zone_id
}

output "ec2_instance_id" {
  description = "Private application EC2 instance ID. Use AWS Systems Manager Session Manager for administration."
  value       = aws_instance.app.id
}

output "acm_certificate_arn" {
  description = "ACM certificate ARN. Add the DNS validation CNAME records below in DNSExit."
  value       = aws_acm_certificate.rentlocal.arn
}

output "acm_validation_records" {
  description = "DNS validation CNAME records to create in DNSExit."
  value = [
    for dvo in aws_acm_certificate.rentlocal.domain_validation_options : {
      name  = dvo.resource_record_name
      type  = dvo.resource_record_type
      value = dvo.resource_record_value
    }
  ]
}

output "https_listener_enabled" {
  description = "Whether the HTTPS listener has been enabled."
  value       = var.enable_https_listener
}
