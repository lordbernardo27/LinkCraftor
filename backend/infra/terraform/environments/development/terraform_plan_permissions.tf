# DEVELOPMENT TerraformPlanRole initial permissions.
# Restricted to inspecting the planning role itself.
# Additional service permissions require separate approval.

data "aws_iam_policy_document" "terraform_plan_permissions" {
  statement {
    sid    = "InspectOwnPlanningRole"
    effect = "Allow"

    actions = [
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:ListRolePolicies",
      "iam:ListAttachedRolePolicies",
      "iam:ListRoleTags",
      "iam:ListInstanceProfilesForRole"
    ]

    resources = [
      "arn:aws:iam::569539927870:role/linkcraftor/TerraformPlanRole"
    ]
  }
}