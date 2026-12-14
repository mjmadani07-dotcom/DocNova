# Architecture — initial reference model

Status: provisional, to be mapped to the actual copied source.

| Layer | Responsibility |
|---|---|
| Desktop UI | Source selection, document editor, settings, previews, workflow control |
| Ingestion | Local extraction, provenance, asset IDs, supported tables/equations/images, optional OCR |
| Document model | Markdown/structured text, source references, asset mapping, validation |
| AI adapters | Optional provider interfaces, explicit consent, model discovery, bounded/cancellable requests |
| Conversion engine | Deterministic Markdown-to-Word pipeline and template/style configuration |
| Projects | Local persistence, recovery, revisions and asset portability |
| Platform integration | Windows launcher, local settings, OS credential store, optional Word/Pandoc/OCR |

Predecessor repository documentation describes Python, PySide6, Pandoc and optional Word COM/Tesseract. Verify exact modules, versions and dependencies in DocNova rather than assuming these match the local copy.

## Isolation boundary
Audit application metadata, package entry point, settings directory, OS credential service names, log/cache/temp paths, default output location, installer IDs and file associations. Shared read-only OS dependencies may be acceptable; shared mutable application state is not. Do not migrate or copy saved credentials automatically.

## Data flow and trust
Treat imported content and AI outputs as untrusted data; validate structure and paths. Keep local conversion offline. Network calls must be deliberate, bounded and directed to the configured provider. Credentials belong in the OS credential store. No real documents or secrets in Git or test fixtures.

## Required architecture evidence
Create an actual module map, dependency inventory, runtime-path inventory and source-to-output sequence after inspecting the copy. Document limitations and integration points with source paths and test references.
