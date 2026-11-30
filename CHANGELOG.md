# Changelog

All notable changes to BR-MANGUE Studio are recorded here.

## 1.4.12 — 2026-11-30

- Add an Excel source-class legend template, guidance and XLSX import.
- Consolidate CSV reports in a formatted workbook with labels in the selected interface language.
- Expand plots inside their tab and improve Linux text rendering.
- Label geographic maps in decimal degrees without in-map cartographic overlays.
- Separate original and migrated mangrove inundation in trajectory charts.
- Check for newer GitHub releases at startup without blocking the interface.

## [1.4.11] — 2026-11-27

- Under a negative annual sea-level increment, limit flooding propagation to
  neighboring cells with equal start-of-step relative elevation (within
  1e-12 m) in both continuous and persistent-block engines. Positive and zero
  increments retain the lower-neighbor propagation rule.
- Add regression coverage for both engines with negative, zero, and positive
  annual increments.

## [1.4.10] — 2026-11-25

- Make the full **Class mapping** panel vertically scrollable on smaller screens,
  including its guidance, mapping controls, and source-class table.
- Support mouse-wheel scrolling within the class-mapping panel.

## [1.4.9] — 2026-11-25

- Require explicit source-code mapping in new desktop projects; no provider-specific class legend is preselected.
- Make a user-provided CSV class-name legend optional and label-only.
- Rename the center-panel tab to “Simulation rules.”

## [1.4.8] — 2026-11-25

- Open the main window maximized on Linux after the splash screen closes.

## [1.4.7] — 2026-11-25

- Show the startup citation dialog after the splash screen closes and the main
  window is visible, keeping the dialog in front of the application.
- Update the citation displayed by the application to version 1.4.7.

## [1.4.6] — 2026-11-25

- Show the recommended software citation and Zenodo concept DOI at startup.
- Add **Help → Contact and support** with an email address for reporting
  software or model problems and requesting clarification.
- Provide both notices in English and Brazilian Portuguese.

## [1.4.5] — 2026-11-06

- Allow migrated mangrove to transition to its own flooded state in continuous
  and persistent-block runs. Flooded migrated cells leave the active mangrove
  extent and cannot propagate migration.
- Merge migration-receiving cover types under **Suitable for migration** while
  retaining original source codes and names in transition tables. Add a
  per-source-class migration summary and an optional source-legend CSV.
- Interpret legacy `Bare soil` assignments as **Blocked area**, which cannot
  receive mangrove migration. Source-class labels are optional and supplied by
  the user.

## [1.4.4] — 2026-10-21

- Restore the standard display palette, including purple Migrated mangrove
  and red Flooded mangrove. Standard inundated non-mangrove states use their
  parent colors; detailed state codes remain in rasters and tables.
- Separate five input classes from seven standard display groups, so
  internal Bare soil and Fixed class profiles are not added to default legends.
- Remove Bare soil from the custom behavior selector. Older saved profiles
  remain readable and their legacy label is translated to the current model
  category.
- Keep input mappings, simulation rules and existing project files unchanged.

## [1.4.3] — 2026-10-21

- Move exported state-map legends to a separate area sized from their rendered
  labels, with wrapping and no overlap with the map or coordinate labels.
- List states present in the full annual raster, using recorded cell counts
  so rare states are retained even when a reduced preview does not sample them.
- Use projected coordinates in kilometres for metric map exports and higher
  resolution previews; pad animation frames to prevent clipping.
- Read saved raster previews directly and reuse a compact sampling lookup in
  live panels instead of allocating a full raster grid for each preview.
- Add a distinct Blocked area profile to standard GUI and batch mapping.
  It prevents mangrove migration and retains a separate flooded state.
  Rename the standard anthropized label to Anthropized area; older project
  labels remain accepted. Bare-soil and fixed custom profiles are preserved.
- Add a state-figure rebuilding utility that uses saved rasters without
  executing any model steps.

## [1.4.2] — 2026-10-20

- Apply the bundled PNG window icon on Linux even when no Windows ICO is
  included, and provide several image sizes for desktop scaling.
- Display the application logo in the window header on both platforms.
- Register a stable Linux window class so the desktop can associate the
  window with the application launcher and logo.
