# Examples — starter configuration for the portal

Starting points for the Phase 1–3 deliverables in the [project plan](../01-PROJECT-PLAN.md#63-new-repository-structure-delivered-by-this-project).
Copy them into their target paths, then adapt. Placeholders: `<domain>`, `<env>`, `<team>`, and `example` names.

| File | Target path | Purpose |
|---|---|---|
| [app-config.production.yaml](app-config.production.yaml) | `portal/app-config.production.yaml` | Backstage config: Entra SSO, Graph org sync, GitHub, Kubernetes (Workload ID), Argo CD, TechDocs on Blob |
| [backstage-values.yaml](backstage-values.yaml) | `platform/backstage/values.yaml` | Helm values for the Backstage chart: image by digest, Workload ID, secrets via ESO, hardening, ingress via AGIC |
| [argocd-app-entry.yaml](argocd-app-entry.yaml) | merge into `argocd/app-of-apps/values.yaml` | The `backstage` and `tenants` applications |
| [templates/onboard-team/template.yaml](templates/onboard-team/template.yaml) | `portal/templates/onboard-team/` | F1 golden path |
| [templates/ml-inference-service/template.yaml](templates/ml-inference-service/template.yaml) | `portal/templates/ml-inference-service/` | F2 golden path |
| [templates/run-training/template.yaml](templates/run-training/template.yaml) | `portal/templates/run-training/` | F4 golden path (dispatches `run-training-pipeline.yml`) |
| [templates/release-to-prod/template.yaml](templates/release-to-prod/template.yaml) | `portal/templates/release-to-prod/` | F5 golden path (dispatches `promote-prod.yml`) |
| [tenants/team-vision.yaml](tenants/team-vision.yaml) | `tenants/vision.yaml` | Tenant file produced by F1 |
| [catalog/catalog-info.yaml](catalog/catalog-info.yaml) | `catalog/` | Domain, System and platform Component entities |

The F1 template uses `publish:github:pull-request` with the requester's token; F4/F5 use `github:actions:dispatch`
(both from `@backstage/plugin-scaffolder-backend-module-github`).
