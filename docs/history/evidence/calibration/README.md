# evidence/calibration/

Outputs from the **NB0b quota-calibration probe** land here.

The probe (see [../../docs/plan/KAGGLE-NOTEBOOK-SPEC.md](../../docs/plan/KAGGLE-NOTEBOOK-SPEC.md) §1.1) measures the real quota multiplier:

1. Read the quota counter on the account page.
2. Run a **15-minute** L4x4 notebook that does nothing but `nvidia-smi -L` and one 100-token generation.
3. Read the counter again; repeat for a 15-minute TPU v5e-8 notebook and a 15-minute CPU notebook.
4. Record `delta_quota_minutes / wall_minutes` for each in `kaggle_quota_calibration.json`.

**Why it matters:** the whole six-week schedule assumes `1 L4x4 hour = 2 quota-hours`, giving ~1.25 sessions/week. If the measured multiplier differs, substitute it into the spec's §6.2 formulas. **If the free TPU draws on the same pool, the SFT track is effectively dead** — the spec flags this as the largest single quota risk.
