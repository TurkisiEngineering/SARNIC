# Contributing to SARNIÇ S1 (`SRN-S1`)

Thank you for contributing to **SARNIÇ S1**, an open-source sheet-metal Mini-ITX workstation case with an integrated custom liquid-cooling loop.

---

## 1. Repository Layout

```text
spec/            requirements.md, params.yaml (single source of truth)
ref/envelopes/   clean reference keep-out envelopes (.prt + .stp, our own models only)
cad/nx/          Siemens NX 2206 master parts, assemblies, and re-runnable journals
release/         exported release deliverables: step/, dxf/, pdf/, bom/
docs/            build guide, DFM notes, assembly & render images
tools/           validation scripts (params.py, interference & export helpers)
```

---

## 2. CAD & Engineering Standards

- **CAD Master:** Siemens **NX 2206**, units in **millimeters (`mm`)**.
- **Naming Convention:** `SRN-S1-<MODULE>-<nnn>` where `<MODULE>` is one of `TONOZ`, `HAZNE`, `SUTUN`, `KEMER`, `ASM`, `ENV` (e.g., `SRN-S1-TONOZ-001`).
- **Parameters:** All key dimensions live in [`spec/params.yaml`](spec/params.yaml) with `value`, `unit`, and `source`. Validate changes with:
  ```bash
  python tools/params.py --check
  ```
- **No Vendor CAD in Git:** Never commit third-party/vendor STEP or CAD files (licence restriction). Place local vendor reference files in `_vendor/` (git-ignored) and commit only clean envelopes generated in `ref/envelopes/`.
- **Wetted Materials:** Only copper, brass, nickel, cast PMMA, POM, and EPDM/FKM may touch coolant. **No aluminium in the liquid loop.**
- **Git LFS:** Install Git LFS (`git lfs install`) before committing `.prt`, `.stp`, `.step`, `.pdf`, `.png`, `.jpg`, `.3mf`, or `.stl` files. Tracking rules are configured in [`.gitattributes`](.gitattributes).

---

## 3. Pull Request Checklist

Before opening a pull request against `main`, verify every item:

- [ ] Branch is named `issue-<n>-<slug>` and targets `main`.
- [ ] PR title follows `#<n> <short title>` and body links the issue (`Closes #<n>` or `Part of #<n>`).
- [ ] `python tools/params.py --check` passes with exit code `0`; no invented or unsourced dimensions.
- [ ] No vendor CAD files (`_vendor/`) or scratch files (`_work/`) are staged or committed.
- [ ] Every modified/added part passes an interference check against `ref/envelopes/` (report measured clearances in the PR description).
- [ ] NX journals live alongside their parts in `cad/nx/<module>/` and re-run cleanly.
- [ ] Rendered screenshots (`.png`) are attached for any geometry change.
- [ ] Large binary files (`.prt`, `.stp`, `.step`, `.pdf`, images) are tracked by Git LFS.

---

## 4. Licence

All original CAD models, scripts, drawings, and documentation in this repository are licensed under the **Apache License 2.0** (see [`LICENSE`](LICENSE)).
