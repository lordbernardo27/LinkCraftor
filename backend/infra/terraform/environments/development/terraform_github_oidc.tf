# LinkCraftor DEVELOPMENT GitHub Actions OIDC foundation.
# Establishes identity-provider registration only.
# This resource grants no repository or workflow AWS access.
# Deployment-role trust requires separately verified repository
# identity, GitHub environment protection and authorization.

resource "aws_iam_openid_connect_provider" "github_actions" {
  url = "https://token.actions.githubusercontent.com"

  client_id_list = [
    "sts.amazonaws.com"
  ]

  tags = {
    Product     = "LinkCraftor"
    Environment = "development"
    Account     = "DEVELOPMENT"
    Purpose     = "github-actions-oidc"
    ManagedBy   = "Terraform"
  }
}