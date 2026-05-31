# DocRouteAI

An LLM-powered file routing and document processing pipeline that classifies input files, selects the appropriate processing action, and extracts or summarizes content using OpenAI tool calling.

## Overview

DocRouteAI is a Python automation pipeline that processes mixed document types through an AI-powered routing workflow. The system inspects files placed in an input directory, uses an LLM tool-calling decision step to determine how each file should be handled, and then applies the correct processing function.

The project supports I/B/E/S financial documentation PDFs, CSV files, text files, LSEG documentation, and Python scripts. Depending on the file type, it can extract structured IBES table data into CSV, summarize LSEG documentation, copy existing CSV files, or execute Python scripts and save run logs.

## What This Project Does

The pipeline:

1. Scans files from the `input/` directory
2. Classifies each file using OpenAI tool calling
3. Routes the file to the correct processing function
4. Extracts IBES PDF/TXT table layouts into structured CSV files
5. Summarizes LSEG / Refinitiv documentation
6. Copies already-structured CSV files to the output folder
7. Executes Python scripts and saves stdout/stderr logs
8. Writes all processed results to the `output/` directory

## Features

- LLM-powered file routing
- OpenAI tool/function calling
- PDF text extraction
- IBES table extraction to CSV
- LSEG document summarization
- Python script execution logging
- Rule-based validation after LLM tool selection
- Batch processing of mixed file types
- Lightweight file-system based workflow

## Tech Stack

- Python
- OpenAI API
- PyPDF2
- PyMuPDF
- Requests
- python-dotenv
- JSON
- Regex
- CSV

## Project Structure

```text
DocRouteAI/
│
├── docroute_ai.py
├── requirements.txt
├── pipeline_execution.png
├── README.md
├── .gitignore
│
├── input/
│   ├── ibes_detail_history_docs_primary_content.pdf
│   ├── ibes_summary_history_docs_primary_content.pdf
│   └── lseg_news_docs.pdf
│
└── output/
    ├── ibes_detail_history_docs_primary_content.csv
    ├── ibes_summary_history_docs_primary_content.csv
    └── summary_lseg_news_docs.txt
```

## Installation

Clone the repository:

```bash
git clone https://github.com/78himanshu/DocRouteAI.git
cd DocRouteAI
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Setup

Create a `.env` file in the project root:

```text
OPENAI_API_KEY=your_api_key_here
```

The `.env` file is excluded from version control.

## Usage

Place supported files inside the `input/` directory.

Then run:

```bash
python docroute_ai.py
```

Example output:

```text
Analyzing: ibes_detail_history_docs_primary_content.pdf
-> IBES PDF: ibes_detail_history_docs_primary_content.pdf

Analyzing: ibes_summary_history_docs_primary_content.pdf
-> IBES PDF: ibes_summary_history_docs_primary_content.pdf

Analyzing: lseg_news_docs.pdf
-> LSEG summary: lseg_news_docs.pdf
```

## Supported File Types

| File Type | Action |
|---|---|
| IBES PDF | Extracts table rows into CSV |
| IBES TXT | Extracts table rows into CSV |
| IBES CSV | Copies CSV to output |
| LSEG / Refinitiv PDF or TXT | Generates plain-text summary |
| Python script | Runs script and saves execution log |
| Unsupported file | Ignores file |

## Why This Matters

Enterprise document workflows often involve mixed file types that require different processing logic. DocRouteAI demonstrates how LLM tool calling can be used as a routing layer that chooses the correct downstream action while still keeping deterministic safety checks in the code.

This approach is useful for:

- Document intelligence
- File automation
- Financial documentation processing
- LLM tool calling workflows
- Metadata extraction
- Batch document routing
- AI-assisted data engineering

## Future Improvements

- Add support for nested folders
- Add structured JSON output
- Add confidence scores for routing decisions
- Add validation for extracted CSV rows
- Add CLI arguments for input/output folders
- Add async processing for large batches
- Add unit tests for routing rules

## Author

Himanshu Paithane

