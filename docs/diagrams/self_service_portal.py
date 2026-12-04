"""Self-service portal (internal developer platform) diagrams, with tool icons.

Draws:
  ssp-architecture.png        how the portal sits on the platform (read path vs GitOps write path)
  ssp-e2e-lifecycle.png       the end-to-end golden path, onboarding to retirement
  ssp-flow-01..08-*.png       one swimlane per self-service process (actor lanes, numbered steps)

Icons: Azure architecture icons, project logos, Simple Icons (CC0) and Lucide (ISC) in ./icons.

Regenerate:
    pip install playwright && playwright install chromium   # once
    python docs/diagrams/self_service_portal.py
Writes PNGs to docs/self-service-portal/diagrams/
"""

from __future__ import annotations

import asyncio
import base64
import html
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICONS = HERE / "icons"
OUT = HERE.parent / "self-service-portal" / "diagrams"
W = 1920
PROJECT = "DevSecOps-Series · AI/ML platform on Azure AKS"

# ----------------------------------------------------------------- helpers


def uri(name: str) -> str:
    p = ICONS / name
    mime = "image/svg+xml" if p.suffix == ".svg" else "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def esc(t: str) -> str:
    return html.escape(t)


BASE_CSS = f"""
body {{ margin:0; background:#fff; font-family: Inter, "Segoe UI", Helvetica, Arial, sans-serif; color:#0f172a; }}
#c {{ width:{W}px; box-sizing:border-box; padding:18px 22px 22px; background:#fff; }}
h1 {{ margin:0; font-size:27px; letter-spacing:-.3px; }}
.sub {{ margin:6px 0 14px; font-size:13.5px; color:#475569; }}
i.b {{ font-style:normal; color:#fff; font-size:8.5px; font-weight:800; letter-spacing:.6px; padding:2px 5px; border-radius:4px; }}
.band {{ border:2px solid; border-radius:14px; padding:10px 14px 12px; margin-top:14px; }}
.band h2 {{ margin:0 0 8px; font-size:15px; }}
.band h2 em {{ font-style:normal; font-weight:500; color:#475569; font-size:12.5px; margin-left:8px; }}
.flow {{ display:flex; align-items:center; justify-content:space-between; }}
.step {{ text-align:center; font-size:11.5px; line-height:1.25; width:160px; }}
.step img {{ width:42px; height:42px; object-fit:contain; display:block; margin:0 auto 4px; background:#fff; border-radius:10px;
            padding:4px; box-shadow:0 1px 3px rgba(15,23,42,.2); }}
.step div::first-line {{ font-weight:700; }}
.arrow {{ font-size:24px; font-weight:700; }}
.foot {{ margin-top:10px; font-size:11px; color:#64748b; }}
"""


def chain(items, color):
    out = []
    for i, (icon, label) in enumerate(items):
        if i:
            out.append(f'<div class="arrow" style="color:{color}">&#10140;</div>')
        lines = "<br>".join(esc(x) for x in label.split("\n"))
        out.append(f'<div class="step"><img src="{uri(icon)}"><div>{lines}</div></div>')
    return "".join(out)


def page(title, body, css=""):
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>{esc(title)}</title>'
            f"<style>{BASE_CSS}{css}</style></head><body><div id=\"c\">{body}</div></body></html>")


# ----------------------------------------------------------- architecture

PORTAL_FEATURES = [
    ("lu-boxes.svg", "Software catalog", "services · models · APIs · teams · owners"),
    ("lu-layout-template.svg", "Golden-path templates", "Scaffolder: repos, PRs, workflow runs"),
    ("lu-book-open.svg", "TechDocs", "docs-as-code, runbooks, ADRs"),
    ("si-kubernetes.svg", "Kubernetes view", "pods, rollouts, events (read-only)"),
    ("argocd.png", "Argo CD status", "sync / health per component"),
    ("github-actions.png", "CI/CD runs", "GitHub Actions + security gates"),
    ("grafana.png", "Dashboards & SLOs", "Grafana · Prometheus · Loki"),
    ("opencost.png", "Cost insights", "OpenCost per team / namespace"),
    ("lu-shield-check.svg", "Security insights", "Trivy · Kyverno · Defender findings"),
    ("lu-badge-check.svg", "Scorecards", "production-readiness checks"),
    ("lu-bell.svg", "Notifications", "approvals, failures, expiries"),
    ("lu-scale.svg", "RBAC permissions", "Entra groups → Backstage policy"),
]


