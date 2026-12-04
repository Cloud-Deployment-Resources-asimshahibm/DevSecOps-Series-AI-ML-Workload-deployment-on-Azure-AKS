# RB-06 · Release a service to production (F5)

| | |
|---|---|
| **Purpose** | Promote the exact images running in dev to prod after re-verification and approval |
| **Trigger** | Template **Release to production** on a service page |
| **Owner** | Requester: service owner · Approvers: CODEOWNERS / CAB + `prod` Environment reviewers |
| **Service level** | Same day, inside the prod change window |
| **Flow** | [F5](../02-PROCESS-FLOWS.md#f5--release-a-service-to-production) |

## Prerequisites

- Dev deployment healthy for ≥ 24 hours with SLOs within budget.
- Latest DAST run against dev passed (`dast.yml`).
- Change record raised in the ITSM tool (standard change for template-built services); reference available.

## Procedure

### Service owner

1. Portal → service → **Release to production**. Enter the change ticket reference and release notes.
2. The portal dispatches `promote-prod.yml`. Watch the *verify* job:
   signature (cosign) → provenance (SLSA) → fresh Trivy scan → DAST status.
3. When the workflow opens the prod PR, link it in the change record.

### Approvers

1. Review the PR diff: only `values-prod.yaml` digests change; digests equal those running in dev.
2. Approve the PR (CODEOWNERS) and the `prod` Environment deployment.
3. Merge inside the change window. Argo CD's prod sync window allows the sync.

### After sync (service owner, 30 minutes)

- Watch the service's SLO dashboard (burn rate) and error logs.
- Close the change record with the Argo CD sync timestamp.

## Verification

```bash
kubectl config use-context aiml-prod
kubectl -n argocd get application <service> -o jsonpath='{.status.sync.revision} {.status.health.status}{"\n"}'
kubectl -n <team>-prod get deploy <service> -o jsonpath='{.spec.template.spec.containers[*].image}{"\n"}'   # digests = PR
```

## Rollback

`git revert` the prod PR merge commit → PR → approve → Argo CD syncs the previous digests. For an emergency outside the window,
follow the emergency-change procedure; the platform on-call can open the sync window (`argocd/app-of-apps/values-prod.yaml`).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `verify` fails on signature | Image not from `build-and-deploy.yml@main` → rebuild through CI |
| Trivy finds new HIGH/CRITICAL | New CVE since build → fix dependency, rebuild, redeploy to dev, release again |
| DAST status failed/stale | Re-run `dast.yml` against dev; fix findings |
| PR merged but no sync | Outside sync window — wait or follow emergency change |

## Evidence

Workflow run with verification output, PR approvals, Environment approval, Argo CD sync event, change record.
