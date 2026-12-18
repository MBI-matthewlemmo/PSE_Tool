# Browser interface report

The native module interface implements project overview, quantity calculations with adjacent measurement evidence, pay item/specification editing, estimate composition and index sensitivity, finding dispositions, staged imports and explicit reconciliation, three-level independent review, source register and evidence upload, and release history/download. It uses local CSS and system fonts with no external asset or package dependency.

## API alignment

- Session authentication uses assigned Engineer/Reviewer/Administrator accounts, same-origin cookies and `X-PSE-Request: 1` for JSON mutations. Login defaults to username `engineer` and an empty password. The local credential-file hint is shown only when `/api/config` reports `demo_mode: true`.
- All project endpoints use `/api/projects/{id}/...`, including scenario and specification drafting. Source downloads use `/api/sources/{id}/file`.
- Quantity dimension inputs use the domain names `length`, `width`, `depth`, `thickness`, `density_lb_ft3` and explicit input units. Form values retain decimal strings; JavaScript numeric conversion is for display only.
- Item and quantity changes send expected revisions. Reviews send revision and current dependency fingerprint. Dispositions send current finding fingerprint and supporting reason/evidence, using service-supported decision codes.
- Imported revisions show matching source IDs and existing/incoming quantities before an explicit replace/supplement submission. CSV is read as text; XLSX is sent as base64. Original source links remain available.
- Cost creation and revision send both `label` and `name` for compatible service versions. Cost revision uses PATCH with `expected_revision`; engineers can select the review discipline, bid or contract subtotal base, and inclusive or subtotal calculation. Cost amounts and rates are decimal strings. Rates are fractions.
- API errors appear in the active form; conflicts advise reloading the current revision. Review controls depend on the assigned role and prerequisite checks. Release creation is disabled while readiness is false; the server independently rechecks it.

## Verification

`node --test --test-isolation=none tests/ui.test.mjs`: **15 tests passed**. Coverage includes markup escaping, status distinctions, decimal-string display, route allowlisting, dimensional inputs, assigned review roles, quantity/finding/discipline review prerequisites, explicit stable import matches, exact decimal differences, omitted-source preservation, cost revision payloads, and authority verification separated from file checksums.

Import preview displays current quantity, incoming quantity, and exact decimal difference only for stable compatible source/item/unit matches. Omitted imported identities are labeled “Not present in this source; preserved.” A source file checksum does not establish authority; the authority badge is verified only when the stored `verified` value is the boolean `true`.

`node --check web/app.js` and `node --check web/ui.js`: passed. The ordinary Node test runner cannot spawn child processes in this Windows sandbox (`EPERM`); the supported no-isolation flag runs the same tests successfully.

All live server/user content is rendered through DOM text nodes and property assignment; there is no `innerHTML` rendering. Hash route names are allowlisted. Dialog forms, source links, search, row evidence selection, and workflow actions are implemented with browser-native controls.

Browser integration and layout verification were assigned to the root task against the running service; the browser action was denied by automatic approval. No alternative browser surface was used. Local API, source, and artifact verification continues. The responsive CSS supports full navigation on laptops, compact navigation on tablets, horizontal table scrolling, accessible form labels and keyboard focus, and reduced-motion settings.