def architecture_html():
    feats = "".join(
        f'<div class="feat"><img src="{uri(i)}"><div><b>{esc(t)}</b><span>{esc(d)}</span></div></div>'
        for i, t, d in PORTAL_FEATURES
    )
    users = [("users.png", "Developers", "build & ship ML services"),
             ("lu-notebook-pen.svg", "Data scientists", "notebooks, training, models"),
             ("lu-user-check.svg", "Approvers", "team leads · CODEOWNERS · security"),
             ("lu-server-cog.svg", "Platform team", "owns portal, templates, guardrails")]
    ucards = "".join(f'<div class="u"><img src="{uri(i)}"><div><b>{t}</b><span>{d}</span></div></div>' for i, t, d in users)
    write = [("si-backstage.svg", "Template run\nas the user"),
             ("github.png", "Repo / PR\nin GitHub"),
             ("lu-clipboard-check.svg", "Approval\nCODEOWNERS · Env"),
             ("github-actions.png", "DevSecOps CI\n11 security gates"),
             ("terraform.png", "terraform.yml\nplan → apply"),
             ("argocd.png", "Argo CD\nsync from Git"),
             ("az-aks.png", "AKS + Azure\ndesired state")]
    read = [("si-kubernetes.svg", "Kubernetes API\nAKS RBAC Reader"),
            ("argocd.png", "Argo CD API\nread-only token"),
            ("prometheus.png", "Prometheus\nSLOs · alerts"),
            ("grafana.png", "Grafana\nembedded panels"),
            ("opencost.png", "OpenCost\ncost allocation"),
            ("trivy.png", "Trivy Operator\nCVE reports"),
            ("kyverno.png", "Policy Reporter\nKyverno results"),
            ("az-defender.png", "Defender for Cloud\nrecommendations")]
    found = [("az-postgresql.png", "PostgreSQL Flexible", "portal DB (private)"),
             ("az-key-vault.png", "Key Vault + ESO", "GitHub App key, client secret"),
             ("az-blob.png", "Blob Storage", "TechDocs site output"),
             ("az-managed-identity.png", "Workload Identity", "no stored Azure keys"),
             ("az-log-analytics.png", "Log Analytics", "portal + audit logs"),
             ("kyverno.png", "Kyverno + PSS", "portal pods restricted too")]
    fcards = "".join(f'<div class="u"><img src="{uri(i)}"><div><b>{t}</b><span>{d}</span></div></div>' for i, t, d in found)
    css = """
    .top { display:flex; gap:14px; align-items:stretch; }
    .col { border:2px solid; border-radius:14px; padding:10px 12px; }
    .col h3 { margin:0 0 8px; font-size:14px; }
    .u { display:flex; gap:9px; align-items:center; background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:7px; margin-bottom:7px; }
    .u img { width:34px; height:34px; object-fit:contain; }
    .u b { display:block; font-size:12.5px; } .u span { display:block; font-size:10.8px; color:#475569; }
    .edge { display:flex; flex-direction:column; justify-content:center; gap:10px; }
    .portal { flex:1; }
    .grid { display:grid; grid-template-columns: repeat(4, 1fr); gap:8px; }
    .feat { display:flex; gap:8px; align-items:center; background:#fff; border:1px solid #cbd5e1; border-radius:10px; padding:7px; }
    .feat img { width:32px; height:32px; object-fit:contain; flex:none; }
    .feat b { display:block; font-size:12.3px; } .feat span { display:block; font-size:10.5px; color:#475569; line-height:1.25; }
    .ph { display:flex; align-items:center; gap:10px; margin-bottom:8px; }
    .ph img { width:40px; height:40px; } .ph b { font-size:17px; } .ph span { font-size:12px; color:#475569; display:block; }
    .fgrid { display:grid; grid-template-columns: repeat(6, 1fr); gap:8px; }
    .fgrid .u { margin:0; }
    .rules { display:grid; grid-template-columns: repeat(4,1fr); gap:8px; font-size:12px; line-height:1.4; }
    .rules div { background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:8px; }
    .rules b { color:#0f766e; }
    """
    body = f"""
<h1>Self-service portal (Internal Developer Platform) on Azure AKS — architecture</h1>
<div class="sub">{esc(PROJECT)} · Backstage as the platform's front door · the portal reads live state but changes nothing directly:
every change is a Git commit, reviewed, scanned and reconciled by GitOps</div>
<div class="top">
  <div class="col" style="border-color:#334155;background:#f8fafc;width:270px"><h3>Who uses it</h3>{ucards}</div>
  <div class="col edge" style="border-color:#0369a1;background:#f0f9ff;width:230px">
    <h3 style="color:#0369a1">Front door</h3>
    <div class="u"><img src="{uri('az-entra.png')}"><div><b>Microsoft Entra ID</b><span>SSO (OIDC) · MFA · Conditional Access · groups → teams</span></div></div>
    <div class="u"><img src="{uri('az-waf.png')}"><div><b>App Gateway WAF_v2</b><span>DRS 2.1 · bot rules · TLS (AGIC ingress)</span></div></div>
    <div class="u"><img src="{uri('az-aks.png')}"><div><b>AKS namespace</b><span>backstage · 2 replicas · PDB · NetworkPolicy</span></div></div>
  </div>
  <div class="col portal" style="border-color:#0f766e;background:#f0fdfa">
    <div class="ph"><img src="{uri('si-backstage.svg')}"><div><b>AI/ML Self-Service Portal — Backstage</b>
      <span>deployed by Argo CD (app-of-apps, wave 5) · image built, scanned, signed by the DevSecOps pipeline · admitted by Kyverno</span></div></div>
    <div class="grid">{feats}</div>
  </div>
</div>
<div class="band" style="border-color:#7c3aed;background:#faf5ff">
  <h2 style="color:#6d28d9">Write path — GitOps only<em>templates create repos, open PRs and dispatch workflows with the requesting user's own GitHub token; the portal holds no Azure write role and no cluster write access</em></h2>
  <div class="flow">{chain(write, "#7c3aed")}</div>
</div>
<div class="band" style="border-color:#0369a1;background:#f0f9ff">
  <h2 style="color:#0369a1">Read path — live status in one place<em>read-only identities (Workload ID); users see only the entities their Entra groups own</em></h2>
  <div class="flow">{chain(read, "#0369a1")}</div>
</div>
<div class="band" style="border-color:#64748b;background:#f8fafc">
  <h2 style="color:#334155">Platform foundation reused from this repo<em>Terraform (terraform/stack) + Argo CD (argocd/app-of-apps)</em></h2>
  <div class="fgrid">{fcards}</div>
</div>
<div class="band" style="border-color:#0f766e;background:#fff">
  <h2 style="color:#0f766e">Design rules</h2>
  <div class="rules">
    <div><b>Golden paths, not gates.</b> The paved road is the fastest way; teams can leave it, but then own the extra work.</div>
    <div><b>Everything as code.</b> Every request ends as a commit, so it is reviewable, revertible and audited in Git.</div>
    <div><b>Same guardrails for everyone.</b> Portal requests pass the same CI gates, Kyverno and Azure Policy as hand-written changes.</div>
    <div><b>Platform as a product.</b> Roadmap from user research, adoption and DevEx metrics, versioned templates, SLOs for the portal.</div>
  </div>
</div>
<div class="foot">Logos are trademarks of their owners, used only to identify the products. Icons: Azure architecture icons, Simple Icons (CC0), Lucide (ISC).</div>
"""
    return page("SSP architecture", body, css)


