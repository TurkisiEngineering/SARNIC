# AGENTS.md — SARNIÇ S1 (`SRN-S1`)

Operating conventions for AI agents and automated workflows contributing to **SARNIÇ S1**.
Read [Issue #1](https://github.com/TurkisiEngineering/SARNIC/issues/1), [`spec/requirements.md`](spec/requirements.md), and [`spec/params.yaml`](spec/params.yaml) before starting any work package.

---

## 1. Environment & Tooling
- **Master CAD:** Siemens **NX 2206** running headless (`run_journal`).
- **Units:** Millimeters (`mm`) for all CAD models, drawings, and parameters unless explicitly noted in `spec/params.yaml`.
- **Parameter Loader:** Always read dimensions from `spec/params.yaml` via `tools/params.py` (`from tools.params import require, get`). Never hard-code dimensions that belong in `spec/params.yaml`.
- **Vendor CAD:** Stored outside git under `_vendor/<category>/` (git-ignored). **Never commit vendor STEP/CAD files** (licensing restriction); commit only our own clean envelope models under `ref/envelopes/`.
- **Scratch Directory:** Use `_work/` inside your checkout (git-ignored) for temporary NX logs and intermediate exports. Never stop a `run_journal` process you did not start.

---

## 2. Naming Scheme
All parts, assemblies, drawings, and NX journals follow:

```text
SRN-S1-<MODULE>-<nnn>
```

| Module Code | Meaning | Directory |
|---|---|---|
| `TONOZ` | Sheet-metal chassis (spine, end plates, U-shells, brackets) | `cad/nx/tonoz/` |
| `HAZNE` | Distro plate + integrated reservoir + DDC mount | `cad/nx/hazne/` |
| `SUTUN` | CPU water block (AM5 + LGA1851) | `cad/nx/sutun/` |
| `KEMER` | GPU water block (RTX 5070 FE) | `cad/nx/kemer/` |
| `ASM` | Top-level and sub-level assemblies | `cad/nx/asm/` |
| `ENV` | Clean keep-out / reference envelopes | `ref/envelopes/` |

Example: `SRN-S1-TONOZ-001.prt`, `SRN-S1-TONOZ-001.py` (journal), `SRN-S1-ENV-001.stp`.

---

## 3. Binding Engineering Rules
1. **Single Source of Truth:** Add any new dimension to `spec/params.yaml` first with `value`, `unit`, and `source` (standard section, datasheet URL, vendor STEP, or `decision`). Unknowns MUST be `value: null` with `# TODO(#<issue>)` — never invent numbers. Run `python tools/params.py --check` before committing.
2. **Interference Check:** Every modeled part MUST pass an interference check against `ref/envelopes/` before opening its PR.
3. **Wetted Materials:** Liquid-loop wetted surfaces (`HAZNE`, `SUTUN`, `KEMER`, radiator, fittings) are restricted to **copper, brass, nickel, cast PMMA, POM, and EPDM/FKM**. **Zero aluminium in the loop.**
4. **Re-runnable Journals:** NX journals live next to their part under `cad/nx/<module>/` and must execute cleanly from a fresh checkout.
5. **Git LFS:** Binary CAD, drawings, meshes, and images (`*.prt`, `*.stp`, `*.step`, `*.pdf`, `*.png`, `*.jpg`, `*.3mf`, `*.stl`) are tracked via Git LFS (`.gitattributes`).
6. **Ambiguity Escalation:** Do not guess ambiguous requirements. Escalate to the lead session and/or open a `question` issue on GitHub.

---

## 4. Branch & PR Workflow
- Work on a dedicated branch: `issue-<n>-<slug>`. Never push directly to `main` and never self-merge.
- One PR per issue or sub-task.
- PR title: `#<n> <short title>`.
- PR body must include:
  - Issue link (`Closes #<n>` or `Part of #<n>`).
  - Verification summary with measured values (e.g. `python tools/params.py --check`, interference check results, DFM checks).
  - Rendered PNG screenshots of CAD models (since NX headless cannot export images, render `STEP → PNG` with OCP/pyvista/matplotlib).
