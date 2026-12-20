# Discovery Studio Visualizer CPK capture

Discovery Studio Visualizer 2025 is installed at `C:\Program Files\BIOVIA\Discovery Studio 2025\bin\DiscoveryStudio2025.exe`. The geometry files beside this checklist are single-conformer PM6-optimized isolated structures, not transition-state complexes. The numeric steric descriptors in `steric_measurements.csv` were calculated from those coordinates; they were not measured by Discovery Studio.

## Step 1

1. Open `step1_pm6_optimized.sdf` in Discovery Studio Visualizer.
2. Select atom index 9 (1-based), the quinazoline C4 bearing Cl, and use the color/highlight command to mark it distinctly.
3. Right-click the structure in the 3D window, choose **Display Style**, then **CPK**.
4. Rotate to view the approach from the side opposite the C4–Cl bond (the idealized nucleophile approach direction). Keep the highlighted C4 visible.
5. Save a screenshot as `experiment/extra/discovery_studio/figures/fig_ds_cpk_step1.png`.

## Step 2

1. Open `step2_pm6_optimized.sdf`.
2. Select atom index 22 (1-based), the phenoxide C6 oxygen, and highlight it.
3. Right-click the structure in the 3D window, choose **Display Style**, then **CPK**.
4. Rotate to view the outward approach toward the primary alkyl chloride, away from the aryl C6–O bond. Keep the highlighted oxygen visible.
5. Save a screenshot as `experiment/extra/discovery_studio/figures/fig_ds_cpk_step2.png`.

The two PNG captures require a person at the GUI; no automated screenshot is represented as completed. If labels or atom indices are not shown, add a label for the selected atom before capture. The screenshots illustrate conformational geometry and do not establish a transition-state trajectory or quantify a steric barrier.

## Measurement status and interpretation

The captures remain incomplete. The values in `steric_measurements.csv` were computed from the saved optimized coordinates using virtual probes, not measured in Discovery Studio: 0.772 Å for step 1 and 3.243 Å for step 2. These geometric descriptors are not activation barriers or reaction-rate predictions. The structures are isolated-molecule conformers without an explicit solvent or transition state.