# ----------------------------------------------------------- E2E lifecycle

KIND = {
    "self": ("SELF-SERVICE", "#16a34a"),
    "approve": ("APPROVAL", "#7c3aed"),
    "auto": ("AUTOMATED", "#2563eb"),
    "guard": ("GUARDRAIL", "#dc2626"),
}

STAGES = [
    ("ONBOARD", "#0f766e", "F1", [
        ("lu-user-plus.svg", "Onboard team", "portal form → tenant file PR", "self"),
        ("lu-clipboard-check.svg", "Platform review", "CODEOWNERS approve", "approve"),
        ("argocd.png", "Namespaces + quotas", "RBAC · NetworkPolicy · AppProject", "auto"),
        ("terraform.png", "Budget + identity", "Cost alert · Workload ID", "auto"),
    ]),
    ("ACCESS", "#0369a1", "F7", [
        ("az-entra.png", "Request access", "Entra access package", "self"),
        ("lu-user-check.svg", "Owner approves", "time-bound · reviewed", "approve"),
        ("lu-scale.svg", "Portal + AKS RBAC", "group sync hourly", "auto"),
    ]),
    ("CREATE", "#7c3aed", "F2", [
        ("lu-layout-template.svg", "New ML service", "golden-path template", "self"),
        ("github.png", "Repo from skeleton", "branch protection · CODEOWNERS", "auto"),
        ("lu-boxes.svg", "Catalog entry", "owner · system · docs", "auto"),
    ]),
    ("BUILD", "#1d4ed8", "F2", [
        ("github-actions.png", "DevSecOps CI", "SAST · SCA · secrets · IaC", "guard"),
        ("trivy.png", "Scan · sign · SBOM", "cosign · SLSA", "guard"),
        ("az-acr.png", "ACR by digest", "Defender-scanned", "auto"),
    ]),
    ("EXPERIMENT", "#ea580c", "F3/F4", [
        ("jupyterhub.png", "GPU notebook", "profile · idle culling", "self"),
        ("argo-workflows.png", "Training run", "portal → workflow_dispatch", "self"),
        ("lu-brain-circuit.svg", "Quality + ModelScan", "gate before promote", "guard"),
    ]),
    ("DEPLOY DEV", "#0891b2", "F2", [
        ("argocd.png", "GitOps sync", "dev on merge", "auto"),
        ("kyverno.png", "Admission", "signature · PSS", "guard"),
        ("zap.png", "DAST", "ZAP on dev", "guard"),
    ]),
    ("RELEASE", "#db2777", "F5", [
        ("lu-rocket.svg", "Promote to prod", "portal button", "self"),
        ("lu-gavel.svg", "Verify digests", "sig · provenance · CVE", "guard"),
        ("lu-clipboard-check.svg", "Prod approval", "Environment + window", "approve"),
    ]),
    ("OPERATE", "#d97706", "F6", [
        ("grafana.png", "SLOs & cost", "per service in portal", "self"),
        ("terraform.png", "Azure resource req.", "Terraform PR", "approve"),
        ("falco.png", "Runtime security", "Falco · Defender", "guard"),
    ]),
    ("RETIRE", "#64748b", "F8", [
        ("lu-trash-2.svg", "Decommission", "portal → removal PR", "self"),
        ("lu-clipboard-check.svg", "Owner + platform", "data retention check", "approve"),
        ("lu-archive.svg", "Prune + archive", "Argo CD prune · repo archived", "auto"),
    ]),
]


