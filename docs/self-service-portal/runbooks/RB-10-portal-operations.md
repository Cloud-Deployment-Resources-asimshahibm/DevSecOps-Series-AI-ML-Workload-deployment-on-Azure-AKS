# RB-10 · Portal day-2 operations

| | |
|---|---|
| **Purpose** | Keep the portal current, secure and recoverable |
| **Owner** | Platform team |
| **Cadence** | Upgrades monthly · template releases as needed · secret rotation per schedule · DR test twice a year |

## 1. Backstage upgrade (monthly)

1. Renovate opens a PR bumping Backstage packages (`yarn backstage-cli versions:bump` equivalent) in `portal/`.
2. Read the release notes for breaking changes; run `yarn tsc && yarn test && yarn build` (CI).
3. CI builds, scans and signs the image; deploy to **dev** first (dev values pin the new digest).
4. Smoke test (below) in dev; then promote to prod with F5 (the portal is released like any service).
5. Chart upgrades (`platform/backstage`): bump the pinned chart version; diff with `scripts/render-chart.sh`.

**Smoke test**

```bash
curl -sf https://portal.<domain>/healthcheck
# sign in, open catalog, open a TechDocs page, open a service's Kubernetes tab, dry-run one template
```

## 2. Template release

1. Change under `portal/templates/<name>/`; bump `metadata.annotations.aiml.io/template-version`.
2. CI runs the template test: dry-run via the scaffolder API in a test portal, lint of the skeleton (same gates as real repos).
3. Merge; the catalog refreshes the template within minutes.
4. Announce in the TechDocs changelog; for breaking skeleton changes, open upgrade PRs to existing repos (campaign).

## 3. Secret rotation

| Secret | Where | Rotation | How |
|---|---|---|---|
| Entra client secret | `portal-entra-client` | 6 months (expiry alert at 30 days) | `az ad app credential reset --append`, update KV, ESO refreshes, remove old credential |
| GitHub App private key | `portal-github-app` | 12 months | Generate new key in GitHub, update KV, delete old key |
| Argo CD token | `portal-argocd-token` | 90 days | `argocd account generate-token --account backstage`, update KV, delete old token |
| Postgres password | `postgres-backstage` | 12 months | Update KV, re-run db-init (`platform-config` sync), restart portal |

After each rotation: `kubectl -n backstage rollout restart deploy/backstage` if the pod does not reload, then smoke test.

## 4. Backup and restore

- **Database:** PostgreSQL Flexible Server automated backups (PITR, retention per `terraform/stack`). The portal DB holds
  catalog cache, scaffolder task history and user settings; the catalog itself is rebuilt from Git.
- **Config:** everything else is in Git.
- **Restore test:**
  ```bash
  az postgres flexible-server restore -g aiml-<env>-rg -n aiml-<env>-pg-restore \
    --source-server aiml-<env>-pg --restore-time "<UTC timestamp>"
  ```
  Point a test portal at the restored server; confirm scaffolder history and settings; delete the test server.

## 5. Disaster recovery

| Scenario | RTO | Procedure |
|---|---|---|
| Portal pod/node failure | minutes | Automatic (2 replicas, PDB, NAP) |
| Namespace deleted | < 30 min | Argo CD re-syncs; ESO recreates secrets |
| Cluster lost | < 4 h | Rebuild the cluster per docs/RUNBOOK.md; Argo CD restores the portal; DB is a managed service |
| Region lost | per platform DR plan | Deploy in the paired region; restore DB geo-backup; update DNS |

**While the portal is down, nothing is blocked**: every golden path is a Git/GitHub operation that can be done directly
(open the PR or dispatch the workflow by hand), with the same reviews and gates.

## 6. Capacity and SLO

- SLO: 99.5 % successful requests (business hours), p95 page load < 3 s. Alerts on burn rate (Prometheus rules in
  `observability-rules`).
- Scale: increase replicas at > 70 % CPU sustained; catalog processing interval tuned if the catalog exceeds ~5,000 entities.

## 7. Catalog hygiene (monthly)

- Orphaned entities report (location missing) → owners notified → removed after 14 days.
- Entities without owner, TechDocs or on-call → scorecard failures → team leads notified.
