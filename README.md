# Dongzhi-Nan gprMax result archive

这是东至南钢筋混凝土板的 SolidWorks/ParaView/gprMax/实测雷达归档。当前模型以板中面为基准更新为 **3.0 m × 2.0 m × 0.45 m**，混凝土 Z 范围为 **-0.025…0.425 m**。

## 当前可复现实验

- gprMax：本机环境为 4.0.1；运行环境和输入文件见 `docs/experiment_manifest.json`。
- 10 mm 生产栅格：21 条水平测线、每线 301 道、10 mm 道间距、100 mm 线间距、10 ns 时间窗、X 极化；输入模板在 `simulation/raster_scan/global_10mm_fixed520/`。
- 5 mm、20 mm 参考、5 mm housing 线和 30 条竖向 Y 向测线均保留在 `simulation/raster_scan/` 和 `simulation/results/`。已删除未修复的旧 `global_10mm` 输入，避免把两套 10 mm 结果误认为同一实验。
- `simulation/raster_scan/latest_dynamic_21line/` 保留 21 条线的 601 道输入分块；对应的原始数值场不在当前仓库树中，`clear_result/` 只存当前清晰化图像和诊断图，不冒充原始场数据。
- 仿真输出包括 `.in`、`.h5`、`.out`、`.npz`、B-scan 图像、坐标 CSV、超曲线候选和处理清单；完整索引与 SHA256 在 `docs/data_inventory.json`。
- 当前运行没有使用随机数；`simulation/metadata/random_seeds.json` 明确记录 `seed=null`。

历史 SolidWorks/gprMax 小样例集中在 `simulation/legacy_outputs/`，与当前 0.45 m 板的生产扫描分开。分卷 ZIP、旧版 `paper_grayscale` 图、孤立预览图、旧未修复输入和字节级重复文件已从当前版本删除；删除清单见 `docs/cleanup_manifest.json`。

## 模型、材料和几何标签

- ParaView 状态文件：`model/东至南模型.pvsm`。
- VTP 与元数据：`model/paraview/`。
- 当前几何审核：`simulation/model_audit.json`，已核对 10 个 VTP 数据源和新的 0.45 m 混凝土边界。
- 几何标签：`docs/geometry_labels.json`、`model/paraview/*_metadata.json`。
- 材料参数：`docs/materials_database.json` 和 `simulation/geometry_10mm/materials.json`。

当前仿真材料为：混凝土 εr=6.0、σ=0.01 S/m；钢筋 εr=1.0、σ=1e6 S/m；泡沫使用 `eps` 近似，εr=1.05、σ=0；空气 εr=1.0、σ=0。水没有进入当前输入文件，仓库中保留为未指定项，不虚构水的参数。

## 实测数据

`real_data/raw/cartscan/` 保留本机 CartScan DataStorage 的 `.gpr2/.gps/.gp` 原文件；`real_data/raw/malags/` 保留 MALAGS/ReflexW 的 `.rad/.rd3/.add/.mrk/.cor` 原文件。解析索引在 `real_data/processed/`：

- `cartscan_gps_records.csv`：268 条可读 GPS 记录，包含原始时间戳、经纬度、原始第五字段；该字段单位没有在本地文件中明确，因此未擅自标成速度。机器人姿态流未发现，保留为 null。
- `malags_rad_headers.csv`：151 个 `.rad` 头部参数，包括采样点、道数、时间窗、距离间隔、天线间距和扫描范围。
- `real_data/raw_manifest.json`：原始文件路径、来源、大小和 SHA256。

CK2500/CartScan 的专有 `.gpr2` 仍按原字节归档，未强行转换成伪 A-scan；没有独立实测空洞坐标、尺寸和深度表，状态见 `docs/ground_truth_status.json`。仿真泡沫/空洞标签与实测真值严格分开。

## 统一命名和缺失字段

统一命名规则见 `docs/naming_convention.md`。所有数据都记录来源路径、大小和 SHA256；未提供的随机种子、机器人姿态、水材料和实测空洞真值使用 `null` 并在说明文件中解释。
