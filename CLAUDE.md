# CLAUDE.md — SARNIÇ S1 (SRN-S1)

Open-source sheet-metal Mini-ITX case with a custom liquid loop. Issues on
https://github.com/TurkisiEngineering/SARNIC are the work packages; issue #1 is the epic with the
locked decisions. Read #1 and the issue you work on (`gh issue view <n> -R TurkisiEngineering/SARNIC`)
before you start.

## Who does what
- A **lead session** runs the project: writes briefs, starts sub-sessions, reviews and merges PRs,
  makes design decisions. Sub-sessions do one issue (or one sub-task) each and open one PR.
- Sub-sessions do not merge, do not push to `main`, do not edit files outside their task.
  Need a decision? Ask the lead (SendMessage to the session that started you) — do not ask the user.
  If a requirement is genuinely ambiguous, also open a `question` issue on GitHub.

## Locked decisions beyond issue #1 (lead, 2026-12-01)
- GPU reference geometry = community STEP `_vendor/gpu/5070FE_REV2_BY_C4TALYST.STEP`
  (SolidWorks 2024 export, full card: PCB components, heatsink, shroud, fans, bracket, 12VHPWR).
  It replaces the physical scan of #9 for now; every value taken from it is marked
  `source: community STEP (C4TALYST), unverified` with an uncertainty.
- Radiator = **Alphacool NexXxoS ST30 280** (copper core, brass tanks).
- Reference boards / PSUs / pump / fittings are chosen by STEP availability (see `ref/vendor_sources.md`).
- NX runs only on this laptop (NX 2206 headless, `run_journal`). Several headless jobs may run side
  by side; never stop a `run_journal` you did not start; each job in its own work folder.

## Paths
- Repo (main checkout): `C:\NX_MCP_WORKSPACE\sarnic`. Sessions may work in their own git worktree.
- **Vendor files**: `C:\NX_MCP_WORKSPACE\sarnic\_vendor\<category>\` — always this absolute path,
  also from a worktree. Git-ignored, never committed (licence). Categories: `board`, `psu`, `gpu`,
  `riser`, `radiator`, `fan`, `pump`, `fitting`, `power`, `io`, `storage`, `dimm`, `cpu`.
- NX scratch: `_work/` inside your checkout (git-ignored).
- Python for STEP/mesh analysis outside NX: system `python` has OCP + build123d + trimesh;
  `C:\Users\marya\.venvs\cadgenbench\Scripts\python.exe` adds pyvista + open3d (renders).

## Rules (from #1, binding)
1. Every dimension comes from `spec/params.yaml`. A new value is added there first, with units and a
   `source` (standard section, datasheet URL, vendor STEP, or `decision`). Unknown = `null` +
   `TODO(#issue)`, never invented.
2. Every part passes an interference check against the envelopes in `ref/envelopes/` before its PR.
3. One PR per issue or sub-task, title `#<n> <short title>`, body links the issue (`Part of #n` or
   `Closes #n`), lists what was checked with measured values, and attaches images of the model
   (NX headless cannot export images: render STEP→PNG with OCP/pyvista/matplotlib).
4. Vendor STEP files are never committed; only our own envelope models.
5. Wetted materials: copper / brass / nickel / cast PMMA / POM / EPDM-FKM. No aluminium in the loop.
6. Naming: `SRN-S1-<MODULE>-<nnn>` (modules: TONOZ, HAZNE, SUTUN, KEMER, ASM, ENV). Units mm.
7. NX journals live in the repo next to their part (`cad/nx/<module>/`), re-runnable from a clean
   checkout; `.prt` and `.stp` go through Git LFS (`.gitattributes`).
8. Use the user-level skills: `nx-modeling-strategy` + `nx-journal-core` first, then the family skill
   (`nx-sheet-metal`, `nx-solid-features`, `nx-assemblies`, `nx-drafting`, ...).

## Commits / PRs
- Branch `issue-<n>-<slug>`; push; `gh pr create -R TurkisiEngineering/SARNIC`.
- End commit messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and PR bodies
  with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
