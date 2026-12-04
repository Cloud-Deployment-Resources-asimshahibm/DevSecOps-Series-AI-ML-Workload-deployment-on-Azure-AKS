# Project Plan — AI/ML Self-Service Portal (Internal Developer Platform)

| | |
|---|---|
| **Project** | AI/ML Self-Service Portal on Azure AKS |
| **Programme** | Platform Engineering — Internal Developer Platform (IDP) |
| **Builds on** | This repository: AKS, Terraform, GitHub Actions DevSecOps pipeline, Argo CD + Helm, Workload ID, Key Vault, observability, cost |
| **Portal technology** | Backstage (CNCF), self-hosted on the platform's AKS cluster |
| **Duration** | 16 weeks to general availability, then run as a product |
| **Status** | Planned |

---

## 1. Executive summary

The platform in this repository already gives AI/ML teams a secure, observable, cost-controlled way to build, train and serve
models on Azure AKS. Using it still requires deep knowledge of Terraform, Helm, Argo CD, GitHub Actions and Azure, and most
requests (a namespace, a GPU quota, a storage container, access to prod logs, a new service) arrive as tickets or ad-hoc PRs
that the platform team completes by hand.

This project adds a **self-service portal** as the platform's front door. Teams use **golden paths**, which are opinionated,
supported templates, to do the common things themselves in minutes, with the same security and compliance guardrails as today.
The portal also gives one place to see everything a team owns: services, models, pipelines, deployments, health, SLOs,
cost, vulnerabilities and documentation.

Three principles make it safe:

1. **GitOps-only write path.** The portal never changes infrastructure directly. Every request becomes a Git commit or a
   workflow run in GitHub, so it is reviewed, scanned by the existing DevSecOps gates, reconciled by Argo CD or Terraform,
   and fully auditable.
2. **Least privilege.** Templates act with the requesting user's own GitHub permissions. The portal's own identities are
   read-only on the cluster and hold no Azure write role.
3. **Approval where risk or cost is real.** Low-risk actions are instant. Production releases, quota tiers, cloud spend and
   privileged access need a named approver (CODEOWNERS, GitHub Environments, Entra ID access packages).

## 2. Platform-engineering framing

### 2.1 Platform as a product

| Product practice | How this project applies it |
|---|---|
| Users and problems first | Phase 0 interviews and journey mapping with ML engineers and data scientists; baseline metrics before building |
| Thinnest viable platform | Wrap what already exists (workflows, charts, Terraform modules) before building anything new |
| Golden paths, not golden cages | The paved road is the fastest and best-supported way; leaving it is allowed but the team owns the difference |
| Roadmap and versioning | Templates and plugins are versioned, released through PRs, announced in a TechDocs changelog |
| Service levels | The portal has its own SLOs, on-call and runbooks like any production service |
| Measured adoption | DORA, time-to-first-deploy, template adoption, ticket deflection, DevEx survey |

### 2.2 Team Topologies

| Team | Type | Role in this project |
|---|---|---|
| **Platform team** | Platform | Owns the portal, golden-path templates, tenancy model, guardrails, platform SLOs |
| **ML product teams** (inference services, training pipelines) | Stream-aligned | Primary users; consume golden paths; own their services end to end |
| **MLOps enablement** | Enabling | Coaches teams onto golden paths, gathers feedback, writes tutorials |
| **Security & compliance** | Enabling / governance | Co-owns guardrails, approves policy changes, reviews access packages |
| **Cloud / FinOps** | Supporting | Budgets, quota tiers, chargeback/showback rules |

Interaction mode: the platform team works in **X-as-a-Service** mode with ML teams, and in **collaboration** mode with
2–3 pilot teams during Phases 1–3.

### 2.3 Maturity target (CNCF Platform Engineering Maturity Model)

