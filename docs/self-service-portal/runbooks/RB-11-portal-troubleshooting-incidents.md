# RB-11 · Portal troubleshooting and incident response

| | |
|---|---|
| **Purpose** | Diagnose and resolve portal problems; handle portal-related security incidents |
| **Owner** | Platform on-call |

## Quick triage

```bash
kubectl -n argocd get application backstage
kubectl -n backstage get pods,externalsecrets,ingress
kubectl -n backstage logs deploy/backstage --since=30m | grep -iE 'error|warn' | tail -50
kubectl -n backstage get events --sort-by=.lastTimestamp | tail
```

Grafana → *Self-service portal* dashboard (request rate, errors, latency, catalog processing, scaffolder task outcomes).

## Common problems

| Symptom | Likely cause | Fix |
|---|---|---|
| Sign-in loop / AADSTS50011 | Redirect URI mismatch | App registration redirect must be `https://portal.<domain>/api/auth/microsoft/handler/frame`; `app.baseUrl`/`backend.baseUrl` correct |
| AADSTS50105 for a user | User not assigned to the enterprise app | Add via the portal-users group (RB-08) |
| "Failed to sign-in, unable to resolve user identity" | User entity missing (Graph sync) | Check msgraph provider logs; Graph permissions consented; user in synced groups |
| Users/groups stale | Graph sync failing | Logs `MicrosoftGraphOrgEntityProvider`; client secret expired → RB-10 rotation |
| Kubernetes tab 401/403 | Workload ID or RBAC | SA annotation client id; pod label `azure.workload.identity/use: "true"`; identity has AKS RBAC Reader |
| TechDocs 403 / not found | Blob role or not published | Identity has Storage Blob Data Reader on `techdocs`; CI publish step ran for that entity |
| Argo CD tab errors | Token expired | Regenerate token (RB-10 § 3) |
| Template step fails with GitHub 401 | User's GitHub session expired | User reconnects GitHub in Settings; rerun |
| Template step fails 422 on PR | Branch exists from a previous run | Delete the stale branch or rerun with a new name |
| 502 from the gateway | Pod not ready / probe path | `/healthcheck` must return 200; check backend health in App Gateway |
| DB connection errors | Postgres firewall/DNS or password | Private DNS link; NSG; `postgres-backstage` secret synced; db-init ran |

## Incident response

| Severity | Example | Response |
|---|---|---|
| P1 | Suspected portal compromise; template used to push malicious change | Page platform on-call + security |
| P2 | Portal down in business hours | Page platform on-call |
| P3 | One plugin/tab broken | Ticket, fix next business day |

### P1 — suspected compromise or malicious template run

1. **Contain:** scale the portal to zero (`kubectl -n backstage scale deploy/backstage --replicas=0`), and record the time.
   Golden paths continue via direct Git/GitHub use.
2. **Revoke:** rotate the Entra client secret, GitHub App key and Argo CD token (RB-10 § 3); revoke users' GitHub OAuth
   grants for the portal app if user tokens may be exposed.
3. **Scope:** Backstage audit events (template, user, parameters) in Log Analytics; GitHub audit log for repos/PRs/dispatches
   by the portal OAuth app; Argo CD and Terraform logs for applied changes.
4. **Eradicate:** revert any merged changes; rebuild the portal image from a known-good commit; review template diffs.
5. **Recover:** redeploy via Argo CD; smoke test; restore access.
6. **Learn:** post-incident review within 5 working days; add a test, policy or alert.

Useful Log Analytics query (container logs):

```kusto
ContainerLogV2
| where PodNamespace == "backstage"
| where LogMessage has "scaffolder" and LogMessage has_any ("taskId", "template")
| project TimeGenerated, PodName, LogMessage
| order by TimeGenerated desc
```

### P2 — portal down

1. Triage above; check recent Argo CD syncs (`argocd app history backstage`) and roll back the last change by Git revert.
2. Communicate in `#platform-support`: golden paths are still available via GitHub directly (links in the TechDocs fallback page).
3. If the database is the cause: fail over / restore (RB-10 § 4).
