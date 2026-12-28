# Svara: start here

You are building **Svara**, the practice partner for Indian music that follows you: Chandan's wow project. Before any work:

1. Read `~/.claude/CONTEXT.md` (who Chandan is, how to talk, one PC shared by many sessions) and `~/.claude/state/svara.md` (where it
   stands, the mandate, what waits on him). Update that page in place as things change.
2. The plan: `README.md`, `docs/product/` (`PRD.md`: start at §1.1, the centre, and §12, the rivals; `REDTEAM.md`, `TRD.md`, `PLAN.md`
   with steps 1-142 and A1-A23, `EVALS.md`, `DATA.md`, `DESIGN.md`: §0 first) and `adr/`. The shared platform (Meridian) is in
   `../_shared/PLATFORM.md`. Commands and code rules: `AGENTS.md`.
3. Skills: `chandan-build` for everything, `chandan-design` before any screen, `conventional-push` for commits (no Claude attribution).

What decides an argument:
- **The centre is practice with a partner that follows, corrects in raga terms and remembers.** Lens is the door. Everything joins
  through one object, the phrase. A piece that doesn't connect isn't finished.
- **Real use beats clever.** Would a student open it again tomorrow? Would a stranger with no mic smile in 20 seconds?
- **"Better than X" is measured on the same clips or not said.** Never first, only or best. "Can't tell yet" is a real answer.
- **What people see is exactly what the system does.** No staged answers, no made-up numbers; rehearsal data says so.

Rules:
- Pass bars are set before results and never move. A missed bar is a result; publish it.
- This PC: no Docker, GT 730, 4 threads, 700 MB RAM kept free. Rust (GNU host, no Visual Studio) is in `E:/chandan/.tools/rust`:
  `source core/env.sh` puts it on the path. Heavy jobs one at a time
  through `bash /e/chandan/.tools/heavy.sh <cmd>` (separate words, not one quoted string). Docker and Kubernetes in GitHub Actions or
  Codespaces. In-browser models are judged on a phone, not here. Installs and caches on E:.
- Kaggle: `--accelerator NvidiaTeslaT4`, at most 8 GPU-hours a week for Svara, logged in `results/gpu-ledger.csv`. Distill and
  CardioSense go first: if they have a GPU job waiting, wait.
- Legal, in code and not only in words: never fetch audio from YouTube or a streaming service; tab audio is never saved; songs are
  never shared; no voice is copied without its owner; clips from non-commercial datasets never go to an outside model; never read or
  copy SwaraSense's or any other AGPL code.
- `DEFENSE.md` and `START-PROMPT.md` are for Chandan, not for readers of the repo: keep them in `private/` (git-ignored), with a copy of
  DEFENSE in `~/.claude/state/private/`.
- **GitHub gets one or two finished pieces a day** (Chandan, 26 Dec 2026), the rest waits on local branches.
  Commit dates are never changed: they prove the bars came first.
- **Backups go to the cloud only, never to C:** (Chandan, 28 Dec 2026). No local backup copies anywhere, and don't run
  `svara-bundle.sh` or `svara-snapshot.sh`: they write to C:. Unpushed branches and private files go to private storage, never to this
  public repo as a backup. How, and whether it is set up yet: `~/.claude/state/backup.md`.
- Never touch another session's working copy (`distill*`, `documind*`, `cardiosense*`, `cs-*`).
