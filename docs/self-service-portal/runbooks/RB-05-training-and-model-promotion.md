# RB-05 · Training run and model promotion (F4)

| | |
|---|---|
| **Purpose** | Train (optionally tune) a model, gate it on quality and model security, and register / promote it |
| **Trigger** | Template **Run training** on a model or service page |
| **Owner** | Requester: ML engineer / data scientist · Approver (prod): `prod` GitHub Environment reviewers |
| **Service level** | Pipeline duration; prod approval within 1 working day |
| **Flow** | [F4](../02-PROCESS-FLOWS.md#f4--training-run-and-model-registration) |

## Prerequisites

- Training code and dataset location agreed for the model; dataset in the team's Blob container.
- For prod: the dev run passed and the model card is complete.

## Procedure

### Requester

1. Portal → model or service → **Run training**. Inputs map 1:1 to `run-training-pipeline.yml`:

| Portal field | Workflow input | Validation |
|---|---|---|
| Environment | `environment` | `dev` or `prod` |
| Ray tuning | `use_ray` | boolean |
| Auto-promote | `auto_promote` | boolean |
| Minimum accuracy | `min_accuracy` | number 0.5–0.999 |

2. Submit. The portal dispatches the workflow (as you) and links the run.
3. Follow the run: GitHub Actions log → Argo Workflows UI link (`argo` namespace `ml-training`).

### Approver (prod only)

Open the run → *Review deployments* → check metrics artifact, ModelScan result (`security.json`) and data lineage → approve or reject.

### Automation

Optional KubeRay tuning → train and evaluate (Argo Workflows) → quality gate → ModelScan + SHA-256 → register version in Blob →
update `latest.json` only if all gates pass (and `auto_promote` is true).

## Verification

```bash
argo -n ml-training list --running=false | head
argo -n ml-training get @latest | grep -E 'Phase|quality|scan'
az storage blob download --auth-mode login --account-name <acct> -c models -n <model>/latest.json -f - | jq .
```

- Inference service picks up the new version (`/readyz` reports the version) after its reload interval.

## Rollback

Promote the previous version: re-run with that version id, or set `latest.json` back through the pipeline's
*promote previous* step. Never edit `latest.json` by hand in prod; it bypasses the security record.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Workflow exits with code 2 | Quality gate failed — by design; inspect metrics artifact |
| ModelScan failed | Model contains unsafe operators (e.g. pickle globals) — retrain with safe serialisation; security reviews |
| `forbidden: cannot create workflows` | Wrong environment or CI RoleBinding missing — platform checks `charts/ml-pipelines` |
| RayJob pending | GPU quota or NodePool limits — see RB-04 operator checks |

## Evidence

Workflow run + approvals (GitHub), Argo Workflow record, `metadata.json` + `security.json` in the registry.