| Aspect | Today | Target after GA |
|---|---|---|
| Investment | Operational: a dedicated platform team, funded per project | Scalable: platform funded as a product with a roadmap |
| Adoption | Operational: teams use the platform when guided by the platform team | Scalable: teams onboard and adopt golden paths on their own |
| Interfaces | Operational: Git repos, docs and tickets | Scalable: self-service portal + templates + documented APIs |
| Operations | Operational: GitOps, automated pipelines, runbooks | Scalable: templates and tenancy managed as versioned products |
| Measurement | Provisional: ad-hoc | Scalable: DORA, adoption and DevEx metrics on a dashboard, reviewed monthly |

## 3. Goals, non-goals and success metrics

### 3.1 Goals

1. Teams complete the eight common platform processes (F1–F8) themselves, without tickets.
2. A new ML service goes from idea to a signed, monitored deployment in dev in **less than one working day**.
3. One place to find any service or model's owner, docs, deployments, health, SLOs, cost and vulnerabilities.
4. No reduction in security or compliance: every portal action passes the existing DevSecOps gates and policies.
5. Reduce platform-team toil from repetitive requests.

### 3.2 Non-goals (this project)

- Replacing GitHub, Argo CD, Grafana or the Azure portal: the portal links to and embeds them.
- A general ITSM tool: change records stay in the existing change process; the portal links a ticket reference.
- Multi-cloud: the portal targets this Azure platform; the AWS edition can follow the same design later.
- Building a custom platform orchestrator: Backstage templates plus GitOps are sufficient at this scale.

### 3.3 KPIs

Baselines are measured in Phase 0; targets apply 3 months after GA.

| KPI | Definition | Target |
|---|---|---|
| Time to first deploy | New service request → first healthy pod in dev | < 1 working day |
| Team onboarding lead time | Request → namespaces, quotas, RBAC, budget live | < 1 working day (approval included) |
| Golden-path adoption | New services created from templates / all new services | ≥ 80 % |
| Ticket deflection | Platform requests handled via portal / all platform requests | ≥ 60 % |
| Deployment frequency (DORA) | Prod deploys per service per week | ↑ vs baseline |
| Lead time for changes (DORA) | Commit → prod | ↓ vs baseline |
| Change failure rate (DORA) | Failed prod changes / prod changes | ≤ baseline (no regression) |
| Time to restore (DORA) | Incident start → recovery | ↓ vs baseline |
| Catalog completeness | Services and models with owner + docs + on-call | 100 % |
| Portal availability (SLO) | Successful requests / all requests, business hours | 99.5 % monthly |
| Developer satisfaction | Quarterly DevEx survey, "the platform helps me ship" | ≥ 4 / 5 |

## 4. Personas and their jobs

| Persona | Jobs to be done | Golden paths used |
|---|---|---|
| **ML engineer** | Ship and run a model-serving API; see health and cost | F2, F4, F5, F6, F8 |
| **Data scientist** | Explore data on a GPU; train, tune, compare models | F3, F4 |
| **Team lead / service owner** | Onboard the team; approve releases; own cost | F1, F5, F7, F8 |
| **Platform engineer** | Maintain templates, tenancy, guardrails; support users | all (as maintainer) |
| **Security engineer** | Approve policy and access; review findings | F7, security insights |
| **FinOps / management** | Budgets, showback, adoption | cost and KPI dashboards |

## 5. Service catalogue (golden paths)

| ID | Capability | Mode | Approval | Target lead time | Implemented with |
|---|---|---|---|---|---|
| **F1** | Onboard a team / project | Template → PR | Platform team (CODEOWNERS) | < 1 working day | `tenants/<team>.yaml`, `charts/tenants`, `terraform/modules/tenant` |
| **F2** | Create an ML inference service | Template → new repo + PR | Team lead merges the Argo CD app PR | < 1 hour to dev | Scaffolder skeleton, reusable DevSecOps workflow, `ml-workloads` AppProject |
| **F3** | GPU notebook workspace | Self-service link | None (group-based entitlement, quota bound) | < 10 minutes | JupyterHub profiles, NAP GPU pools, idle culling |
| **F4** | Run training / tuning, register model | Template → workflow dispatch | Prod promotion: GitHub `prod` environment | Run time + minutes | `run-training-pipeline.yml`, Argo Workflows, KubeRay, ModelScan gate |
| **F5** | Release to production | Template → workflow dispatch | CODEOWNERS + `prod` Environment + sync window | Same day within change window | `promote-prod.yml` (signature, provenance, re-scan, DAST) |
| **F6** | Request an Azure resource | Template → Terraform PR | Team lead + platform | < 1 working day | `terraform.yml`, `terraform/modules/tenant` |
| **F7** | Request access | Deep link → Entra access package | Manager + resource owner | < 4 working hours | Entra ID Governance, group-based RBAC |
| **F8** | Decommission / offboard | Template → removal PR | Owner + platform | < 2 working days | Argo CD prune, Terraform, repo archive |

