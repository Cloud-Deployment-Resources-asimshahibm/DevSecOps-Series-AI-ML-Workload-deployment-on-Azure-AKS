# Self-Service Portal — Internal Developer Platform for AI/ML on Azure AKS

![End-to-end golden path](diagrams/ssp-e2e-lifecycle.png)

## Summary

This folder plans a **self-service portal** for the AI/ML platform in this repository. It is built on
[Backstage](https://backstage.io), the CNCF developer-portal framework, and turns the platform's Terraform, GitHub Actions
DevSecOps pipeline, Argo CD GitOps, Workload Identity, observability and cost tooling into eight **golden paths**:

| ID | Golden path | Approval |
|---|---|---|
| F1 | Onboard a team (namespaces, quotas, RBAC, Argo CD project, budget, identities) | Platform team |
| F2 | Create an ML inference service (repo, CI/CD, Helm, Argo CD app, catalog entry) | Team lead |
| F3 | GPU notebook workspace | Group entitlement |
| F4 | Training run and model registration | Prod: Environment reviewers |
| F5 | Release to production | CODEOWNERS + prod Environment + sync window |
| F6 | Azure resource request (Terraform) | Team lead + platform |
| F7 | Access request (Entra access packages) | Manager + owner |
| F8 | Decommission / offboard | Owner + platform |

**How it stays safe.** The portal reads live state (Kubernetes, Argo CD, Prometheus, OpenCost, Trivy, Kyverno) with read-only
identities. It **changes nothing directly**: every request becomes a pull request or a workflow run, made with the requester's
own GitHub token. That change then goes through the same 11 DevSecOps gates, reviews, Kyverno admission and Azure Policy as a
hand-written change. Sign-in is Entra ID with MFA. Secrets live in Key Vault via External Secrets. The portal image is scanned,
signed and admitted like every other workload, and sits behind the Application Gateway WAF.

**How it is run.** It is a platform-engineering programme: the platform is a product with users, a roadmap, SLOs and metrics
(DORA, time-to-first-deploy, adoption, ticket deflection, DevEx survey). The programme runs 16 weeks in five phases: discovery,
read-only portal, build-and-ship golden paths, tenancy and governance, insights and GA. It is staffed by a platform team in
X-as-a-Service mode for stream-aligned ML teams.

**What's here.** A project plan, process flows with swimlane diagrams, eleven runbooks and starter configuration (Backstage
`app-config`, Helm values, Argo CD entry, four scaffolder templates, tenant file, catalog entities).

| Document | Contents |
|---|---|
| [01-PROJECT-PLAN.md](01-PROJECT-PLAN.md) | Vision, platform-engineering framing, KPIs, personas, service catalogue, architecture, security, phases, RACI, cost, risks, decisions |
| [02-PROCESS-FLOWS.md](02-PROCESS-FLOWS.md) | F1–F8 swimlanes with step tables (actor · tool · output), approvals, guardrails, SLAs |
| [runbooks/](runbooks/README.md) | RB-01 install … RB-11 incidents |
| [examples/](examples/README.md) | Starter configuration |
| [diagrams/](diagrams/) | Architecture, lifecycle and eight flow diagrams |

**Status:** planned. The platform underneath exists; the portal pieces (`portal/`, `platform/backstage/`, `tenants/`,
`charts/tenants/`, `terraform/modules/tenant/`) are built by the plan's phases.

---

## Stage-by-stage workflow, with security end to end

![Architecture](diagrams/ssp-architecture.png)

### Stage 0 — Sign in and discover
1. User opens `https://portal.<domain>` → Application Gateway **WAF_v2** (OWASP DRS 2.1, bot rules, rate limit) → AGIC → Backstage pods.
2. Redirect to **Microsoft Entra ID**: MFA and Conditional Access (compliant device, location). Only users assigned to the enterprise app may sign in.
3. Backstage resolves the user to a catalog `User` synced hourly from Microsoft Graph; group membership drives **permission policies**.
4. User sees only the entities their groups own, plus public docs. Every action is written to the audit log (Loki + Log Analytics).

*Security:* WAF, SSO + MFA, least-privilege permissions, audit. Portal pods run restricted PSS, read-only root FS, NetworkPolicy, Falco.

### Stage 1 — Onboard (F1)
1. Team lead fills the onboarding form; JSON Schema validates slug, Entra group ids, cost centre and the tier enum.
2. Template opens a PR (user token) adding `tenants/<team>.yaml` and the Terraform tenant entry.
3. CI: schema check → chart render + **kubeconform** → **Kyverno CLI** → **conftest** (azurerm Rego) → **Checkov** / **Trivy config** → `terraform plan` comment.
4. Platform team reviews (CODEOWNERS) and merges; `terraform.yml` applies (OIDC, no stored secrets); Argo CD syncs the namespaces, ResourceQuota, RoleBindings, default-deny NetworkPolicy and AppProject.

