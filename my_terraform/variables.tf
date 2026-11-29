variable "project_name" {
  description = "Name used to identify RentLocal resources"
  type        = string
  default     = "rentlocal"
}

variable "aws_region" {
  description = "AWS region. ACM certificate and ALB must use the same region."
  type        = string
  default     = "us-east-1"
}

variable "domain_name" {
  description = "Apex application domain"
  type        = string
  default     = "rentlocal.work.gd"
}

variable "www_domain_name" {
  description = "WWW application domain"
  type        = string
  default     = "www.rentlocal.work.gd"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Two public subnet CIDRs for the internet-facing ALB and NAT gateway"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
  validation {
    condition     = length(var.public_subnet_cidrs) == 2
    error_message = "Exactly two public subnet CIDRs are required for the ALB."
  }
}

variable "private_subnet_cidrs" {
  description = "Two private subnet CIDRs for application tier placement"
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
  validation {
    condition     = length(var.private_subnet_cidrs) == 2
    error_message = "Exactly two private subnet CIDRs are required."
  }
}

variable "availability_zones" {
  description = "Two availability zones in the selected AWS region"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
  validation {
    condition     = length(var.availability_zones) == 2
    error_message = "Exactly two availability zones are required."
  }
}

variable "instance_type" {
  description = "EC2 instance size for Docker, Django, Nginx and PostGIS"
  type        = string
  default     = "t3.small"
}

variable "root_volume_size" {
  description = "Encrypted EC2 root volume size in GiB"
  type        = number
  default     = 25
}

variable "enable_https_listener" {
  description = "Set true only after ACM certificate status becomes Issued in AWS Certificate Manager"
  type        = bool
  default     = false
}