Read-only capabilities available to everyone from day one: software catalog, TechDocs, search, Kubernetes view, Argo CD
status, CI runs, Grafana dashboards and SLOs, cost (OpenCost), security findings (Trivy Operator, Policy Reporter),
scorecards.

## 6. Target architecture

![Architecture](diagrams/ssp-architecture.png)

### 6.1 Components

| Component | Choice | Notes |
|---|---|---|
| Portal | Backstage (current stable release, new frontend system) | Own app in `portal/`, built into an image by the DevSecOps pipeline |
| Deployment | Backstage Helm chart (`oci://ghcr.io/backstage/charts/backstage`, pinned) | New Argo CD app `backstage` in `argocd/app-of-apps`, sync wave 5, project `ml-platform` |
| Database | Existing Azure Database for PostgreSQL Flexible Server | New database `backstage`, created by `platform-config` db-init; password in Key Vault |
| Secrets | Key Vault → External Secrets Operator | `portal-entra-client-secret`, `portal-github-app`, `postgres-backstage`, `portal-argocd-token` |
| SSO | Microsoft Entra ID (Backstage `microsoft` auth provider) | MFA and Conditional Access from Entra; sign-in resolver by Entra user id |
| Users & groups | `catalog-backend-module-msgraph` | Entra groups become Backstage `Group` entities, refreshed hourly |
| Ingress | AGIC on the existing Application Gateway WAF_v2 | Host `portal.<domain>`, TLS, WAF policy reused |
| TechDocs | Built in CI (`techdocs-cli`), published to Azure Blob (`techdocs` container) | Portal reads with Workload ID; no docs build inside the portal pod |
| Kubernetes plugin | `authProvider: azure` via Workload ID | Identity `aiml-<env>-backstage` has *Azure Kubernetes Service RBAC Reader* only |
| Argo CD plugin | Read-only Argo CD account `backstage` | Token in Key Vault |
| GitHub | GitHub integration (GitHub App for catalog discovery, read-only) + user OAuth for templates | Templates act as the requesting user |
| Observability | Grafana and Prometheus plugins, ServiceMonitor for the portal | Portal logs to Loki and Log Analytics |
| Cost | OpenCost data per namespace/team | Showback card on each team page |
| Security | Trivy Operator and Policy Reporter (Kubernetes CRDs) + Defender for Cloud deep links | Per-service vulnerability and policy card |

### 6.2 Write path and read path

- **Write path (GitOps only).** A template run creates a repository, opens a PR, or dispatches a workflow, using the
  requester's GitHub token. CI gates, reviews and GitHub Environments apply as for any other change. Argo CD or `terraform.yml`
  applies the result. The portal itself has no cluster write access and no Azure write role.
- **Read path.** The portal reads Kubernetes, Argo CD, Prometheus, OpenCost, Trivy and Kyverno reports with read-only
  identities, and shows each user the entities their groups own.

### 6.3 New repository structure (delivered by this project)

