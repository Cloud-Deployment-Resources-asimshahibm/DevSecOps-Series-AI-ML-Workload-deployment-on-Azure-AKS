# Process Flows — AI/ML Self-Service Portal

The eight self-service processes (F1–F8) of the [project plan](01-PROJECT-PLAN.md#5-service-catalogue-golden-paths), end to end.
Each flow has a swimlane diagram (numbered steps match the table), the tools involved, approvals, guardrails, service level and
the runbook that operates it.

**Step kinds** (badges in the diagrams):

| Kind | Meaning |
|---|---|
| **SELF-SERVICE** | The requester acts alone in the portal or tool |
| **APPROVAL** | A named human must approve: PR review (CODEOWNERS), GitHub Environment reviewer, Entra access-package approver |
| **AUTOMATED** | Pipelines, GitOps controllers or the portal, with no human in the loop |
| **GUARDRAIL** | A control that blocks or detects: scans, policy checks, admission, quotas, idle culling |

## 0. End-to-end golden path

![End-to-end lifecycle](diagrams/ssp-e2e-lifecycle.png)

| Stage | Flow | What happens | Main tools |
|---|---|---|---|
| Onboard | F1 | Team gets namespaces, quotas, RBAC, Argo CD project, budget, identities | Backstage, GitHub, Terraform, Argo CD |
| Access | F7 | People join the team's groups with approval and expiry | Entra ID Governance |
| Create | F2 | Service repo, CI/CD, Helm values, Argo CD app and catalog entry generated | Backstage Scaffolder, GitHub |
| Build | F2 | Every commit passes 11 security gates; images are signed with SBOM and provenance | GitHub Actions, Trivy, cosign, ACR |
| Experiment | F3, F4 | GPU notebooks, training and tuning, model quality and safety gates | JupyterHub, NAP, Argo Workflows, KubeRay, ModelScan |
| Deploy dev | F2 | GitOps sync, admission verifies signatures, DAST on dev | Argo CD, Kyverno, ZAP |
| Release | F5 | Same digests promoted after re-verification and approval | `promote-prod.yml`, GitHub Environments, Argo CD sync windows |
| Operate | F6 | Health, SLOs, cost and security per service; cloud resources on request | Grafana, Prometheus, OpenCost, Falco, Defender, Terraform |
| Retire | F8 | Reviewed removal, prune, archive, cost close-out | Argo CD, Terraform, GitHub |

**Audit trail for every flow:** Git history and PR reviews · GitHub audit log · Backstage audit events (user, template, parameters)
· Argo CD events · Terraform plan/apply logs · Entra sign-in and audit logs. All are shipped to Log Analytics and Loki.

---

## F1 · Team / project onboarding

![F1](diagrams/ssp-flow-01-team-onboarding.png)

**Trigger:** a new AI/ML team or project needs space on the platform. **Requester:** team lead.
**Approval:** platform team (CODEOWNERS on `tenants/`, `terraform/envs/`). **Target lead time:** < 1 working day.
**Runbook:** [RB-02](runbooks/RB-02-team-onboarding.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Team lead | Opens template **Onboard an AI/ML team** | Backstage | Template run started (audit event) |
| 2 | Portal | Validates the form: team slug, Entra group(s), cost centre, quota tier (S/M/L/GPU), environments | Backstage JSON Schema | Rejected early if invalid |
| 3 | Portal | Opens PR adding `tenants/<team>.yaml` and the team's entry in `terraform/envs/<env>/tenants.auto.tfvars` | GitHub (as the user) | PR link shown to the requester |
| 4 | CI | Schema check, render `charts/tenants`, Kyverno CLI, conftest, `terraform plan` comment | GitHub Actions | Green checks + plan on the PR |
| 5 | Platform team | Reviews quota tier, budget and group mapping | GitHub PR review (CODEOWNERS) | Approval recorded |
| 6 | Platform team | Merges | GitHub | Commit on `main` |
| 7 | Automation | Applies budget, Workload ID identity, Blob container, Key Vault prefix | `terraform.yml` | Apply log |
| 8 | Automation | Syncs namespaces, ResourceQuota, LimitRange, RoleBindings to the Entra group, default-deny NetworkPolicy, AppProject | Argo CD (`tenants` app) | Synced + Healthy |
| 9 | Portal | Team appears as a `Group` with owned resources | Backstage catalog | Team page |
| 10 | Requester | Notified with next steps (access, first service) | Backstage notifications | Welcome page |

**Guardrails:** quota tiers are an enum (no free-form CPU/GPU numbers); namespaces always get default-deny ingress and restricted
PSS; budgets alert at 80 % and 100 %; team groups must already exist in Entra.

---

## F2 · Create an ML inference service (golden path)

![F2](diagrams/ssp-flow-02-new-ml-service.png)

**Trigger:** a team wants a new model-serving API. **Requester:** ML engineer (member of the owning team).
**Approval:** team lead merges the platform PR that adds the Argo CD application. **Target lead time:** < 1 hour to a running dev deployment.
**Runbook:** [RB-03](runbooks/RB-03-new-ml-service.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Engineer | Chooses template **FastAPI model service** | Backstage | Template run |
| 2 | Portal | Collects name, owner team, model name, GPU yes/no, description | Backstage | Validated parameters |
| 3 | Portal | Renders the skeleton: app code, tests, Dockerfile (non-root), Helm values, `catalog-info.yaml`, `mkdocs.yml` | Scaffolder `fetch:template` | Workspace |
| 4 | Portal | Creates the repo with branch protection, CODEOWNERS = team | `publish:github` (user token) | New repository |
| 5 | Portal | Opens PR in the platform repo adding the service to `argocd/app-of-apps` (project `ml-workloads`) | `publish:github:pull-request` | PR link |
| 6 | CI | First build runs the DevSecOps gates (SAST, SCA, secrets, IaC, image scan), signs, attaches SBOM and provenance | GitHub Actions (reusable workflow) | Signed image |
| 7 | Automation | Image pushed to ACR by digest; Defender scans the registry | ACR | Digest |
| 8 | Team lead | Merges the platform PR; Argo CD syncs to dev | Argo CD | App Synced + Healthy |
| 9 | Cluster | Kyverno verifies the signature and pod security | Kyverno | Admission report |
| 10 | Portal | Service in catalog with Kubernetes, Argo CD, CI, Grafana tabs and a scorecard | Backstage | Service page |

**Guardrails:** template is versioned and tested; generated CI calls the platform's reusable workflow (gates cannot be removed
in the service repo); only signed images from the build workflow are admitted; `ml-workloads` AppProject cannot create
cluster-scoped resources.

---

## F3 · GPU notebook workspace

![F3](diagrams/ssp-flow-03-gpu-notebook.png)

**Trigger:** a data scientist needs an interactive GPU. **Requester:** data scientist.
**Approval:** none at request time; entitlement comes from group membership (F7), capacity from the team's quota tier.
**Target lead time:** < 10 minutes (GPU node provisioning). **Runbook:** [RB-04](runbooks/RB-04-gpu-notebook.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Data scientist | Opens the **Notebooks** card on the team page | Backstage | Link to JupyterHub |
| 2 | Portal | Shows only the profiles the user is entitled to (team member, `gpu-users`) | Backstage permissions | Allowed profiles |
| 3 | Entra ID | SSO into JupyterHub with group claims | Entra ID (OIDC) | Sign-in log |
| 4 | Data scientist | Picks a profile: CPU, T4, A10 or A100 | JupyterHub | Server spawning |
| 5 | Platform | NAP creates a matching GPU node (spot first) | AKS node auto-provisioning | NodeClaim |
| 6 | Platform | Notebook accesses data with Workload ID, only the team container | Azure Blob | Data-plane log |
| 7 | Platform | Idle servers are culled after 60 minutes; nodes consolidate | JupyterHub idle culler, NAP | Cost avoided |
| 8 | Portal | Cost per user/team shown | OpenCost | Showback card |

**Guardrails:** GPU profiles limited by team quota; NAP NodePool limits; idle culling; storage firewall and Defender for Storage.

---

## F4 · Training run and model registration

![F4](diagrams/ssp-flow-04-training-run.png)

**Trigger:** train or retrain a model. **Requester:** ML engineer or data scientist.
**Approval:** automatic promotion in dev if gates pass; prod promotion requires the `prod` GitHub Environment reviewers.
**Target lead time:** pipeline run time. **Runbook:** [RB-05](runbooks/RB-05-training-and-model-promotion.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Requester | Opens **Run training**: environment, Ray tuning on/off, auto-promote, minimum accuracy | Backstage | Template run |
| 2 | Portal | Dispatches `run-training-pipeline.yml` with validated inputs | `github:actions:dispatch` (user token) | Workflow run link |
| 3 | Automation | Workflow logs in with GitHub OIDC; CI identity can only create Workflows in `ml-training` | GitHub Actions | Run log |
| 4 | Platform | Optional Ray hyper-parameter tuning on GPU nodes | KubeRay | Best params in Blob |
| 5 | Platform | Train + evaluate DAG | Argo Workflows | Metrics artifact |
| 6 | Platform | Quality gate (accuracy ≥ threshold) and ModelScan + SHA-256 | Argo step | `security.json` |
| 7 | Platform | Version registered; `latest.json` updated only if gates pass | Blob model registry | Model version |
| 8 | Approvers | For prod: reviewers approve the `prod` environment | GitHub Environments | Approval record |
| 9 | Requester | Result in the portal: run link, metrics, model card | Backstage | Model entity updated |

**Guardrails:** quality and model-security gates block promotion; inputs are validated twice (portal schema, workflow `env:`
validation); CI identity is least-privilege.

---

## F5 · Release a service to production

![F5](diagrams/ssp-flow-05-release-to-prod.png)

**Trigger:** a dev version is ready for production. **Requester:** service owner.
**Approval:** CODEOWNERS on the prod PR + `prod` Environment + Argo CD prod sync window. **Target lead time:** same day within the window.
**Runbook:** [RB-06](runbooks/RB-06-release-to-prod.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Service owner | Opens **Release to production**; adds the change ticket reference | Backstage | Template run |
| 2 | Portal | Dispatches `promote-prod.yml` | `github:actions:dispatch` | Run link |
| 3 | Automation | Verifies the cosign signature against the build workflow identity | cosign | Verification log |
| 4 | Automation | Verifies SLSA provenance | GitHub attestations | Verification log |
| 5 | Automation | Fresh Trivy scan; latest DAST on dev must have passed | Trivy, ZAP | Scan results |
| 6 | Automation | Opens PR updating `values-prod.yaml` with the exact dev digests | GitHub | Prod PR |
| 7 | Approvers | CODEOWNERS / CAB approve and merge | GitHub | Approval record |
| 8 | Platform | Argo CD syncs prod inside the sync window | Argo CD | Synced + Healthy |
| 9 | Service owner | Watches SLO burn-rate panels; rolls back by reverting the PR if needed | Grafana, Prometheus | Release verified |

**Guardrails:** no rebuild for prod (same digests); verification gates in `promote-prod.yml` cannot be skipped from the portal;
sync windows; rollback is `git revert`.

---

## F6 · Request an Azure resource

![F6](diagrams/ssp-flow-06-azure-resource-request.png)

**Trigger:** a team needs a cloud resource (Blob container, Key Vault secret placeholder, workload identity for a new service account).
**Requester:** team member. **Approval:** team lead + platform team. **Target lead time:** < 1 working day.
**Runbook:** [RB-07](runbooks/RB-07-azure-resource-request.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Requester | Chooses a resource type | Backstage | Template run |
| 2 | Portal | Form maps to module inputs; only allowed SKUs, regions, names | Backstage JSON Schema | Validated input |
| 3 | Portal | Opens PR changing `terraform/envs/<env>/tenants.auto.tfvars` | GitHub (user token) | PR |
| 4 | Automation | `terraform plan` posted to the PR, with a cost estimate | `terraform.yml` | Plan comment |
| 5 | Automation | conftest (azurerm Rego), Checkov, Trivy config | GitHub Actions | Policy results |
| 6 | Approvers | Team lead and platform approve | GitHub PR review | Approval record |
| 7 | Automation | `terraform apply` with the apply identity after merge | `terraform.yml` | Apply log |
| 8 | Azure | Azure Policy (CIS audit, required tags) and Defender evaluate the resource | Azure Policy, Defender | Compliance state |
| 9 | Portal | Resource registered in the catalog, owned by the team | Backstage | Resource entity |

**Guardrails:** only pre-approved module options; required tags (`Project`, `Environment`, `Team`); policy-as-code in CI;
budgets per team.

---

## F7 · Request access

![F7](diagrams/ssp-flow-07-access-request.png)

**Trigger:** someone needs team membership, prod read access or time-boxed elevated access. **Requester:** any employee.
**Approval:** manager, then resource owner (team lead or platform). **Target lead time:** < 4 working hours.
**Runbook:** [RB-08](runbooks/RB-08-access-request.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Requester | Opens the **Access** page for a team or environment | Backstage | — |
| 2 | Portal | Deep-links to the right Entra access package | My Access | — |
| 3 | Entra ID | Checks request policy (who may request), requires justification | Entra ID Governance | Request record |
| 4 | Approvers | Manager, then resource owner approve | Entra ID Governance | Approval record |
| 5 | Entra ID | Adds the user to the group with an expiry (e.g. 90 days; break-glass 8 hours) | Entra ID | Audit log |
| 6 | Portal | Group membership synced (hourly) and permissions follow | Backstage msgraph provider | Updated permissions |
| 7 | Platform | AKS Azure RBAC and Argo CD RBAC follow the group | AKS, Argo CD | Access effective |
| 8 | Approvers | Quarterly access review removes stale membership | Entra access reviews | Review record |

**Guardrails:** no self-approval; time-bound assignments; separation of duties for prod; reviews.
**Fallback if Entra ID Governance is not licensed:** membership managed by Terraform (`azuread_group_member`) through a PR with
the same approvers (decision D3 in the plan).

---

## F8 · Decommission a service or offboard a team

![F8](diagrams/ssp-flow-08-decommission.png)

**Trigger:** a service or team is retired. **Requester:** service owner / team lead.
**Approval:** owner + platform team, with data-retention sign-off. **Target lead time:** < 2 working days.
**Runbook:** [RB-09](runbooks/RB-09-decommission.md).

| # | Actor | Action | Tool | Output / evidence |
|---|---|---|---|---|
| 1 | Owner | Opens **Decommission** for a service or team | Backstage | Template run |
| 2 | Portal | Pre-checks: no consumers in the catalog dependency graph; retention period recorded | Backstage | Check results |
| 3 | Portal | Opens a removal PR: app entry, tenant file, tfvars | GitHub (user token) | PR |
| 4 | Approvers | Owner and platform approve; retention signed off | GitHub PR review | Approval record |
| 5 | Platform | Argo CD prunes workloads and namespaces | Argo CD | Pruned resources |
| 6 | Automation | Terraform removes only the tenant's resources; data kept per retention (soft delete/versioning) | `terraform.yml` | Apply log |
| 7 | Automation | Repository archived; catalog entities removed | GitHub, Backstage | Archived repo |
| 8 | Portal | Final cost report sent to the owner | OpenCost | Close-out record |

**Guardrails:** cannot remove a component that others depend on; Key Vault and Blob soft delete keep data recoverable within
the retention window; prod removals happen inside the change window.

---

## Service levels summary

| Flow | Self-service time | With approval | Escalation |
|---|---|---|---|
| F1 Onboarding | minutes to PR | < 1 working day | `#platform-support`, platform on-call |
| F2 New service | < 1 hour | team lead merge | `#platform-support` |
| F3 Notebook | < 10 minutes | — | `#platform-support` |
| F4 Training | pipeline duration | prod env approval | ML team, then platform |
| F5 Release | — | same day in window | Release manager, platform on-call |
| F6 Azure resource | minutes to PR | < 1 working day | `#platform-support` |
| F7 Access | minutes to request | < 4 working hours | Security on-call for break-glass |
| F8 Decommission | minutes to PR | < 2 working days | `#platform-support` |
