# Pavement marking station sections — review copy

Open **PSE-Pavement-Sections.xlsx** in desktop Excel, or upload it to OneDrive/SharePoint and open it in Excel for the web. Opening the local file in an ordinary web browser does not run Excel.

1. Keep the existing selected items, or enter an exact item code and **Pavement Markings** discipline on **Project Items**.
2. On **Quantity Sections**, fill an unused section's alignment, name, start/end station and phase. Each section includes all selected marking items. Use `100+00`, `250+00.50`, or numeric feet. Enter measured lengths separately from station limits.
3. Follow **Open Measurements**. In the section table, enter measurements, confirm the payment basis, and record evidence/revision/preparer. Horizontal scrolling reaches **Open Workup**, **Scope**, and manual calculation fields.
4. In the `.xlsx`, after adding items, reapply each defined section table's **Include = Yes** filter. When defining an unused section, expand that section's collapsed group first, then apply the filter. Active section tables have no row grouping, so an outline expansion cannot reveal their empty prepared slots.
5. Use **Retired** for unused scope; keep its earlier measurements and proof. Keep permanent Section IDs, Selection IDs and Calc IDs unchanged. Sort entire tables rather than individual input columns.

Capacity is **10 sections × 100 permanent project-item slots**. The other six discipline sheets are normally hidden. Existing selected items `0960-0002`, `0960-0009`, and `0960-0012`, calculation IDs and proof blocks, and accepted history are retained. Your first-section run remains **4,000 feet**, producing **8,000 LF** for two stripes. The second section remains **50,000 LF**, giving **58,000 LF** combined.

The visibility repair uses your latest saved workbook, including your tab order and **Project Items** rename. Each defined section shows only its three included item rows. Rows 1–9 and columns A–D are frozen. Section headings and table headers scroll with their section. The saved file was backed up under **backups** before the repair.

Automatic section headers are now prepared for the desktop version: a fixed display in rows 7 and 9 will show the current section and switch when the next section reaches the top of the scrolling area. This code is not installed or tested in Excel yet. The `.xlsx` keeps its existing behavior; its section headings scroll normally. See **support/README-Pavement-Desktop.md** for status and timer limits.

For manual baselines, let Excel recalculate, then copy values only from **Current Capture** calculations with **Scope <> Unused**, and item records with **Validation <> Unused**. Append to history; do not overwrite earlier records. Registry counts must equal the records actually copied. The workbook records decisions without authenticating identities.

## Delivery status

The `.xlsx` is the formula/manual review version. The original **PSE-Quantity-Workflow-Desktop.xlsm** is unchanged. **support/pavement-macro-candidate.xlsm** is a preserved-VBA staging file, not a finished desktop installation; its old macros have not been updated to operate the new section structure. Use the `.xlsx` for review.

Readable VBA and the native packaging script are in **support**. Automatic row visibility after item additions, project-item edits, section creation, workbook opening and marking-sheet activation is prepared. **PSE-Pavement-Sections-Desktop.xlsm has not been produced** because native Excel packaging is unavailable. The automatic actions and button bindings still require installation and native execution checks. The prepared script starts from the current `.xlsx`, imports the existing VBA through Excel, and makes a separate output without changing security settings. See **support/README-Pavement-Desktop.md**.

## Verification and limits

- Seven visibility/preservation regression checks pass against your saved source. Both active tables show exactly three rows. Active grouping is removed, unused sections stay collapsed, and the frozen pane ends at row 9 / column D. All original cells, formulas, column formatting, unrelated package parts, tab order, drawings, proof links and history match the backup.
- Earlier station-model and formula checks remain historical evidence from the station delivery. They are not fresh native Excel tests of this repair.
- The worksheet test engine does not implement FORMULATEXT. Those tests use a disclosed formula-text fixture; the delivered workbook retains the actual Excel function. Native formula-edit detection, review matching across multiple records, and blank-peer overlap exclusion still need Excel verification.
- Screen layouts were inspected. Schedules specify 11×17 landscape; workups specify letter portrait. Actual Excel pagination, new desktop buttons and Excel for the web behavior could not be verified.
- Excel automation failed with `0x80080005`. Automatic approval review could not execute the outside-sandbox packaging check because its service returned HTTP 404 for an unavailable API deployment. No security settings or unrelated Excel sessions were changed.

All output and support files stay in PSE_Tool. Original workbooks and network resources remain unchanged.