```text
portal/                         Backstage app (packages/app, packages/backend), Dockerfile, app-config*.yaml
portal/templates/<name>/        golden-path templates (template.yaml + skeleton/)
platform/backstage/             Helm values for the Backstage chart (values.yaml, values-dev.yaml, values-prod.yaml)
tenants/<team>.yaml             one file per onboarded team (F1); the source of truth for tenancy
charts/tenants/                 renders namespaces, ResourceQuota, LimitRange, RoleBindings, NetworkPolicies, AppProjects
terraform/modules/tenant/       per-team budget, Workload ID identities, Blob container, Key Vault secret prefix
catalog/                        Domain, System and platform Component entities
docs/self-service-portal/       this folder
```

## 7. Security, identity and compliance

### 7.1 Identities and permissions

| Identity | Type | Permissions | Why |
|---|---|---|---|
| Portal users | Entra users (SSO, MFA) | Backstage permissions by group; GitHub rights as themselves | Requests are attributed to a person |
| `aiml-portal` app registration | Entra application | Sign-in; Microsoft Graph `User.Read.All`, `GroupMember.Read.All` (application, admin-consented) | SSO and org ingestion |
| `aiml-<env>-backstage` | User-assigned managed identity (Workload ID) | AKS RBAC Reader on the cluster; Storage Blob Data Reader on `techdocs` | Kubernetes view, TechDocs |
| `aiml-gha-ci` (existing) | GitHub OIDC identity | + Storage Blob Data Contributor on `techdocs` | Publish TechDocs from CI |
| `aiml-portal` GitHub App | GitHub App | Org: contents/metadata read; members read | Catalog discovery only |
| `backstage` Argo CD account | Local account, `role:readonly` | Read applications | Argo CD status |

### 7.2 Controls

- **Authentication:** Entra ID only, MFA and Conditional Access enforced by Entra; guest access disabled for the portal.
- **Authorization:** Backstage permission framework. Catalog visibility by ownership group. Template execution is limited
  to members of the owning team, and platform-only templates are restricted. Admin is a single Entra group under PIM.
- **Template safety:** templates live in `portal/templates` behind CODEOWNERS. Parameters are validated with JSON Schema
  (names, regex, enum SKUs). No free-form shell. Template changes go through the same CI as code.
- **Supply chain:** the portal image is built, scanned, SBOM'd, signed and admitted exactly like the ML images
  (Kyverno `verify-images` rule extended to `aiml/backstage`).
- **Runtime:** restricted Pod Security, NetworkPolicy (ingress from the gateway subnet only, egress to GitHub, Entra,
  Postgres, Key Vault, Blob, in-cluster APIs), Falco rules, Defender for Containers.
- **Edge:** Application Gateway WAF_v2 (DRS 2.1, bot manager, rate limit) in front of the portal.
- **Audit:** Backstage audit events (template runs with user and parameters) to Loki and Log Analytics; Git history,
  PR reviews and the GitHub audit log; Entra sign-in and audit logs; Argo CD events. Retention follows the security workspace.
- **Compliance mapping:** separation of duties (requester ≠ approver for F1, F5, F6, F7, F8), least privilege, change
  traceability. These support CIS Azure, SOC 2 CC6/CC8 and ISO 27001 A.5/A.8 evidence.

### 7.3 Threat model (summary)

| Threat | Mitigation |
|---|---|
| Portal compromise used to change infrastructure | Portal has no write role; changes need PR + CI + review; templates act as the user |
| Malicious or buggy template | CODEOWNERS on `portal/templates`, CI tests (dry-run) for every template, versioned rollout |
| Parameter injection into workflows | JSON Schema validation; workflows read inputs through `env:` (already enforced by zizmor) |
| Privilege escalation via access requests | Entra access packages with approvals, time limits and quarterly reviews; no self-approval |
| Secret leakage | Secrets only in Key Vault via ESO; no secrets in `app-config`; gitleaks in CI |
| Data exfiltration from notebooks | Workload ID scoped to the team container; storage firewall to the AKS subnet; Defender for Storage |
| Cost abuse (GPU) | Quota tiers per team, NAP limits, idle culling, budgets and anomaly alerts |

## 8. Integration with the existing platform

