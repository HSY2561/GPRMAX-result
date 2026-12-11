# Dongzhi-Nan gprMax results

## Current results: cleared B-scans (2026-12-11)

The current 21 horizontal and 30 vertical B-scans are the [cleared results](clear_result/README.md), reprocessed with the paper's background-removal chain: trace-mean removal (eq. 4) -> **subtract mean trace / background removal (eq. 5, previously missing)** -> zero-phase Butterworth 0.25-2.60 GHz -> adaptive-threshold wavelet denoising.

- [Browse the cleared gallery](clear_result/gallery.html)
- [Horizontal 21 lines](clear_result/horizontal/overview_horizontal.png) · [Vertical 30 lines](clear_result/vertical/overview_vertical.png)
- [Method, parameters and file index](clear_result/README.md)

The figures described below are the previous outputs, retained for reference; they do not include the mean-trace removal step.

---

The 21 horizontal B-scans cover 3 m across the Dongzhi-Nan concrete slab. Each comparison places a color section of the model above the simulated Ex/Ey/Ez magnitude at the same distance from the right-hand start. The radargrams use the 256-level white-to-black palette embedded in the field GPR2 files.

The magnitude panels use 301 original traces per line with a fixed, realized 50 mm antenna separation and a 10 mm interval. Selecting this acquisition geometry suppresses the alternating vertical bands. A shared nonlinear amplitude scale allows weak and strong returns to be compared across lines. The signed Raw Ex companion shows all 601 original traces on their nominal 5 mm distance axis.

- [Browse the 21 comparisons](simulation/results/latest_dynamic_21line/paper_grayscale/preview_gallery.md)
- [Find the PDF, 600 dpi PNG and JPG for each line](simulation/results/latest_dynamic_21line/paper_grayscale/)
- [Read the acquisition, filtering and display settings](simulation/results/latest_dynamic_21line/paper_grayscale/README.md)
- [Reproduce the section and magnitude figures](scripts/render_sections_and_bscans.py)

The separate vertical survey is under [竖向测线](simulation/results/竖向测线/).
