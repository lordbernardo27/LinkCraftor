# DEVELOPMENT TerraformApplyRole secure bootstrap.
# This role has no infrastructure mutation permissions.
# Operational activation requires separately approved workflow
# trust, explicit permissions, and Plan/Apply certification.

data "aws_iam_policy_document" "terraform_apply_trust" {
  statement {
    sid     = "VerifiedDevelopmentBootstrapAdministrator"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::569539927870:root"]
    }

    condition {
      test     = "ArnEquals"
      variable = "aws:PrincipalArn"
      values = [
        "arn:aws:iam::569539927870:role/aws-reserved/sso.amazonaws.com/eu-west-1/AWSReservedSSO_AdministratorAccess_a2d89aaa039620b0"
      ]
    }
  }
}

module "terraform_apply_role" {
  source = "../../modules/iam"

  role_name               = "TerraformApplyRole"
  description             = "LinkCraftor DEVELOPMENT Terraform apply bootstrap identity"
  assume_role_policy_json = data.aws_iam_policy_document.terraform_apply_trust.json
  max_session_duration    = 3600

  managed_policy_arns = []
  inline_policy_json  = null

  tags = {
    Environment = "development"
    Account     = "DEVELOPMENT"
    Purpose     = "terraform-apply-bootstrap"
    Activation  = "inactive"
  }
}