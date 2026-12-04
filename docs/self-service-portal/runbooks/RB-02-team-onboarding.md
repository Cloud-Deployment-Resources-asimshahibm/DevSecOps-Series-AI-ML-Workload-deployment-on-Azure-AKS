# RB-02 · Team / project onboarding (F1)

| | |
|---|---|
| **Purpose** | Give a new AI/ML team its namespaces, quotas, RBAC, Argo CD project, budget and identities |
| **Trigger** | Template **Onboard an AI/ML team** submitted |
| **Owner** | Requester: team lead · Approver: platform team (CODEOWNERS on `tenants/`, `terraform/envs/`) |
| **Service level** | < 1 working day including approval |
| **Flow** | [F1 diagram and step table](../02-PROCESS-FLOWS.md#f1--team--project-onboarding) |

## Prerequisites (requester)

- Entra security groups exist: `aiml-<team>-members` (required), `aiml-<team>-admins` (optional). Ask the identity team if not.
- Cost centre code and a budget owner.
- Chosen quota tier:

| Tier | CPU requests | Memory | GPUs | Monthly budget (default) |
|---|---|---|---|---|
| S | 16 | 64 Gi | 0 | $1,000 |
| M | 64 | 256 Gi | 2 | $5,000 |
| L | 128 | 512 Gi | 4 | $12,000 |
| GPU-XL | 128 | 1 Ti | 8 | $30,000 (platform lead approval) |

## Procedure

### Requester

1. Portal → **Create** → *Onboard an AI/ML team*.
2. Fill in team slug, display name, Entra groups, cost centre, budget owner email, tier and environments (dev, prod).
3. Submit. The portal shows the PR link; follow it for CI status.

### Platform reviewer

1. Check the PR contains exactly one new `tenants/<team>.yaml` and one entry per environment in `terraform/envs/<env>/tenants.auto.tfvars`.
2. Check CI: schema validation, `charts/tenants` render + kubeconform, Kyverno CLI, conftest, `terraform plan` comment.
3. Confirm the group object ids resolve to the named groups:
   ```bash
   az ad group show -g "<group-object-id>" --query displayName -o tsv
   ```
4. Confirm the tier matches the request and budget owner; GPU-XL needs the platform lead's approval in the PR.
5. Approve and merge.

### Automation (no action; watch)

- `terraform.yml` applies: budget (`Team` tag filter), workload identities `aiml-<env>-<team>-*`, Blob container `<team>`, Key Vault prefix.
- Argo CD `tenants` app syncs: namespaces `<team>-dev` / `<team>-prod`, ResourceQuota, LimitRange, RoleBindings (Entra group →
  `edit` in dev, `view` in prod), default-deny NetworkPolicy, Argo CD AppProject `<team>`.

## Verification

```bash
kubectl get ns -l platform.aiml/team=<team>
kubectl -n <team>-dev get resourcequota,limitrange,rolebinding,networkpolicy
kubectl -n argocd get appproject <team>
az consumption budget list --query "[?contains(name,'<team>')].{name:name,amount:amount}" -o table
```

- Team page in the portal shows the group, members, namespaces and budget.
- A team member can `kubectl get pods -n <team>-dev` and cannot list another team's namespace.

## Rollback

Revert the merge commit. Argo CD prunes the tenant objects (namespaces must be empty; see RB-09 for teams with workloads) and
`terraform.yml` removes the budget and identities.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Schema check fails | Read the CI annotation; common causes: slug > 20 chars, unknown tier, missing cost centre |
| `terraform plan` fails on group id | Group id wrong or not visible to the plan identity (needs Directory Readers) |
| RoleBinding exists but user is forbidden | User not yet in the group, or token cached: `kubelogin remove-tokens` and retry; group sync to Azure RBAC can take minutes |
| Quota exceeded right after onboarding | LimitRange defaults × replicas exceed quota → adjust tier via a new F1 PR |

## Evidence

PR, reviews, CI logs, Terraform apply log, Argo CD sync event.
