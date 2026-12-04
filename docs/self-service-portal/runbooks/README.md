# Self-Service Portal — Runbooks

Operational procedures for the AI/ML self-service portal. Each runbook uses the same layout: **purpose · trigger · owner ·
prerequisites · procedure · verification · rollback · troubleshooting · evidence**.

| ID | Runbook | Used by | Flow |
|---|---|---|---|
| [RB-01](RB-01-portal-installation.md) | Install the portal (Entra app, secrets, database, Argo CD app, ingress) | Platform team | — |
| [RB-02](RB-02-team-onboarding.md) | Team / project onboarding | Team lead, platform team | F1 |
| [RB-03](RB-03-new-ml-service.md) | Create an ML inference service | ML engineer, team lead | F2 |
| [RB-04](RB-04-gpu-notebook.md) | GPU notebook workspace | Data scientist, platform team | F3 |
| [RB-05](RB-05-training-and-model-promotion.md) | Training run and model promotion | ML engineer, approvers | F4 |
| [RB-06](RB-06-release-to-prod.md) | Release a service to production | Service owner, release approvers | F5 |
| [RB-07](RB-07-azure-resource-request.md) | Azure resource request | Team member, platform team | F6 |
| [RB-08](RB-08-access-request.md) | Access request, break-glass and access reviews | Everyone, security | F7 |
| [RB-09](RB-09-decommission.md) | Decommission a service / offboard a team | Owner, platform team | F8 |
| [RB-10](RB-10-portal-operations.md) | Day-2 operations: upgrades, template releases, secret rotation, backup, DR | Platform team | — |
| [RB-11](RB-11-portal-troubleshooting-incidents.md) | Troubleshooting and incident response | Platform on-call | — |

## Conventions

- `<env>` is `dev` or `prod`; `<team>` is the tenant slug (lowercase, `a-z0-9-`, ≤ 20 chars).
- Commands assume `az login`, `kubelogin` and cluster access as described in [docs/RUNBOOK.md](../../RUNBOOK.md) (`scripts/access.sh <env>`).
- **Never** apply changes with `kubectl apply` or the Azure portal: every change goes through Git (the only exception is the
  incident containment steps in RB-11, which are reverted or codified afterwards).
- Support: `#platform-support` channel, office hours Tue/Thu, platform on-call via the paging tool for P1/P2.
