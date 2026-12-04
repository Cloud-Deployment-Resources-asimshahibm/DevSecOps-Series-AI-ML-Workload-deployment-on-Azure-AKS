# RB-01 · Install the self-service portal

| | |
|---|---|
| **Purpose** | Deploy Backstage on the platform's AKS cluster, behind the WAF, with Entra SSO, using GitOps |
| **Trigger** | Phase 1 of the project plan; re-install in a new environment or region |
| **Owner** | Platform team |
| **Duration** | ~1 day for the first environment, ~2 hours for the next |
| **Approvals** | Security review of the app registration (Graph application permissions need admin consent) |

## Prerequisites

- Platform deployed per [docs/RUNBOOK.md](../../RUNBOOK.md) (`terraform/stack` applied, Argo CD healthy).
- DNS name for the portal, e.g. `portal.<domain>`, and a TLS certificate (Key Vault certificate or cert-manager).
- Roles: *Application Administrator* (app registration), *Privileged Role Administrator* or *Global Administrator* (admin consent),
  *Key Vault Secrets Officer* on the platform vault, GitHub org owner (GitHub App).
- Portal image built by the DevSecOps pipeline (`aiml/backstage@sha256:...` in ACR), see [examples/README.md](../examples/README.md).

## Procedure

### 1. Entra app registration (SSO + org sync)

```bash
TENANT_ID=$(az account show --query tenantId -o tsv)
APP_ID=$(az ad app create --display-name "aiml-portal-<env>" \
  --web-redirect-uris "https://portal.<domain>/api/auth/microsoft/handler/frame" \
  --sign-in-audience AzureADMyOrg --query appId -o tsv)
az ad sp create --id "$APP_ID"
# Microsoft Graph application permissions for org ingestion: User.Read.All, GroupMember.Read.All
GRAPH=00000003-0000-0000-c000-000000000000
az ad app permission add --id "$APP_ID" --api $GRAPH --api-permissions \
  df021288-bdef-4463-88db-98f22de89214=Role 98830695-27a2-44f7-8c18-0c3ebc9698f6=Role
az ad app permission admin-consent --id "$APP_ID"      # needs an admin; record the approval
SECRET=$(az ad app credential reset --id "$APP_ID" --display-name portal --years 1 --query password -o tsv)
```

Set **Enterprise application → Properties → Assignment required = Yes** and assign the portal user groups, so only intended
users can sign in. Apply the tenant's Conditional Access policy (MFA, compliant device) to the app.

### 2. Secrets in Key Vault (consumed by External Secrets)

```bash
KV=$(terraform -chdir=terraform/stack output -raw key_vault_name)
az keyvault secret set --vault-name "$KV" -n portal-entra-client \
  --value "{\"clientId\":\"$APP_ID\",\"clientSecret\":\"$SECRET\",\"tenantId\":\"$TENANT_ID\"}" -o none
unset SECRET
# GitHub App (catalog discovery, read-only): private key + ids
az keyvault secret set --vault-name "$KV" -n portal-github-app --file github-app.json -o none && shred -u github-app.json
# Postgres password for the portal database (generated)
az keyvault secret set --vault-name "$KV" -n postgres-backstage --value "{\"password\":\"$(openssl rand -base64 30)\"}" -o none
```

### 3. Database

Add `backstage` to the database list in `charts/platform-config` (db-init job) so the database and user are created with the
`postgres-backstage` secret. Merge the PR and let Argo CD sync `platform-config`.

### 4. Identity for the Kubernetes and TechDocs read path

Add an identity `backstage` in `terraform/modules/workload-identity` (namespace `backstage`, service account `backstage`) with:
*Azure Kubernetes Service RBAC Reader* on the cluster and *Storage Blob Data Reader* on the `techdocs` container. Add
*Storage Blob Data Contributor* on `techdocs` to the CI identity (publishing). Merge; `terraform.yml` applies.

### 5. Argo CD read-only account

Add to `argocd-cm`: `accounts.backstage: apiKey`, and to `argocd-rbac-cm`: `g, backstage, role:readonly` (via the Argo CD values in
Git). After sync:

```bash
argocd account generate-token --account backstage | \
  az keyvault secret set --vault-name "$KV" -n portal-argocd-token --file /dev/stdin -o none
```

### 6. Deploy

1. Copy [examples/backstage-values.yaml](../examples/backstage-values.yaml) to `platform/backstage/values.yaml` and add env overlays.
2. Add the `backstage` entry from [examples/argocd-app-entry.yaml](../examples/argocd-app-entry.yaml) to `argocd/app-of-apps/values.yaml`.
3. Extend the Kyverno image-verification rule to `*/aiml/backstage*`.
4. Open a PR; CI renders the chart (`scripts/render-chart.sh`), runs kubeconform and Kyverno CLI. Merge.

### 7. DNS and TLS

Point `portal.<domain>` (CNAME) at the Application Gateway FQDN (`terraform output app_gateway_fqdn`). Set the TLS secret name
in `platform/backstage/values-<env>.yaml`.

## Verification

```bash
kubectl -n argocd get application backstage -o jsonpath='{.status.sync.status} {.status.health.status}{"\n"}'   # Synced Healthy
kubectl -n backstage get pods,externalsecrets,ingress
kubectl -n backstage logs deploy/backstage | grep -Ei 'error|listening' | tail
curl -sI https://portal.<domain>/healthcheck | head -1                                              # HTTP/2 200
```

- Sign in with an Entra user in an assigned group; your user and groups appear in the catalog within one hour.
- An unassigned user is refused by Entra (AADSTS50105).
- Kubernetes tab on the `platform` system shows pods; Argo CD tab shows sync status.
- Run the security checks in the GA checklist (plan § 14).

## Rollback

Revert the PR that added the `backstage` app; Argo CD prunes the namespace. Secrets and the database remain (delete separately if
the installation is abandoned).

## Troubleshooting

See [RB-11](RB-11-portal-troubleshooting-incidents.md): sign-in loops, Graph sync failures, Kubernetes plugin 401/403, TechDocs 403.

## Evidence

App registration and consent record (Entra audit log), PR links, Argo CD sync event, security review sign-off.