def lifecycle_html():
    cols = []
    for i, (stage, color, flow, cards) in enumerate(STAGES):
        cc = []
        for icon, t, d, k in cards:
            lbl, kc = KIND[k]
            cc.append(f'<div class="card"><img src="{uri(icon)}"><div class="txt"><b>{esc(t)}</b><span>{esc(d)}</span></div>'
                      f'<i class="b" style="background:{kc}">{lbl}</i></div>')
        cols.append(f'<div class="col"><div class="chev" style="background:{color}"><small>{flow}</small>{stage}</div>'
                    f'<div class="cards" style="border-color:{color}55">{"".join(cc)}</div></div>')
    legend = "".join(f'<span><i class="b" style="background:{c}">{l}</i></span> ' for l, c in KIND.values())
    css = """
    .cols { display:flex; gap:8px; align-items:stretch; }
    .col { flex:1; display:flex; flex-direction:column; min-width:0; }
    .chev { color:#fff; font-weight:800; font-size:14.5px; letter-spacing:.6px; padding:10px 0 10px 24px;
            clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%, 11px 50%); }
    .col:first-child .chev { clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%); padding-left:14px; }
    .chev small { font-size:10.5px; opacity:.85; margin-right:6px; }
    .cards { flex:1; margin-top:8px; border:2px solid; border-radius:12px; padding:7px; background:#f8fafc; }
    .card { position:relative; display:flex; align-items:center; gap:8px; background:#fff; border:1px solid #e2e8f0;
            border-radius:10px; padding:9px 6px 7px 6px; margin-bottom:9px; box-shadow:0 1px 2px rgba(15,23,42,.07); }
    .card img { width:32px; height:32px; object-fit:contain; flex:none; }
    .txt b { display:block; font-size:12px; line-height:1.2; }
    .txt span { display:block; font-size:10.4px; color:#475569; line-height:1.25; margin-top:2px; }
    .card i.b { position:absolute; right:5px; top:-7px; font-size:8px; }
    .bottom { display:flex; gap:14px; } .bottom .band { flex:1; }
    .loop { font-size:12.5px; line-height:1.6; } .loop b { color:#0f766e; }
    .legend { font-size:12px; color:#334155; }
    """
    body = f"""
<h1>Self-service portal — end-to-end golden path for an AI/ML team</h1>
<div class="sub">{esc(PROJECT)} · one portal from onboarding to retirement · F1–F8 refer to the process flows in 02-PROCESS-FLOWS.md ·
self-service where safe, human approval where risk or cost is real, automation and guardrails everywhere</div>
<div class="cols">{"".join(cols)}</div>
<div class="bottom">
  <div class="band loop" style="border-color:#0f766e;background:#f0fdfa">
    <h2 style="color:#0f766e">Platform-as-a-product loop</h2>
    <b>Measure</b> DORA (lead time, deploy frequency, change-fail rate, MTTR) · time-to-first-deploy · template adoption · DevEx survey &#10140;
    <b>Learn</b> office hours · portal feedback button · support tickets &#10140;
    <b>Improve</b> versioned templates and plugins, released through the same PR + CI path &#10140; <b>Announce</b> changelog in TechDocs
  </div>
  <div class="band legend" style="border-color:#cbd5e1;background:#fff">
    <h2>Legend</h2>{legend}
    <div style="margin-top:6px">SELF-SERVICE: user acts alone in the portal · APPROVAL: a named human must approve (PR review, GitHub Environment, Entra access package) ·
    AUTOMATED: pipelines / GitOps, no human · GUARDRAIL: a control that blocks or detects (scans, admission, policy)</div>
    <div style="margin-top:6px">Audit trail for every step: Git history + PR reviews · GitHub audit log · Argo CD events · Entra sign-in &amp; audit logs · Log Analytics</div>
  </div>
</div>
"""
    return page("SSP lifecycle", body, css)


