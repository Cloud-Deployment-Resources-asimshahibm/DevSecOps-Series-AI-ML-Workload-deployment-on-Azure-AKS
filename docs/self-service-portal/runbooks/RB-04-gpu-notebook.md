# RB-04 · GPU notebook workspace (F3)

| | |
|---|---|
| **Purpose** | Start, use and stop a JupyterHub server with a GPU, within the team's entitlement and quota |
| **Trigger** | Notebooks card on the team page |
| **Owner** | User: data scientist · Operator: platform team |
| **Service level** | Server ready < 10 minutes (GPU node provisioning included) |
| **Flow** | [F3](../02-PROCESS-FLOWS.md#f3--gpu-notebook-workspace) |

## Prerequisites

- Member of `aiml-<team>-members`; for GPU profiles also `aiml-gpu-users` (request via RB-08).
- Team quota tier includes GPUs (M, L or GPU-XL).

## Procedure (user)

1. Portal → your team → **Notebooks** → *Open JupyterHub*. Sign in with Entra ID (MFA).
2. Choose a profile:

| Profile | Node SKU family | Use |
|---|---|---|
| CPU small | D-series | data prep, light notebooks |
| GPU T4 | NCasT4_v3 | inference tests, small training |
| GPU A10 | NVadsA10_v5 | medium training, fine-tuning |
| GPU A100 | NC A100 v4 | large training (L / GPU-XL tiers only) |

3. Wait for *Server ready* (spot GPU first; falls back to on-demand per NodePool policy).
4. Read and write data with the pre-configured Workload ID credentials (`DefaultAzureCredential`): only `az://<account>/<team>/...`.
5. **Stop the server** when finished (*File → Hub Control Panel → Stop My Server*). Idle servers stop after 60 minutes.

## Operator checks

```bash
kubectl -n jupyterhub get pods -l component=singleuser-server -o wide
kubectl get nodeclaims -L karpenter.azure.com/sku-name,karpenter.sh/capacity-type
kubectl get events -A --field-selector source=karpenter --sort-by=.lastTimestamp | tail
```

## Verification

- `nvidia-smi` in a notebook terminal shows the GPU.
- OpenCost card on the team page shows the notebook cost within ~1 hour.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Profile not offered | Not in `aiml-gpu-users`, or team tier has no GPUs → RB-08 / RB-02 |
| Spawn timeout | Quota/SKU availability: check NodeClaim events (`SkuNotAvailable`, `QuotaExceeded`); try another GPU profile; platform raises Azure quota |
| `AuthorizationPermissionMismatch` on Blob | Accessing another team's container (blocked by design) or service account annotation missing (platform) |
| Spot eviction killed the session | Expected on spot; save work to Blob frequently; choose on-demand profile for long runs (if the tier allows) |

## Evidence

JupyterHub logs (spawn/stop with user), Entra sign-in log, OpenCost allocation.
