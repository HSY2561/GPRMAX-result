# Cleared B-scans — current results (2026-12-11)

按论文《栗木功 2026 · 现代隧道技术》的图像处理链重跑后的**当前派生结果**，覆盖水平 21 线与竖向 30 线，共 51 条测线。旧版 `paper_grayscale` 图已从仓库清理；本目录是当前推荐查看的图像结果。

## 处理链

1. **逐道去均 / 去直流**（论文式 4）：每道减去自身时间均值。
2. **减去平均道 / 背景去除**（论文式 5，此前结果中缺失的关键步骤）：沿测线方向求平均道并逐道减去，压制直达波与全局水平同相轴。
3. **带通滤波**：四阶零相位 Butterworth 0.25–2.60 GHz，沿时间轴；采样率由 10 mm 三维 CFL 重建（`dt ≈ 19.2583 ps`，`fs ≈ 51.93 GHz`，末样 ≈ 10.0143 ns）。
4. **小波降噪**：论文对比自适应/软/硬阈值后采用自适应阈值。db4、3 层二维小波，逐子带 MAD 估计噪声 σ，3×3 邻域局部 Bayes 阈值 `thr = 3·σ²/√(local_energy − σ²)`，软阈值收缩。

逐分量（Ex/Ey/Ez）分别处理后再取模值 `√(Ex²+Ey²+Ez²)`；不对模值伪造正负号。

## 采集几何

| | 水平 21 线 | 竖向 30 线 |
| --- | --- | --- |
| 位置 | Y = 0 → 2 m，每 0.1 m | X 局部 1.25 → 2.70 m，每 50 mm |
| 跨度 | 3 m | 沿 Y 长 2 m |
| 道数 | 301（原始 601 道取奇数道） | 401（全部原始道） |
| 说明 | 共同 realized 50 mm Tx/Rx 偏移、10 mm 道距，消除交替竖条纹 | 名义 5 mm 道距、10 mm 网格量化，相邻重复道保留 |

## 目录

- `gallery.html` — 全部 51 条线 × 2 种图的可浏览画廊
- `horizontal/` — `line_XXX_clear_Ex.png`、`line_XXX_clear_magnitude.png`（各 21 张）、`overview_horizontal.png`、`manifest.json`
- `vertical/` — `line_XX_clear_Ex.png`、`line_XX_clear_magnitude.png`（各 30 张）、`overview_vertical.png`、`manifest.json`
- `test/` — 水平/竖向单线的五阶段对比图（原始 → 逐道去均 → 减平均道 → 带通 → 小波）与小波参数实验图
- `clear_pipeline.py` — 完整复现脚本（`--test` 出诊断图，`--all` 批量重跑）

## 显示规范

- signed Ex：零值中灰、正值黑、负值白；模值：零白、强幅值黑（实测 GPR2 白→黑调色板风格）。
- 每组内共用 99.5 分位裁剪（水平 `clip_Ex=7.421`、`clip_mag=11.657`；竖向 `clip_Ex=12.850`、`clip_mag=12.938`），跨线振幅可比。
- 未做逐道 AGC、插值补道、偏移成像或分区直方图增益（论文式 6）。小波收缩为温和强度，不损失双曲线弧。

## 复现

`clear_pipeline.py` 中的水平线源路径为本机绝对路径 `C:/gprmax_latest/results/line_NNN_components.npz`，该源数组未随仓库发布；竖向线 NPZ 在 `simulation/results/竖向测线/radar_profiles/`。因此本目录用于查看和引用当前派生图，不宣称水平线可以仅凭仓库独立重算。复现时按实际位置调整 `HORIZONTAL` / `VERTICAL`，并使用带 numpy / scipy / PyWavelets / Pillow / matplotlib 的 Python 环境。源文件 SHA256 与各步参数见两组 `manifest.json`。