# ----------------------------------------------------------- swimlanes

LANES = {
    "req": ("Requester", "#0f766e", "users.png"),
    "portal": ("Self-service portal", "#36BAA2", "si-backstage.svg"),
    "git": ("GitHub", "#334155", "github.png"),
    "appr": ("Approvers", "#7c3aed", "lu-user-check.svg"),
    "auto": ("Automation", "#2563eb", "github-actions.png"),
    "plat": ("AKS + Azure", "#0369a1", "az-aks.png"),
    "entra": ("Microsoft Entra ID", "#0078d4", "az-entra.png"),
}

# flow id, slug, title, subtitle, lanes, steps(lane, icon, title, detail, kind)
FLOWS = [
    ("01", "team-onboarding", "F1 · Team / project onboarding",
     "A new AI/ML team gets namespaces, quotas, RBAC, an Argo CD project, a budget and identities — from one form, through one reviewed PR.",
     ["req", "portal", "git", "appr", "auto", "plat"], [
        ("req", "lu-user-plus.svg", "Open template", "“Onboard an AI/ML team”", "self"),
        ("portal", "lu-list-checks.svg", "Validate form", "Entra group · cost centre · quota tier", "auto"),
        ("git", "lu-git-pull-request.svg", "PR: tenants/<team>.yaml", "+ terraform tenants entry", "auto"),
        ("auto", "github-actions.png", "CI checks", "schema · Kyverno CLI · conftest · plan", "guard"),
        ("appr", "lu-clipboard-check.svg", "Platform review", "CODEOWNERS approve quota tier", "approve"),
        ("git", "lu-circle-check.svg", "Merge to main", "audited in Git", "auto"),
        ("auto", "terraform.png", "terraform apply", "budget · Workload ID · KV prefix", "auto"),
        ("plat", "argocd.png", "Argo CD sync", "ns · ResourceQuota · RBAC · NetPol · AppProject", "auto"),
        ("portal", "lu-boxes.svg", "Team in catalog", "Group entity + owned resources", "auto"),
        ("req", "lu-bell.svg", "Notified", "welcome page · next steps", "self"),
     ]),
    ("02", "new-ml-service", "F2 · Create a new ML inference service (golden path)",
     "From template to a running, signed, monitored service in dev — repository, CI/CD, Helm values, Argo CD app and catalog entry generated together.",
     ["req", "portal", "git", "auto", "plat"], [
        ("req", "lu-layout-template.svg", "Choose template", "“FastAPI model service”", "self"),
        ("portal", "lu-list-checks.svg", "Parameters", "name · owner team · model · GPU?", "auto"),
        ("portal", "si-backstage.svg", "Scaffold skeleton", "Dockerfile · tests · chart values", "auto"),
        ("git", "lu-folder-git-2.svg", "Create repo", "branch protection · CODEOWNERS", "auto"),
        ("git", "lu-git-pull-request.svg", "PR to platform repo", "Argo CD app entry (ml-workloads)", "auto"),
        ("auto", "github-actions.png", "DevSecOps CI", "11 gates · build · scan · sign", "guard"),
        ("plat", "az-acr.png", "Push by digest", "ACR · SBOM + provenance", "auto"),
        ("plat", "argocd.png", "Sync to dev", "after team-lead merge", "approve"),
        ("plat", "kyverno.png", "Admission", "signature · PSS restricted", "guard"),
        ("portal", "lu-badge-check.svg", "Catalog + scorecard", "K8s · Argo CD · Grafana tabs", "auto"),
     ]),
    ("03", "gpu-notebook", "F3 · Request a GPU notebook workspace",
     "Data scientists start a JupyterHub server with the right image and GPU size; access comes from Entra groups, cost from NAP spot GPUs and idle culling.",
     ["req", "portal", "entra", "plat"], [
        ("req", "lu-notebook-pen.svg", "Request workspace", "portal “Notebooks” card", "self"),
        ("portal", "lu-scale.svg", "Check entitlement", "member of team + gpu-users group", "auto"),
        ("entra", "az-entra.png", "SSO to JupyterHub", "OIDC · MFA · group claims", "auto"),
        ("plat", "jupyterhub.png", "Pick profile", "CPU · T4 · A10 · A100 (quota)", "self"),
        ("plat", "karpenter.png", "NAP provisions GPU", "spot first · taints · limits", "auto"),
        ("plat", "az-blob.png", "Data via Workload ID", "team container only", "guard"),
        ("plat", "lu-timer.svg", "Idle culling", "stop after 60 min idle", "guard"),
        ("portal", "opencost.png", "Cost shown", "per user / team in portal", "auto"),
     ]),
    ("04", "training-run", "F4 · Run a training pipeline and register a model",
     "The portal dispatches the existing run-training-pipeline.yml; Argo Workflows trains (optionally Ray tuning), the quality and ModelScan gates decide promotion.",
     ["req", "portal", "auto", "plat", "appr"], [
        ("req", "lu-play.svg", "Run training", "model · dataset · Ray on/off", "self"),
        ("portal", "si-backstage.svg", "github:actions:dispatch", "run-training-pipeline.yml", "auto"),
        ("auto", "github-actions.png", "Workflow (dev env)", "OIDC → AKS: create Workflow only", "auto"),
        ("plat", "ray.png", "Ray tuning", "KubeRay job on GPU pool", "auto"),
        ("plat", "argo-workflows.png", "Train + evaluate", "Argo Workflows DAG", "auto"),
        ("plat", "lu-brain-circuit.svg", "Quality + ModelScan", "accuracy ≥ gate · no unsafe ops", "guard"),
        ("plat", "az-blob.png", "Register version", "Blob registry + security.json", "auto"),
        ("appr", "lu-clipboard-check.svg", "Promote approval", "prod environment reviewers", "approve"),
        ("req", "lu-bell.svg", "Result in portal", "run link · metrics · model card", "self"),
     ]),
    ("05", "release-to-prod", "F5 · Release a service to production",
     "One portal action starts promote-prod.yml: the exact dev digests are re-verified, a prod PR is opened, approvals and the change window apply.",
     ["req", "portal", "auto", "appr", "git", "plat"], [
        ("req", "lu-rocket.svg", "Request release", "service · change ticket ref", "self"),
        ("portal", "si-backstage.svg", "Dispatch workflow", "promote-prod.yml", "auto"),
        ("auto", "lu-file-signature.svg", "Verify signature", "cosign · build workflow identity", "guard"),
        ("auto", "lu-fingerprint.svg", "Verify provenance", "SLSA attestation", "guard"),
        ("auto", "trivy.png", "Re-scan + DAST", "no fixable HIGH/CRITICAL", "guard"),
        ("git", "lu-git-pull-request.svg", "Prod PR", "values-prod.yaml digests", "auto"),
        ("appr", "lu-clipboard-check.svg", "CAB / owners", "CODEOWNERS + prod Environment", "approve"),
        ("plat", "argocd.png", "Sync in window", "Argo CD prod sync window", "auto"),
        ("plat", "grafana.png", "Verify SLOs", "burn-rate · auto-rollback plan", "guard"),
     ]),
    ("06", "azure-resource-request", "F6 · Request an Azure resource (storage, secret, identity)",
     "Cloud resources are requested through a Terraform module form; plan output is posted to the PR, approval and apply follow the existing terraform.yml.",
     ["req", "portal", "git", "auto", "appr", "plat"], [
        ("req", "lu-database.svg", "Choose resource", "blob container · KV secret · identity", "self"),
        ("portal", "lu-list-checks.svg", "Form → tfvars", "allowed SKUs and regions only", "auto"),
        ("git", "lu-git-pull-request.svg", "PR to terraform/envs", "tenants.auto.tfvars", "auto"),
        ("auto", "terraform.png", "terraform plan", "comment on PR · cost estimate", "auto"),
        ("auto", "opa.png", "Policy checks", "conftest · Checkov · Trivy", "guard"),
        ("appr", "lu-clipboard-check.svg", "Approve", "team lead + platform", "approve"),
        ("auto", "terraform.png", "terraform apply", "OIDC · apply identity", "auto"),
        ("plat", "az-policy.png", "Azure Policy + Defender", "CIS audit · tags enforced", "guard"),
        ("portal", "lu-boxes.svg", "Resource in catalog", "Resource entity, owner set", "auto"),
     ]),
    ("07", "access-request", "F7 · Request access (team membership, prod read, break-glass)",
     "Access is granted through Entra ID Governance access packages: approval, time limit and periodic review are built in; Backstage and AKS RBAC follow the groups.",
     ["req", "portal", "entra", "appr", "plat"], [
        ("req", "lu-key-round.svg", "Request access", "portal “Access” page", "self"),
        ("portal", "lu-route.svg", "Deep link", "My Access · access package", "auto"),
        ("entra", "az-entra.png", "Policy check", "who may request · justification", "guard"),
        ("appr", "lu-user-check.svg", "Approve", "manager → resource owner", "approve"),
        ("entra", "az-entra.png", "Add to group", "time-bound (e.g. 90 d)", "auto"),
        ("portal", "lu-scale.svg", "Catalog sync", "Microsoft Graph · hourly", "auto"),
        ("plat", "az-aks.png", "AKS Azure RBAC", "group role assignment", "auto"),
        ("appr", "lu-timer.svg", "Access review", "quarterly · auto-remove", "guard"),
     ]),
    ("08", "decommission", "F8 · Decommission a service or offboard a team",
     "Retirement is a reviewed removal PR: data retention is confirmed, Argo CD prunes, Terraform destroys only the tenant's resources, the repo is archived.",
     ["req", "portal", "git", "appr", "auto", "plat"], [
        ("req", "lu-trash-2.svg", "Request removal", "service or team", "self"),
        ("portal", "lu-list-checks.svg", "Pre-checks", "no consumers · data retention", "guard"),
        ("git", "lu-git-pull-request.svg", "Removal PR", "app entry · tenant file · tfvars", "auto"),
        ("appr", "lu-clipboard-check.svg", "Owner + platform", "retention signed off", "approve"),
        ("plat", "argocd.png", "Argo CD prune", "workloads · namespace", "auto"),
        ("auto", "terraform.png", "terraform apply", "tenant resources only", "auto"),
        ("git", "lu-archive.svg", "Archive repo", "read-only · catalog orphan cleanup", "auto"),
        ("portal", "opencost.png", "Cost close-out", "final report to owner", "auto"),
     ]),
]


