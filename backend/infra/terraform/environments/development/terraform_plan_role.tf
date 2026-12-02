# DEVELOPMENT Terraform planning identity.
# Bootstrap trust only; operational permissions are not yet granted.

data "aws_iam_policy_document" "terraform_plan_trust" {
  statement {
    sid     = "AllowVerifiedDevelopmentSSOAdministrator"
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

module "terraform_plan_role" {
  source = "../../modules/iam"

  role_name               = "TerraformPlanRole"
  description             = "LinkCraftor DEVELOPMENT Terraform planning identity"
  assume_role_policy_json = data.aws_iam_policy_document.terraform_plan_trust.json
  max_session_duration    = 3600

  # Fail-closed foundation: permissions are defined separately.
  managed_policy_arns = []
  inline_policy_json  = data.aws_iam_policy_document.terraform_plan_permissions.json

  tags = {
    Environment = "development"
    Account     = "DEVELOPMENT"
    Purpose     = "terraform-plan"
  }
}