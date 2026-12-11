# Grayscale Radargrams — 30 竖向测线

> **Previous output.** The current cleared B-scans are in [clear_result/vertical](../../../../clear_result/vertical/) ([method and gallery](../../../../clear_result/README.md)); they add the missing mean-trace / background-removal step (eq. 5) and adaptive-threshold wavelet denoising. This older set is kept for reference.

从 gprMax Ex/Ey/Ez 数值数据直接绘图，未对旧 JPG 去色。每条对比图依次为几何、未处理合成模值、Ex、Ey、Ez、处理后合成模值；无材料图例。时间纵轴、距离横轴，所有子图等宽对齐。

Ex/Ey/Ez 保留正负相位，零值为中灰、负值白、正值黑。合成模值均非负（零白、强幅值黑），不能视为带极性的实测电压。Ex/Ey/Ez 是同一次 X 极化源的三个接收分量，不是三种源极化的独立正演。

新后处理：1.5 ns 去沃 → 四阶零相位 Butterworth 0.25–2.60 GHz → 沿测线中值背景去除 → 连续时间增益（上限10倍）。增强合成先处理各有符号分量再取范数；未对原始合成模值伪造正负号。原始合成面板不处理，保留参照。

色阶按全部30条的99%分位固定；每类图独立归一化，故不同分量亮度不能用于绝对振幅比较。未做逐道AGC、局部修补、插值补道或偏移成像。增益也会放大噪声和多次反射；背景去除可能减弱连续界面反射。

原始30个NPZ保持字节不变。旧汇总脚本时间轴用linspace(0,10,521)，本次绘图依据10mm三维CFL及运行日志恢复约19.2583ps间隔（末样约10.0143ns），不改变样本、无时间零点标定。名义5mm道间距小于10mm计算网格，相邻重复道保留，重绘不提高物理分辨率。

individual/：150张300dpi JPG。comparison/：30张上下对比JPG和30份可编辑坐标文字的PDF。overview_30_lines.jpg：5列6行索引总览，应放大单图/PDF观察。processing_manifest.json记录全部参数、色阶、裁剪比例及源哈希；geometry_snapshot.json固定本次几何剖面。