def swimlane_html(fid, title, subtitle, lanes, steps):
    lane_h, head_w, top = 112, 200, 0
    n = len(steps)
    col_w = (W - 44 - head_w) / n
    box_w, box_h = min(170, col_w - 22), 86
    height = lane_h * len(lanes)
    pos = []
    boxes = []
    for i, (lane, icon, t, d, k) in enumerate(steps):
        r = lanes.index(lane)
        x = head_w + i * col_w + (col_w - box_w) / 2
        y = top + r * lane_h + (lane_h - box_h) / 2
        pos.append((x, y))
        lbl, kc = KIND[k]
        boxes.append(
            f'<div class="sb" style="left:{x:.0f}px;top:{y:.0f}px;width:{box_w:.0f}px;height:{box_h}px;border-color:{kc}">'
            f'<span class="num" style="background:{kc}">{i + 1}</span><i class="b" style="background:{kc}">{lbl}</i>'
            f'<img src="{uri(icon)}"><b>{esc(t)}</b><span class="d">{esc(d)}</span></div>')
    paths = []
    for i in range(n - 1):
        (x1, y1), (x2, y2) = pos[i], pos[i + 1]
        sx, sy = x1 + box_w, y1 + box_h / 2
        ex, ey = x2, y2 + box_h / 2
        mx = (sx + ex) / 2
        d = f"M{sx:.0f},{sy:.0f} H{mx:.0f} V{ey:.0f} H{ex - 3:.0f}" if abs(sy - ey) > 1 else f"M{sx:.0f},{sy:.0f} H{ex - 3:.0f}"
        paths.append(f'<path d="{d}" />')
    rows = "".join(
        f'<div class="lane" style="top:{r * lane_h}px;height:{lane_h}px;background:{"#f8fafc" if r % 2 else "#fff"}">'
        f'<div class="lh" style="border-color:{LANES[k][1]}"><img src="{uri(LANES[k][2])}"><span>{esc(LANES[k][0])}</span></div></div>'
        for r, k in enumerate(lanes))
    legend = " ".join(f'<i class="b" style="background:{c}">{l}</i>' for l, c in KIND.values())
    css = f"""
    .sw {{ position:relative; width:{W - 44}px; height:{height}px; border:2px solid #cbd5e1; border-radius:12px; overflow:hidden; }}
    .lane {{ position:absolute; left:0; right:0; border-bottom:1px dashed #cbd5e1; }}
    .lh {{ position:absolute; left:0; top:0; bottom:0; width:{head_w - 14}px; display:flex; align-items:center; gap:8px; padding-left:12px;
           border-right:5px solid; background:#f1f5f9; font-weight:700; font-size:13.5px; box-sizing:border-box; }}
    .lh img {{ width:30px; height:30px; object-fit:contain; }}
    svg {{ position:absolute; left:0; top:0; }}
    svg path {{ fill:none; stroke:#475569; stroke-width:2; marker-end:url(#ah); }}
    .sb {{ position:absolute; box-sizing:border-box; background:#fff; border:2px solid; border-radius:11px; text-align:center;
           padding:7px 6px 4px; box-shadow:0 2px 4px rgba(15,23,42,.12); }}
    .sb img {{ width:28px; height:28px; object-fit:contain; display:block; margin:0 auto 3px; }}
    .sb b {{ display:block; font-size:11.6px; line-height:1.15; }}
    .sb .d {{ display:block; font-size:10px; color:#475569; line-height:1.2; margin-top:2px; }}
    .num {{ position:absolute; left:-9px; top:-9px; width:21px; height:21px; border-radius:50%; color:#fff; font-size:11px; font-weight:800;
           display:flex; align-items:center; justify-content:center; }}
    .sb i.b {{ position:absolute; right:5px; top:-8px; font-size:7.5px; }}
    .lg {{ margin-top:10px; font-size:12px; color:#334155; }}
    """
    svg = (f'<svg width="{W - 44}" height="{height}"><defs><marker id="ah" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto">'
           f'<path d="M0,0 L9,4.5 L0,9 z" style="fill:#475569;stroke:none;marker-end:none"/></marker></defs>{"".join(paths)}</svg>')
    body = (f'<h1>{esc(title)}</h1><div class="sub">{esc(subtitle)}</div>'
            f'<div class="sw">{rows}{svg}{"".join(boxes)}</div>'
            f'<div class="lg">{legend} &nbsp; Steps are numbered in order; the step table, tools and SLA for this flow are in '
            f'02-PROCESS-FLOWS.md and runbook RB-{int(fid) + 1:02d}. &nbsp;·&nbsp; {esc(PROJECT)}</div>')
    return page(title, body, css)


# ----------------------------------------------------------- render


async def shoot(items):
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width": W, "height": 1200}, device_scale_factor=2)
        with tempfile.TemporaryDirectory() as td:
            for name, doc in items:
                f = Path(td) / f"{name}.html"
                f.write_text(doc, encoding="utf-8")
                await pg.goto(f.as_uri())
                await pg.locator("#c").screenshot(path=str(OUT / f"{name}.png"))
                print("wrote", (OUT / f"{name}.png").relative_to(HERE.parent.parent))
        await browser.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    items = [("ssp-architecture", architecture_html()), ("ssp-e2e-lifecycle", lifecycle_html())]
    for fid, slug, title, sub, lanes, steps in FLOWS:
        items.append((f"ssp-flow-{fid}-{slug}", swimlane_html(fid, title, sub, lanes, steps)))
    asyncio.run(shoot(items))
