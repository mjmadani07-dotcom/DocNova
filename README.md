# DocNova

A local production harness for Persian competency booklets. The controlled workflow produces editable Word files for expert review. The private [DocNova-Content](https://github.com/mjmadani07-dotcom/DocNova-Content) checkout holds the standards, shared evidence and versioned Word inputs.

## Setup

Use Python 3.11 or 3.12 in a dedicated virtual environment, Git, Node.js 20+, Pandoc and LibreOffice with `soffice` on PATH. The DOCX specifies B Lotus and Times New Roman. Renderers may substitute locally when fonts are unavailable. The receipt then marks pagination as provisional and the editable DOCX remains deliverable. Use UTF-8 on Windows. Keep both repositories in separate directories. No service, model SDK or API key is needed by the local engine.

```sh
python -m pip install -r requirements-codex.txt
python -m docnova doctor
python -m unittest discover -s tests
python -m docnova inventory ../DocNova-Content
```

The inventory is a collection maintenance check. Production opens one assignment at a time. [Start or resume a booklet](CODEX-WORKFLOW.md) · [Acceptance](docs/BOOKLET-ACCEPTANCE.md) · [Architecture](docs/ARCHITECTURE.md)

## Editable Word indexes

The contents, tables, figures and appendices use unlocked native Word fields with cached results and a refresh request on open. After editing, choose **References → Update Table → Update entire table** in Word for each applicable index. Review pagination where the intended fonts are installed.

To create a separate format review copy of a registered Word baseline, use `python -m docnova index-copy ../DocNova-Content D1T1 D1T1-Word-Fields.docx`. This preserves the registered original and does not confer scientific or publication approval.
