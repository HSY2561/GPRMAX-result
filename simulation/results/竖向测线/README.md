# 竖向测线 — 灰度 B-scan（历史结果）

> **当前结果**：按论文式(4)/(5) 补齐「减去平均道」并重跑后的 30 条清晰化 B-scan 位于 [clear_result/vertical](../../../clear_result/vertical/)，方法与画廊见 [clear_result/README.md](../../../clear_result/README.md)。本目录保留数值场、几何剖面和 C-scan；旧版纸面灰度图已清理。

30/30 条已完成，测线长2m，线间距50mm，道间距名义5mm，X局部坐标1.25–2.70m。正演参数保持10ns、2.5GHz Ricker、X极化源、Tx/Rx z=0.58m、名义间距46mm、10mm计算网格。模型板厚0.45m。

- [原始三分量NPZ](radar_profiles/)
- [几何剖面](geometry_sections/)
- [C-scan](c_scan/)

旧紫色图、旧绝对值灰度图、旧重复排版已从当前文件目录移除；不重写Git历史。新图直接读取gprMax数值场，Ex/Ey/Ez保留正负号，合成模值明确为非负。清晰化图像请统一从仓库根目录 `clear_result/vertical/` 查看。
