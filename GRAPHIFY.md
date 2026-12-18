# Graphify for PSE_Tool

Graphify 0.9.77 is installed with pipx. The executable is:
`C:\Users\matthew.lemmo\.local\bin\graphify.exe`

The graph now includes the quantity, review, source, costing and export application code. The resource-guide semantic layer remains proposal context; its statements are not independently verified PennDOT requirements. Runtime data, evidence copies, dependencies and output packages are excluded by `.graphifyignore`.

## Register Graphify with this project

Run these commands in your own PowerShell window:

```powershell
Set-Location 'C:\Users\matthew.lemmo\.claude\claude-workspace\PSE_Tool'
& "$env:USERPROFILE\.local\bin\graphify.exe" install --project --platform codex
```

This installs the Graphify skill and references in this project's `.agents/skills/graphify/`, writes Graphify guidance in `AGENTS.md`, and registers a hook in `.codex/hooks.json`. Codex's persistent graph guidance comes from `AGENTS.md`. This registration has not been performed here because the automatic approval service failed before it could authorize writing the protected configuration folders.

## Use the graph

From the project directory:

```powershell
& "$env:USERPROFILE\.local\bin\graphify.exe" query 'ECMS'
& "$env:USERPROFILE\.local\bin\graphify.exe" explain 'discover_prefixes'
Start-Process '.\graphify-out\graph.html'
```

You can also ask Codex to use Graphify to explain the project, locate functions, or trace relationships. The graph is at `graphify-out/graph.json`; the report is at `graphify-out/GRAPH_REPORT.md`.

After Python changes, refresh the code layer:

```powershell
& "$env:USERPROFILE\.local\bin\graphify.exe" extract . --code-only --max-workers 2
& "$env:USERPROFILE\.local\bin\graphify.exe" cluster-only . --no-label
```

The code extraction preserves the existing semantic layer. `--no-label` avoids separate LLM calls for community naming; Codex can name the communities from their contents. After resource-guide changes, ask Codex to refresh the semantic layer too.

## Initial coverage

The final code refresh contains 463 nodes and 1,446 edges. This includes domain calculations, the transactional service and HTTP API, native interface, exporter and workflow verification script. Runtime data, copied project examples and generated deliverables remain excluded.

- Included: seven archived Python scripts and `Additional Resources.txt`.
- Excluded: the other seven archived text files, including the large specification text and code snapshots.
- Excluded: two Publication 408 PDFs; Graphify's pipx environment lacks its PDF dependency.
- Excluded: thirteen CSV files; Graphify's default scanner does not classify CSVs. A curated schema/summary document can be added later without turning every price-history row into a graph node.

The initial graph has not read ECMS, AutoTAB, or external URLs. Graph edges cite local source files; resource-guide statements describe proposals, not verified implemented behavior.
