from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def file_entry(path: Path, category: str) -> dict:
    return {"relative_path": rel(path), "category": category, "size_bytes": path.stat().st_size, "sha256": sha256(path)}


def parse_gps_file(path: Path, writer) -> int:
    count = 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, 1):
            fields = line.rstrip("\r\n").split("\t")
            if len(fields) < 6:
                continue
            writer.writerow({
                "source_file": rel(path),
                "line_number": line_no,
                "timestamp_raw": f"{fields[0]} {fields[1]}",
                "latitude_raw": fields[2],
                "latitude_hemisphere": fields[3],
                "longitude_raw": fields[4],
                "longitude_hemisphere": fields[5],
                "raw_field_5": fields[6] if len(fields) > 6 else "",
                "speed_mps": "",
                "robot_pose": "",
            })
            count += 1
    return count


def parse_rad_header(path: Path) -> dict:
    header = {"source_file": rel(path)}
    with path.open("r", encoding="latin-1", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip().lower().replace(" ", "_")
            header[key] = value.strip()
            if key == "material":
                break
    return header


def parse_input(path: Path) -> dict:
    directives: dict[str, list[str]] = {}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return directives
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("#"):
            continue
        key = line.split(":", 1)[0].strip().lower()
        directives.setdefault(key, []).append(line)
    return directives


def main() -> None:
    now = datetime.now(timezone.utc).isoformat()
    sim_files = []
    for path in (ROOT / "simulation").rglob("*"):
        if path.is_file() and path.suffix.lower() in {".in", ".h5", ".out", ".npz", ".csv", ".json", ".jpg", ".png", ".vtp", ".pvsm"}:
            sim_files.append(file_entry(path, "simulation"))
    legacy_files = []
    legacy = ROOT / "simulation" / "legacy_outputs"
    if legacy.exists():
        for path in legacy.rglob("*"):
            if path.is_file():
                legacy_files.append(file_entry(path, "legacy_output"))

    raw_files = []
    raw_root = ROOT / "real_data" / "raw"
    for path in raw_root.rglob("*"):
        if path.is_file():
            instrument = path.relative_to(raw_root).parts[0]
            raw_files.append(file_entry(path, instrument))
    (ROOT / "real_data" / "raw_manifest.json").write_text(
        json.dumps({"generated_utc": now, "files": raw_files}, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    processed = ROOT / "real_data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    gps_csv = processed / "cartscan_gps_records.csv"
    gps_fields = ["source_file", "line_number", "timestamp_raw", "latitude_raw", "latitude_hemisphere", "longitude_raw", "longitude_hemisphere", "raw_field_5", "speed_mps", "robot_pose"]
    gps_count = 0
    with gps_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=gps_fields)
        writer.writeheader()
        for path in sorted((raw_root / "cartscan").rglob("*.gps")):
            gps_count += parse_gps_file(path, writer)

    rad_csv = processed / "malags_rad_headers.csv"
    rad_headers = []
    for path in sorted((raw_root / "malags").rglob("*.rad")):
        rad_headers.append(parse_rad_header(path))
    keys = sorted({k for row in rad_headers for k in row})
    with rad_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rad_headers)

    in_files = sorted((ROOT / "simulation").rglob("*.in"))
    input_summary = [{"relative_path": rel(p), "directives": parse_input(p)} for p in in_files]
    manifests = {
        "generated_utc": now,
        "gprmax": {"version": "4.0.1", "seed": None, "seed_policy": "No random seed directive was found."},
        "model": {
            "dimensions_m": [3.0, 2.0, 0.45],
            "z_bounds_m": [-0.025, 0.425],
            "materials": "docs/materials_database.json",
            "geometry_labels": "docs/geometry_labels.json",
            "audit": "simulation/model_audit.json"
        },
        "simulation_inputs": input_summary,
        "simulation_files": sim_files + legacy_files,
        "measured_data": {
            "raw_manifest": "real_data/raw_manifest.json",
            "cartscan_gps_records": "real_data/processed/cartscan_gps_records.csv",
            "malags_rad_headers": "real_data/processed/malags_rad_headers.csv",
            "gps_record_count": gps_count,
            "robot_pose_available": False,
            "measured_void_ground_truth": "docs/ground_truth_status.json"
        }
    }
    (ROOT / "docs" / "experiment_manifest.json").write_text(
        json.dumps(manifests, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ROOT / "docs" / "data_inventory.json").write_text(
        json.dumps({"generated_utc": now, "simulation_file_count": len(sim_files), "legacy_file_count": len(legacy_files), "raw_file_count": len(raw_files), "simulation_files": sim_files + legacy_files, "raw_files": raw_files}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"simulation_files": len(sim_files), "legacy_files": len(legacy_files), "raw_files": len(raw_files), "gps_records": gps_count, "rad_headers": len(rad_headers)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