*Security:* policy-as-code before merge, separation of duties, default-deny network, budget alerts, Workload ID scoped to the team.

### Stage 2 — Create a service (F2)
1. Engineer runs the **FastAPI model service** template; the skeleton includes a non-root Dockerfile, tests, Helm values, `catalog-info.yaml` and CI that **calls the platform's reusable DevSecOps workflow**, so gates cannot be dropped.
2. Repo is created with branch protection, required reviews, CODEOWNERS and required status checks; the platform PR adds the Argo CD app in the `ml-workloads` project (no cluster-scoped rights).

*Security:* secure-by-default skeleton, protected branches, least-privilege AppProject.

### Stage 3 — Build and scan (every commit)
1. **gitleaks** (secrets, full history) · **Semgrep** + ML rules · **Bandit** · **CodeQL** (SAST) · **pip-audit / OSV** + dependency review (SCA, licences).
2. **Checkov · Trivy config · hadolint · Kyverno CLI · zizmor · actionlint** on IaC, Dockerfiles, charts and workflows.
3. Image build → **Trivy** + **Grype** image scans **before push** → **Syft SBOM** → **cosign keyless signature** → **SLSA provenance** → push to ACR **by digest**; **Defender for Containers** scans the registry.

*Vulnerability policy:* fixable CRITICAL/HIGH block the build; accepted risks need an expiring `.trivyignore` entry with a reason; SLA critical 7 days, high 30 days.

### Stage 4 — Experiment and train (F3, F4)
1. GPU notebooks via JupyterHub (Entra OIDC, group-based profiles, idle culling at 60 min); data access with Workload ID to the team container only.
2. Training dispatched from the portal → `run-training-pipeline.yml` → Argo Workflows (+ KubeRay tuning) → **quality gate** → **ModelScan** + SHA-256 → register only if both pass.

*Security:* storage firewall + Defender for Storage (malware scan, sensitive-data discovery), model supply-chain checks, CI identity limited to creating Workflows.

### Stage 5 — Deploy to dev
1. Argo CD syncs the digest; **Kyverno** verifies the cosign signature against the build-workflow identity, pins digests and enforces restricted pod security; Azure Policy adds the PSS baseline.
2. **OWASP ZAP** DAST runs against dev (authenticated).

### Stage 6 — Release to production (F5)
1. Portal dispatches `promote-prod.yml`: re-verify signature → verify provenance → fresh Trivy scan with today's CVE database → DAST must have passed.
2. Workflow opens a PR with the **same digests**; CODEOWNERS/CAB + `prod` Environment approve; Argo CD syncs only inside the prod window.
3. Owner watches SLO burn rate; rollback = `git revert`.

### Stage 7 — Operate (F6, F7)
1. Service page: Kubernetes, Argo CD, CI, Grafana SLOs, OpenCost and security cards (**Trivy Operator** running-image CVEs, **Policy Reporter**, **Defender** recommendations).
2. Runtime: **Falco** (eBPF, ML rules), **Defender for Containers**, AKS audit logs, Key Vault and Blob diagnostics → Log Analytics; alerts → on-call.
3. Cloud resources only via Terraform PRs (F6); access only via time-bound, approved Entra access packages with quarterly reviews (F7); break-glass 8 h with post-review.

### Stage 8 — Retire (F8)
1. Pre-checks: no dependants, retention confirmed. Removal PR → approvals → Argo CD prune → Terraform removes only the tenant's resources (soft delete keeps data) → repo archived → cost close-out.

### Continuous — measure and improve
DORA and DevEx metrics, template adoption, ticket deflection, security posture (open CVEs by age, policy violations) are
reviewed monthly; templates and plugins are versioned and released through the same pipeline.

---

## Diagrams

| Diagram | Shows |
|---|---|
| [ssp-architecture.png](diagrams/ssp-architecture.png) | Users, front door, portal features, GitOps write path, read-only read path, foundation |
| [ssp-e2e-lifecycle.png](diagrams/ssp-e2e-lifecycle.png) | Onboarding → retirement with tools and step kinds |
| [ssp-flow-01 … 08](diagrams/) | One swimlane per golden path |

Regenerate: `pip install playwright && playwright install chromium` once, then `python docs/diagrams/self_service_portal.py`.
