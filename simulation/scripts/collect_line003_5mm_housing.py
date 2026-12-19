"""Merge line 003 5 mm housing traces into Ex/Ey/Ez/magnitude B-scans."""
from __future__ import annotations

import json
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
GRID = ROOT / "simulation" / "raster_scan" / "line003_5mm_housing"
OUT = ROOT / "simulation" / "results" / "line003_5mm_housing"
NTRACES = 601
TIME_WINDOW_NS = 10.0


def main() -> None:
    paths = [GRID / f"input{i}.h5" for i in range(1, NTRACES + 1)]
    if not all(p.exists() for p in paths):
        missing = sum(not p.exists() for p in paths)
        raise SystemExit(f"line 003 is incomplete; missing {missing} traces")
    OUT.mkdir(parents=True, exist_ok=True)
    fields = {}
    for comp in ("Ex", "Ey", "Ez"):
        fields[comp] = np.stack([read[p.name](p, comp) for p in paths], axis=0)
    fields["Esynthetic"] = np.sqrt(fields["Ex"] ** 2 + fields["Ey"] ** 2 + fields["Ez"] ** 2)
    tx_x = 3.1 - np.arange(NTRACES, dtype=np.float32) * 0.005
    rx_x = tx_x - 0.046
    np.savez_compressed(OUT / "line003_5mm_housing_components.npz", **fields,
                        tx_x_m=tx_x, rx_x_m=rx_x, y_m=np.float32(0.3),
                        scan_distance_m=np.arange(NTRACES, dtype=np.float32) * 0.005,
                        time_ns=np.arange(fields["Ex"].shape[1], dtype=np.float32) * (TIME_WINDOW_NS / max(fields["Ex"].shape[1] - 1, 1)))
    for comp, data in fields.items():
        magnitude = comp == "Esynthetic"
        vmax = float(np.percentile(data, 99.5)) if magnitude else float(np.percentile(np.abs(data), 99.5))
        vmax = vmax or 1.0
        fig, ax = plt.subplots(figsize=(12, 7), dpi=150)
        ax.imshow(data.T, aspect="auto", cmap="viridis" if magnitude else "seismic",
                  vmin=0 if magnitude else -vmax, vmax=vmax,
                  extent=[0, 3.0, TIME_WINDOW_NS, 0], origin="upper")
        ax.set_xlabel("Scan distance from right start (m; right-to-left)")
        ax.set_ylabel("Time (ns)")
        ax.set_title(f"Dongzhi-Nan line 003 | 5 mm | 100 mm housing | {comp}")
        fig.tight_layout()
        fig.savefig(OUT / f"line003_5mm_housing_{comp}.jpg", pil_kwargs={"quality": 92})
        plt.close(fig)
    manifest = {
        "line_no": 3, "traces": NTRACES, "trace_spacing_m": 0.005,
        "scan_length_m": 3.0, "y_m": 0.3, "time_window_ns": TIME_WINDOW_NS,
        "components": ["Ex", "Ey", "Ez", "Esynthetic"],
        "synthetic_definition": "sqrt(Ex^2 + Ey^2 + Ez^2)",
        "housing": {"footprint_m": [0.1, 0.1], "scan_union_m": [3.1, 0.1],
                     "thickness_m": 0.01, "epsilon_r": 2.5, "sigma_s_per_m": 0.01},
        "raw_trace_policy": "delete input*.h5 after successful merge",
    }
    (OUT / "results_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for p in [GRID / "input.h5", *paths]:
        p.unlink(missing_ok=True)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


class _Read:
    def __getitem__(self, _name: str):
        return self.read

    @staticmethod
    def read(path: Path, comp: str) -> np.ndarray:
        with h5py.File(path, "r") as h5:
            return np.asarray(h5["rxs"]["rx1"][comp], dtype=np.float32)


read = _Read()


if __name__ == "__main__":
    main()
