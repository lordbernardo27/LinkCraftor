# LinkCraftor DEVELOPMENT GitHub Actions deployment identity.
# Bootstrap only: no infrastructure permissions or ApplyRole access.
# Operational activation requires approved workflow authorization.

data "aws_iam_policy_document" "cicd_deployment_trust" {
  statement {
    sid     = "VerifiedGitHubDevelopmentEnvironment"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type = "Federated"
      identifiers = [
        aws_iam_openid_connect_provider.github_actions.arn
      ]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:lordbernardo27/LinkCraftor:environment:development"]
    }
  }
}

module "cicd_deployment_role" {
  source = "../../modules/iam"

  role_name               = "CICDDeploymentRole"
  description             = "LinkCraftor DEVELOPMENT GitHub Actions deployment bootstrap"
  assume_role_policy_json = data.aws_iam_policy_document.cicd_deployment_trust.json
  max_session_duration    = 3600

  managed_policy_arns = []
  inline_policy_json  = null

  tags = {
    Environment = "development"
    Account     = "DEVELOPMENT"
    Purpose     = "github-cicd-bootstrap"
    Activation  = "inactive"
  }
}