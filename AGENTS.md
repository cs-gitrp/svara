# Working on Svara

- **Halves:** `backend/` (Python: evals, models, API, MCP server, the repo's checks) and `frontend/` (the web app). The engine both
  use is in `core/`: `svara-core` (Rust), `svara-wasm` (its WASM face) and `svara-schema` (the shared types, `Phrase` first).
  At the top: `evals/bars/`, `results/`, `docs/`, `adr/`.
- **Set up:** `cd backend && uv sync` (Python 3.12). Rust: stable, with the `wasm32-unknown-unknown` target.
- **Check:** `bash backend/tools/check.sh`: lint, types, tests, bars, GPU ledger, links, sound sources. `core/` gets its own when it lands.
- **The audio thread is sacred.** Nothing in the worklet allocates, waits, logs or touches the network after it has started.
- **One WASM file** runs in the browser and in the evals (ADR-0006). After a change in `core/`, rebuild it with `bash core/build.sh`
  and commit it: CI compares.
- **Pitch is in cents from the player's Sa.** Hertz only at the edges.
- **Grammar is data.** Raga and taal rules live in files with a source for each rule. Code never names a raga.
- **Pass bars** live in `evals/bars/`. A committed bar never changes: a deviation is a new dated file. A result names the bar file it is
  judged by, and that file must be older in git.
- **Numbers** in the app and the docs come from a file in `results/`. A target is called a target, synthetic data is called synthetic.
- **Sound:** never from YouTube or a streaming service (CI looks for it). Every media, font and model file is listed in `media.csv` with
  its maker and licence. Datasets stay in `data/`, outside git. Never read or copy AGPL code (SwaraSense, Essentia).
- **Rights travel with a phrase** and only get narrower: a phrase from a song can't be shared, one from a tab can't be saved.
- **GPU time** is logged in `results/gpu-ledger.csv`, one row per Kaggle run, failed runs included. At most 8 h a week.
- Commits: Conventional Commits, one or two lines. A branch per feature, merge commits only. Dates are never changed.
