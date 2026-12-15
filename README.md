# DocNova

A local production harness for Persian competency booklets. The controlled workflow produces editable Word files for expert review. The private [DocNova-Content](https://github.com/mjmadani07-dotcom/DocNova-Content) checkout holds the standards, shared evidence and versioned Word inputs.

## Setup

Use Python 3.11 or 3.12 in a dedicated virtual environment, Git, Node.js 20+, Pandoc and LibreOffice with `soffice` on PATH. Install licensed B Lotus and Times New Roman fonts on the rendering host. Use UTF-8 on Windows. Keep both repositories in separate directories. No service, model SDK or API key is needed by the local engine.

```sh
python -m pip install -r requirements-codex.txt
python -m docnova doctor
python -m unittest discover -s tests
python -m docnova inventory ../DocNova-Content
```

The inventory is a collection maintenance check. Production opens one assignment at a time. [Start or resume a booklet](CODEX-WORKFLOW.md) · [Acceptance](docs/BOOKLET-ACCEPTANCE.md) · [Architecture](docs/ARCHITECTURE.md)