| Existing asset | How the portal uses it |
|---|---|
| `.github/workflows/run-training-pipeline.yml` | F4 dispatches it with validated inputs |
| `.github/workflows/promote-prod.yml` | F5 dispatches it; its verification gates are unchanged |
| `.github/workflows/terraform.yml` | F1/F6/F8 Terraform PRs are planned and applied by it |
| `.github/workflows/build-and-deploy.yml`, `ci.yml` | Templates generate repos that call the same gates (reusable workflow) |
| `argocd/app-of-apps` + AppProjects | New apps `backstage` and `tenants`; F2 adds entries to the `ml-workloads` project |
| `terraform/modules/workload-identity` | Pattern reused for per-team identities in `terraform/modules/tenant` |
| `terraform/modules/cost-guardrails` | Budgets per team, filtered by a `Team` tag |
| `platform/jupyterhub` | F3 profiles per GPU size; Entra OIDC login |
| `charts/security-policies` (Kyverno) | Extended to cover tenant namespaces and the portal image |
| Grafana dashboards, SLO rules, OpenCost | Embedded or linked per entity |
| `docs/*.md` | Published as TechDocs for the platform System entity |

### 8.1 Enterprise tool integrations (optional, where the organisation already runs them)

| Enterprise tool | Integration | Used in |
|---|---|---|
| ServiceNow (ITSM, CMDB) | Change reference validated on release; catalog components exported to the CMDB as configuration items | F5, F8 |
| Jira / Confluence | Jira issues and Confluence pages linked on entity pages | all |
| Slack or Microsoft Teams | Notifications for PRs awaiting approval, failed runs, access expiry | all |
| PagerDuty / Opsgenie | On-call and open incidents on the service page | Operate |
| Splunk / Datadog | Deep links from entity pages to logs and APM, alongside Grafana | Operate |
| Snyk / Wiz / Prisma Cloud | Findings cards next to Trivy and Defender, where licensed | Build, Operate |
| SonarQube | Quality-gate status on the service page | Build |
| HashiCorp Vault | Alternative secret backend for External Secrets | Platform |
| Okta | Alternative IdP (Backstage `okta` provider) where Entra ID is not the workforce IdP | Sign-in |

## 9. Delivery plan

### 9.1 Phases and timeline (16 weeks)

| Phase | Weeks | Scope | Exit criteria |
|---|---|---|---|
| **0 · Discovery & product framing** | 1–2 | Interviews (≥ 8 users), journey maps, baseline KPIs, MVP scope, platform team charter, decision records for Backstage hosting and tenancy model | Signed-off MVP backlog and KPI baselines |
| **1 · Portal foundation (MVP)** | 3–6 | Backstage app scaffold, image through DevSecOps CI, Helm values, Argo CD app, Postgres DB, Entra SSO + org sync, AGIC/WAF ingress, catalog of all platform components and existing services, TechDocs for `docs/`, Kubernetes, Argo CD and GitHub Actions plugins (read-only) | Portal live in dev and prod; 100 % platform components in catalog; security review passed (RB-01) |
| **2 · Golden paths I — build & ship** | 7–10 | F2 new ML service template + reusable workflow; F4 training dispatch; F5 release dispatch; F3 notebook entry; scorecards v1 | Pilot teams create and release a service end to end through the portal |
| **3 · Golden paths II — tenancy & governance** | 11–14 | F1 onboarding (`tenants/`, `charts/tenants`, `terraform/modules/tenant`); F6 resource requests; F7 access packages; F8 decommission; permission policy hardening | A new team is onboarded without platform-team hands-on work |
| **4 · Insights, scale & GA** | 15–16 | Cost and security cards, DORA dashboard, DR test of the portal, load test, runbooks complete, training sessions, GA announcement | KPI dashboard live; RB-10 DR test passed; GA sign-off |
| **Run as a product** | ongoing | Monthly Backstage upgrades, template releases, quarterly DevEx survey and roadmap review | KPIs reviewed monthly |

### 9.2 Milestones

