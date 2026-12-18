# Item selection and station-section workflow

The user's October 7 description and instruction to implement authorize this redesign. Keep the existing workbook and user-edited documentation. Generate a revised workflow copy beside it so the engineer can compare and keep reviewing the original.

Engineers first choose project items by description or code, filtered by discipline. The selected catalog record supplies prefix, suffix, full code, description, UOM, source status and source reference. Item Selection owns project item choices; Project & Estimate retrieves those fields and retains engineering price, rounding and payment decisions. The catalog is a cleaned local export with provenance, not a claim that its historical activity reflects current ECMS.

Next, Quantity Sections assigns a selected item to a stable discipline calculation record and an alignment, start station, end station, offset/side and phase. Stations are numeric feet formatted as 100+00.00, with a separate descriptive location. The existing Baselines tab remains reviewed-version history. Overlap, reversed station limits and missing assignments are flagged. Multiple items can cover the same section. Repeated uses of one item have separate calculation IDs and proofs.

Discipline schedules retrieve assignment and station metadata by stable calculation ID. Engineers enter dimensions, measured lengths/counts, factors, source revision and evidence there. Record locations do not depend on sorted row positions. Station span is shown as a reference, not automatically treated as measured marking length. Double yellow 4-inch markings can use two stripes, full coverage and an engineer-confirmed LF payment basis. Two station sections produce two quantities and two proof records; the item estimate sums them once.

Every assigned record has an internal Open Workup hyperlink. Section workup blocks show that record's item, station limits, measurement inputs, quantity and review state, with editable rough-calculation notes and reserved space for plan screenshots. Proofs stay associated with stable IDs. Existing detailed geometry and lump-sum workups remain available.

The macro-free workbook uses standard formulas, table editing and internal hyperlinks. It does not promise arbitrary JavaScript-like text completion inside an Excel cell. A typed search and filtered catalog results support choosing an exact item key; lookup formulas populate the rest. Browser support uses documented Excel functions, and actual Excel web behavior is reported if it cannot be tested. A prepared capacity is allowed only if it is clearly labeled and the extension method preserves stable IDs and entered measurements.

All generated files stay in PSE_Tool. External originals and network resources remain read-only. No website changes, Office security changes, fabricated XLSM, or unsupported current PennDOT specification assertions.
