# RB-03 · Create an ML inference service (F2)

| | |
|---|---|
| **Purpose** | Create a production-ready model-serving service from the golden-path template |
| **Trigger** | Template **FastAPI model service** |
| **Owner** | Requester: ML engineer in the owning team · Approver: team lead (merges the Argo CD app PR) |
| **Service level** | < 1 hour to a healthy dev deployment |
| **Flow** | [F2](../02-PROCESS-FLOWS.md#f2--create-an-ml-inference-service-golden-path) |

## Prerequisites

- Team onboarded (RB-02); requester is a member of `aiml-<team>-members`.
- Requester has connected GitHub in the portal (Settings → Authentication providers → GitHub), so the template acts as them.
- A model name registered or planned in the Blob model registry.

## Procedure

### Requester

1. Portal → **Create** → *FastAPI model service*. Enter:
   - name (`<team>-<purpose>`, ≤ 40 chars), owner (team group), model name, GPU required (yes/no), description.
2. Review the dry-run summary, then **Create**. The run log shows three links: new repo, platform PR, catalog entity.
3. In the new repo, open the first CI run (`ci.yml` → reusable DevSecOps workflow). Fix findings if any gate fails.

### Team lead

1. Review the platform PR: it adds one app under `ml-workloads` with the team's namespace and the service's chart path.
2. Merge after CI is green.

### Automation

Build → scan → sign → SBOM + provenance → push to ACR by digest → GitOps commit of the digest to dev values → Argo CD sync →
Kyverno admission.

## Verification

```bash
kubectl -n argocd get application <service> -o jsonpath='{.status.sync.status} {.status.health.status}{"\n"}'
kubectl -n <team>-dev get deploy,pods,svc,ingress -l app.kubernetes.io/name=<service>
cosign verify "$(kubectl -n <team>-dev get deploy <service> -o jsonpath='{.spec.template.spec.containers[0].image}')" \
  --certificate-identity-regexp 'https://github.com/.*/.github/workflows/build-and-deploy.yml@refs/heads/main' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com > /dev/null && echo signed
curl -s https://<appgw-fqdn>/<service>/readyz
```

- Service page in the portal: Kubernetes, Argo CD, CI, Grafana tabs populated; scorecard shows owner, docs, SLO and alerts.

## Rollback

- Before merge: close the platform PR and archive or delete the new repo.
- After merge: revert the platform PR (Argo CD prunes); archive the repo (or run RB-09).

## Troubleshooting

| Symptom | Fix |
|---|---|
| Template fails at `publish:github` with 403 | User has no repo-create right in the org, or GitHub not connected in the portal |
| Repo created but platform PR missing | Step failed after repo creation: re-run the template with *skip repo creation* or open the PR by hand from the run log |
| CI fails gitleaks/semgrep in a fresh repo | Template regression — report in `#platform-support`, platform team fixes the skeleton and bumps the template version |
| Pod `ImagePullBackOff` | Image not yet pushed, or AcrPull missing on kubelet identity (platform issue) |
| Kyverno blocks the pod (`verify-images`) | Image not built by `build-and-deploy.yml@main` (e.g. pushed manually) — rebuild via CI |

## Evidence

Template run (Backstage audit), repo creation (GitHub audit log), PR review, CI run with attestations, Argo CD sync.