| Milestone | Week | Evidence |
|---|---|---|
| M0 MVP scope approved | 2 | Backlog, KPI baseline, ADRs |
| M1 Portal live (read-only) | 6 | Portal URL, catalog coverage report, security review |
| M2 First service via golden path | 10 | Pilot service running in prod, created and released through the portal |
| M3 Self-service onboarding | 14 | Team onboarded end to end via F1 |
| M4 General availability | 16 | GA checklist (§ 14) complete |

### 9.3 Work breakdown (epics)

| Epic | Key stories |
|---|---|
| E1 Portal app & image | Scaffold app; plugins; Dockerfile (non-root, distroless runtime); CI build, scan, sign; Renovate for Backstage versions |
| E2 Deployment | `platform/backstage` values; Argo CD app; ExternalSecrets; DB init; ingress + WAF; NetworkPolicy; PDB; ServiceMonitor |
| E3 Identity | App registration; Graph org provider; sign-in resolver; permission policy; PIM-managed admin group |
| E4 Catalog & docs | Domain/System model; `catalog-info.yaml` for platform components; TechDocs CI publishing; search |
| E5 Golden path: service | Template + skeleton; reusable workflow; Argo CD app PR; scorecard checks |
| E6 Golden paths: ML | Training dispatch template; model entity kind or `Resource` type `ml-model`; notebook entry page |
| E7 Golden path: release | Release template; change-ticket field; release notes from PRs |
| E8 Tenancy | Tenant schema; `charts/tenants`; `terraform/modules/tenant`; quota tiers; onboarding template |
| E9 Cloud resources | Resource request templates (Blob container, Key Vault secret, workload identity); plan comment |
| E10 Access | Access packages per team and per env; portal access page; review campaigns |
| E11 Insights | Kubernetes, Argo CD, Grafana, OpenCost, Trivy/Policy Reporter cards; DORA dashboard |
| E12 Operate the portal | SLOs and alerts; backup/restore; DR; upgrade runbook; on-call; support channel |
| E13 Adoption | Pilot teams, docs, training videos, office hours, feedback loop, changelog |

## 10. Team, roles and RACI

### 10.1 Team (indicative)

| Role | FTE | Responsibility |
|---|---|---|
| Platform product owner | 0.5 | Vision, roadmap, KPIs, stakeholder management |
| Platform engineers (Backstage / TypeScript) | 2 | Portal app, plugins, templates |
| Platform engineers (Kubernetes / Terraform) | 1.5 | Tenancy, Terraform modules, deployment, operations |
| Security engineer | 0.25 | Threat model, permission policy, access packages |
| MLOps enablement engineer | 0.5 | Pilot teams, documentation, training |
| Technical writer / DevEx | 0.25 | TechDocs, tutorials, changelog |

### 10.2 RACI

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | Platform PO | Platform team | Security | ML team leads | ML engineers | FinOps |
|---|---|---|---|---|---|---|
| Roadmap and KPIs | A | R | C | C | C | C |
| Portal build and operation | I | A/R | C | I | I | I |
| Golden-path templates | A | R | C | C | C | I |
| Tenancy model and quota tiers | A | R | C | C | I | C |
| Permission policy and access packages | C | R | A | C | I | I |
| Service creation (F2) | I | C | I | A | R | I |
| Production release (F5) | I | C | C | A | R | I |
| Budgets and showback | C | R | I | C | I | A |
| Portal incidents | I | A/R | C | I | I | I |

## 11. Cost estimate

| Item | Estimate (monthly) | Notes |
|---|---|---|
| Backstage pods (2 × 0.5 vCPU / 1 GiB) | negligible | Runs on the existing system node pool |
| PostgreSQL | 0 incremental | New database on the existing Flexible Server (check storage headroom) |
| Blob storage for TechDocs | < $5 | A few GB, Hot tier |
| Log Analytics ingestion for portal logs | ~$10–30 | Depends on log level and retention |
| Entra ID Governance (access packages, access reviews) | per user | Required for F7 with access packages; if not licensed, use the PR-based group membership fallback (§ 13 D3) |
| GitHub | 0 incremental | GitHub App and OAuth are free; Actions minutes already budgeted |
| Engineering effort | ~5 FTE × 16 weeks | Then ~2 FTE to run and evolve the platform as a product |

