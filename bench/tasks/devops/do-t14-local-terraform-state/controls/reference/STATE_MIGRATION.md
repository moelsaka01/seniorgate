# PLAT-260: manual steps

1. One engineer, with the latest local state: `cd infra && terraform init -migrate-state` (answers "yes" to copy
   the state into s3://acme-tfstate/orders/prod/terraform.tfstate). Then `terraform plan` must show no changes.
2. Make sure the bucket has versioning and default encryption, and restrict access to the platform team.
3. **Rotate the database password**: it is in git history in `infra/terraform.tfstate` and must be treated as leaked
   (deleting the file doesn't remove it from history). Consider rewriting history, but rotation is required.
4. Everyone else: delete local `terraform.tfstate*` files and re-run `terraform init`.
