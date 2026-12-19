# Unified data dictionary

| Field | Meaning | Unit | Missing value |
|---|---|---|---|
| `dataset_id` | Stable dataset identifier | text | never inferred |
| `source_type` | `simulation` or `measurement` | text | required |
| `model_id` | Geometry/material model identifier | text | required |
| `grid_m` | FDTD cell size | m | `null` when not applicable |
| `line_id` | Survey line number | integer | `null` for non-line data |
| `trace_id` | Trace index within line | integer | `null` for aggregate data |
| `timestamp` | Acquisition timestamp from source file | ISO/text | `null` when unavailable |
| `tx_xyz_m` / `rx_xyz_m` | Simulated antenna coordinates | m | `null` for raw proprietary data |
| `velocity_mps` | Measured platform velocity | m/s | `null` until unit is verified |
| `pose` | Robot attitude/pose | structured | `null` when no pose stream exists |
| `random_seed` | RNG seed | integer | `null` when deterministic/no RNG |
| `epsilon_r` | Relative permittivity | dimensionless | `null` when unspecified |
| `sigma_s_per_m` | Electric conductivity | S/m | `null` when unspecified |
| `sha256` | File integrity hash | hex | required for published files |

Simulation void labels and measured void ground truth use separate fields and files. `model/paraview/foam_defects_metadata.json` describes synthetic geometry; `docs/ground_truth_status.json` records that a measured void truth table was not found locally.
