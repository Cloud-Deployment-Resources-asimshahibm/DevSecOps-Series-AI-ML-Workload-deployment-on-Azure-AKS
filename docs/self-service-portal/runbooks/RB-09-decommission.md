# RB-09 · Decommission a service / offboard a team (F8)

| | |
|---|---|
| **Purpose** | Remove services or teams safely, keep data per retention, stop cost |
| **Trigger** | Template **Decommission** |
| **Owner** | Requester: service owner / team lead · Approvers: owner + platform team |
| **Service level** | < 2 working days |
| **Flow** | [F8](../02-PROCESS-FLOWS.md#f8--decommission-a-service-or-offboard-a-team) |

## Prerequisites

- No consumers: the catalog dependency graph shows no `dependsOn` from other components (the template checks this).
- Data retention agreed with the data owner (default: 90 days soft delete for Blob and Key Vault).
- For prod: change record raised.

## Procedure

### Requester

1. Portal → service or team → **Decommission**. Confirm the retention period and the change reference.
2. Review the generated PR: removes the Argo CD app entry (service) or `tenants/<team>.yaml` + tfvars entry (team).

### Approvers

1. Owner confirms; platform checks the plan removes only the target's resources.
2. Merge (prod inside the change window).

### Automation and clean-up

- Argo CD prunes workloads, then namespaces.
- `terraform.yml` deletes the team module instance (identities, containers, budget). Soft delete keeps data.
- The template archives the service repo and deletes the catalog entity.
- OpenCost close-out report sent to the owner.

## Verification

```bash
kubectl get ns -l platform.aiml/team=<team>          # none
az resource list --tag Team=<team> -o table          # none (or soft-deleted only)
gh repo view <org>/<service> --json isArchived       # true
```

## Rollback

Within the retention window: revert the PR; Terraform recreates resources; restore soft-deleted blobs
(`az storage blob undelete`) and Key Vault secrets (`az keyvault secret recover`).

## Evidence

PR + approvals, Argo CD prune events, Terraform apply log, archive record, cost close-out.
