# RB-08 · Access request, break-glass and access reviews (F7)

| | |
|---|---|
| **Purpose** | Grant time-bound, approved access to team resources, prod read and emergency elevated access |
| **Trigger** | Access page in the portal (deep link to Entra My Access) |
| **Owner** | Requester: anyone · Approvers: manager → resource owner · Process owner: security |
| **Service level** | < 4 working hours; break-glass immediate with post-review |
| **Flow** | [F7](../02-PROCESS-FLOWS.md#f7--request-access) |

## Access packages

| Package | Grants (Entra group) | Approvers | Duration | Review |
|---|---|---|---|---|
| `aiml-<team>-member` | `aiml-<team>-members` → dev edit, prod view, portal team member | Manager, team lead | 365 days | Quarterly |
| `aiml-gpu-users` | GPU notebook profiles | Team lead | 180 days | Quarterly |
| `aiml-prod-readonly` | Prod logs/dashboards read | Team lead, platform | 90 days | Quarterly |
| `aiml-platform-breakglass` | Cluster admin (Azure RBAC Cluster Admin) | Platform lead (or on-call manager) | 8 hours | After each use |

## Procedure

### Requester

1. Portal → team or environment → **Access** → *Request in My Access*.
2. Select the package, write a business justification, submit.
3. Access is effective after approval; Kubernetes may need `kubelogin remove-tokens` to refresh group claims.

### Approver

Approve or deny in My Access (email/Teams notification). Deny if the justification is missing or requester ≠ team.

### Break-glass (P1 incidents only)

1. Request `aiml-platform-breakglass` with the incident number; approver is the platform lead or on-call manager.
2. Use access only for the incident; all actions are audited (AKS audit logs → Log Analytics).
3. Within 1 working day: post-incident review lists every command run; any change made by hand is codified in Git or reverted.

### Access reviews (security)

Quarterly campaigns per package; reviewers are team leads; *auto-apply results* removes denied/non-responded members.

## Verification

```bash
az ad group member check --group aiml-<team>-members --member-id <user-object-id>
kubectl auth can-i get pods -n <team>-prod --as <upn> --as-group <group-object-id>   # admin check
```

## Fallback without Entra ID Governance

Membership is managed in `terraform/identity/groups.tf` (`azuread_group_member`) by PR with the same approvers; expiry is
enforced by a scheduled workflow that opens removal PRs for entries past their `expires` date.

## Evidence

Access package request/approval history, Entra audit log, access review results, AKS audit logs for break-glass.