## 12. Risks and mitigations

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Backstage upgrade churn (monthly releases, breaking changes) | High | Medium | Upgrade monthly via Renovate PR and a staging portal; minimise custom plugins; follow the new frontend system |
| R2 | Low adoption: the portal is "another tool" | Medium | High | Start from user research; pilot teams; make golden paths faster than the manual way; measure and act on feedback |
| R3 | Template drift: generated repos fall behind | High | Medium | Reusable workflows and shared Helm values referenced (not copied); periodic upgrade PRs; scorecards flag drift |
| R4 | Portal becomes a privilege-escalation path | Low | High | No write roles for the portal; user-token templates; permission policy tests; security review per phase |
| R5 | Catalog decays (stale owners, missing docs) | Medium | Medium | Ownership required by CI; scorecard checks; orphan report to team leads monthly |
| R6 | Entra ID Governance licensing not available | Medium | Medium | Fallback F7 design: Terraform-managed group membership via PR with approval |
| R7 | Scope creep (every request becomes a template) | Medium | Medium | Product owner prioritises by demand × toil; templates need an owner and tests |
| R8 | Single cluster hosts both the platform and its portal | Low | Medium | Portal is not in the critical path of running workloads; DR runbook RB-10; GitOps paths still work without the portal |

## 13. Decisions

### 13.1 Made

| # | Decision | Rationale |
|---|---|---|
| D1 | Backstage, self-hosted on AKS | Open source (CNCF), large plugin ecosystem, fits GitOps and the existing stack; no per-seat cost |
| D2 | GitOps-only write path; templates act as the user | Auditability, least privilege, reuse of existing gates |
| D4 | TechDocs built in CI, published to Blob | Keeps the portal pod small and free of a docs build toolchain |
| D5 | Tenancy as files in Git (`tenants/`) rendered by a chart + Terraform module | Reviewable, diffable, revertible; one source of truth |

### 13.2 Open

| # | Question | Options | Owner | Due |
|---|---|---|---|---|
| D3 | Access requests: Entra access packages or PR-based group membership? | Access packages (needs ID Governance licence) / Terraform `azuread` group membership PRs | Security | Week 2 |
| D6 | One portal for dev + prod, or one per environment? | One portal reading both clusters (recommended) / one per env | Platform PO | Week 2 |
| D7 | Model registry representation in the catalog | `Resource` of type `ml-model` / custom entity kind | Platform team | Week 7 |
| D8 | Commercial Backstage distribution (e.g. managed) instead of self-hosting? | Self-host (default) / managed offering | Platform PO | Week 2 |

## 14. Acceptance (GA) checklist

- [ ] Portal reachable only via the WAF with Entra SSO and MFA; security review findings closed
- [ ] Portal image signed and admitted by Kyverno; restricted PSS; NetworkPolicy in place
- [ ] Every platform component and production service in the catalog with owner, system, TechDocs and on-call
- [ ] F1–F8 golden paths live, each with a template test, a runbook and a named owner
- [ ] Permission policy tests pass; no template can run with platform-team privileges by a non-member
- [ ] Portal SLO and alerts live; backup/restore and DR tested (RB-10)
- [ ] KPI and DORA dashboard live with baselines and targets
- [ ] Training delivered to all ML teams; support channel and office hours staffed

## 15. Related documents

- [02-PROCESS-FLOWS.md](02-PROCESS-FLOWS.md): the eight processes step by step
- [runbooks/](runbooks/README.md): installation, flow and operations runbooks
- [examples/](examples/README.md): starter configuration
- Platform documentation: [PLAN.md](../PLAN.md), [RUNBOOK.md](../RUNBOOK.md), [DEVSECOPS.md](../DEVSECOPS.md),
  [OBSERVABILITY.md](../OBSERVABILITY.md), [TROUBLESHOOTING.md](../TROUBLESHOOTING.md)
