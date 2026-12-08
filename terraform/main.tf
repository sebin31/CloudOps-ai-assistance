terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region  = "ap-south-1"
  profile = "cloudops-terraform"
}

import {
  to = aws_instance.cloudops
  id = "i-06e6a0137e7650505"
}