- Add Help → Create Linux shortcuts and `--install-shortcuts` to create
  per-user application-menu, folder and available desktop launchers.
- Provide a Linux download archive with the executable, icon, shortcut
  helper, license and English/Brazilian Portuguese instructions.

## [1.4.1] — 2026-10-20

- Size Model rules table rows from the rendered font metrics so class labels
  remain readable on displays with larger fonts or scaling.
- Fit columns to class names, pixel counts, and translated headings, and add
  horizontal scrolling for long names in narrower windows.
- Preserve simulation rules, project settings, and raster outputs from 1.4.0.

## [1.4.0] — 2026-10-20

- Add optional calendar-based sea-level trajectories alongside the default
  constant annual rate. Import cumulative levels from CSV (`year,sea_level_mm`),
  preview the curve, interpolate between supplied years, and rebase changes to
  the initial raster year. Trajectories must cover the complete simulation;
  values outside their time range are rejected.
- Apply the corresponding annual increment in continuous and persistent-block
  execution, including the optional rate-dependent accretion formula. Fixed
  user-specified accretion remains independent of the sea-level curve.
- Embed source samples and their checksum in saved projects, and export the
  annual forcing table and provenance with each raster simulation. Provide
  English and Brazilian Portuguese controls for the new mode.
- Add in-app CSV examples and guidance on format, units, data sources,
  and spreadsheet preparation, with matching bilingual website instructions.
- Normalize constant and CSV forcing to the same numerical precision to avoid
  round-off-dependent state differences at exact flooding boundaries. Add a
  real-data boundary regression fixture and strict annual/decadal equivalence tests.
- Include all periodic memory observations in the reported RSS peak, so
  temporary allocations between annual checkpoints are represented.

## [1.3.0] — 2026-10-17

- Apply sediment accretion to every state configured with mangrove behavior,
  including migrated mangrove, without requiring the optional soil-suitability
  raster. The default accretion rate uses the annual sea-level-rise rate; users
  can still enter a fixed annual accretion rate or select the legacy soil-gated
  rule for reproducing earlier runs.
- Replace the fixed legacy land-cover state constants with a per-project state
  catalog. Configured class codes, behavior profiles, colors, and flooded
  states now drive continuous and persistent-block engines, output rasters,
  maps, trajectories, and transition reports.
- Use one derived state named `Migrated mangrove`; flooded states retain their
  source class name, and all state codes are recorded in run metadata and
  GeoTIFF tags.
- Rename state-raster outputs to English and show configured class assignments
  and behavior profiles in Model rules.

## [1.2.0] — 2026-10-12

- Add optional project-defined classes with custom names, colors, and existing
  model behavior profiles.
- Add fully user-defined class mapping. This mode starts with no standard
  categories selected and requires every raster code to be assigned or
  explicitly excluded.

## [1.1.0] — 2026-10-06

- Add a Brazilian Portuguese interface alongside English, the default language
  for new installations.
- Add an in-app language selector and save the preference between sessions.
- Localize desktop workflows, status messages, charts, and annual figure labels
  without changing project-file values or data columns.

## [1.0.1] — 2026-10-06

- Make frozen desktop builds prefer their bundled GDAL/PROJ databases over
  coordinate-library paths inherited from the host computer.
- Add a configurable maturation delay for migrated mangrove cells. The default
  is three complete annual steps; both engines preserve the age state.
- Add `migration_maturity_years` to project files, command-line execution, run
  metadata, and the user manual.

## [1.0.0] — 2026-09-21

This release consolidates the Python desktop application for the BR-MANGUE
cellular model and prepares a reproducible release workflow.

- Add continuous and persistent-block raster execution in the desktop workflow.
- Add annual trajectory, state-raster, transition, figure, and animation
  outputs.
- Record input provenance and detailed timing, memory, CPU, I/O, disk,
  throughput, and output-size measurements.
- Add CRS inspection and optional reprojection/alignment of input rasters.
- Add automated tests, contribution guidance, issue templates, citation
  metadata, and a reproducibility/benchmarking protocol.
- Add the Portuguese user manual for the Windows executable.

The scientific equivalence of the continuous and block engines should be
checked for each released build and documented with the benchmark protocol.
