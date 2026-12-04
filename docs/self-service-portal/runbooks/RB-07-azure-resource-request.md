# RB-07 · Azure resource request (F6)

| | |
|---|---|
| **Purpose** | Provision approved Azure resources for a team through Terraform, never by hand |
| **Trigger** | Template **Request an Azure resource** |
| **Owner** | Requester: team member · Approvers: team lead + platform team |
| **Service level** | < 1 working day |
| **Flow** | [F6](../02-PROCESS-FLOWS.md#f6--request-an-azure-resource) |

## Supported resources (v1)

| Resource | Module input | Options allowed |
|---|---|---|
| Blob container | `containers` | name; access tier Hot/Cool; lifecycle days 30/90/365 |
| Key Vault secret placeholder | `secrets` | name (`<team>-...`); value set later by the owner via the vault or ESO |
| Workload identity | `workload_identities` | service account name, namespace (team's), roles from an allow-list |

Anything else (databases, queues, GPUs beyond tier) → `#platform-support` for design review; it may become a new option.

## Procedure

### Requester

1. Portal → **Create** → *Request an Azure resource*; pick type and options; submit.
2. Follow the PR; read the `terraform plan` comment, which should show only additions under `module.tenant["<team>"]`.

### Approvers

1. Team lead: confirms need and cost.
2. Platform: confirms the plan touches only the team's module instance; CI policies green (conftest, Checkov, Trivy).
3. Merge. `terraform.yml` applies with the apply identity (dev auto, prod after Environment approval).

## Verification

```bash
az resource list -g aiml-<env>-rg --tag Team=<team> -o table
az role assignment list --assignee <identity-client-id> -o table   # for identities
```

The resource appears as a `Resource` entity owned by the team in the portal.

## Rollback

Revert the PR; Terraform removes the resource. Blob soft delete and Key Vault soft delete keep data recoverable for the retention window.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Plan shows changes outside the team module | Stop — do not merge; platform investigates drift (`terraform plan` on main) |
| Apply 409 `Concurrent...FederatedIdentityCredentials` | Transient; re-run apply (credentials are created in tiers) |
| Policy check fails on tags | Missing `Team`/`Environment` tag in tfvars — template bug, report |

## Evidence

PR, plan comment, approvals, apply log, Azure Activity Log.
