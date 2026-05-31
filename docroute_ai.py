# PYTHON VERSION:
# 
# Python 3.12.13

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from PyPDF2 import PdfReader


MODEL_NAME = "gpt-5-nano"
BASE_DIR = Path(".")
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def load_client() -> OpenAI:
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY", "").strip().strip('"').strip("'")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing from .env")
    return OpenAI(api_key=key)


client = load_client()


IBES_PATTERN = re.compile(
    r"^ibes_(detail|summary)_history_docs_(\d+|primary_content)\.(pdf|txt|csv)$",
    re.IGNORECASE,
)

LSEG_PATTERN = re.compile(
    r"^lseg_news_docs(?:_(\d+|primary_content))?\.(pdf|txt)$",
    re.IGNORECASE,
)

PY_PATTERN = re.compile(r"^.+\.py$", re.IGNORECASE)


CSV_COLUMNS = [
    "file_name",
    "key",
    "item",
    "data_type",
    "format",
    "length",
    "start",
    "end",
    "comments",
]


def read_text_from_pdf(path: Path) -> str:
    collected = []
    with path.open("rb") as f:
        reader = PdfReader(f)
        for page in reader.pages:
            collected.append(page.extract_text() or "")
    return "\n".join(collected)


def read_text_from_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return read_text_from_pdf(path)
    return path.read_text(encoding="utf-8", errors="replace")


def write_output_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def output_csv_path(input_name: str) -> Path:
    return OUTPUT_DIR / f"{Path(input_name).stem}.csv"


def output_summary_path(input_name: str) -> Path:
    return OUTPUT_DIR / f"summary_{Path(input_name).stem}.txt"


def output_runlog_path(input_name: str) -> Path:
    return OUTPUT_DIR / f"{Path(input_name).stem}_run.txt"


def classify_filename(filename: str) -> str:
    lower = filename.lower()

    m = IBES_PATTERN.match(filename)
    if m:
        ext = m.group(3).lower()
        if ext == "pdf":
            return "ibes_pdf"
        if ext == "txt":
            return "ibes_txt"
        if ext == "csv":
            return "ibes_csv"

    if LSEG_PATTERN.match(filename):
        return "lseg"

    if PY_PATTERN.match(filename):
        return "python"

    return "invalid"


def clean_csv_response(raw: str) -> str:
    text = raw.strip()

    if text.startswith("```"):
        kept = []
        for line in text.splitlines():
            if line.strip().startswith("```"):
                continue
            kept.append(line)
        text = "\n".join(kept).strip()

    header = ",".join(CSV_COLUMNS)
    if not text.startswith(header):
        text = header + "\n" + text

    if not text.endswith("\n"):
        text += "\n"

    return text


def ask_model_for_csv(filename: str, document_text: str) -> str:
    system_prompt = """
You extract IBES table rows into raw CSV.

Return only CSV.
Do not return markdown.
Do not return explanations.
Do not use code fences.

The CSV header must be exactly:
file_name,key,item,data_type,format,length,start,end,comments

Instructions:
- Extract only actual table rows from IBES layout tables.
- Keep row order.
- Keep duplicate rows if they appear in different sections.
- file_name should be the current section heading, such as:
  Detail Estimates
  Excluded Estimates (US File)
  Excluded Estimates (NON-US File)
  Stop Estimate
  Actuals Data
  Go-Forward Actuals Data
  Summary Statistics
- If a string value is missing, use na.
- If a numeric value is missing, use 0.
- length/start/end must be integers.
"""

    user_prompt = f"""Filename: {filename}

Convert this IBES document content into CSV.

DOCUMENT:
{document_text}
"""

    response = client.chat.completions.create(
    model=MODEL_NAME,
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ],
)

    raw = response.choices[0].message.content or ""
    return clean_csv_response(raw)


def ask_model_for_summary(filename: str, document_text: str) -> str:
    system_prompt = """
You summarize LSEG / Refinitiv documentation.

Write a concise plain-text summary:
- around 5 to 10 sentences
- mention the main purpose
- mention the key sections or themes
- no markdown code fences
"""

    user_prompt = f"""Filename: {filename}

Summarize this document:

DOCUMENT:
{document_text}
"""

    response = client.chat.completions.create(
    model=MODEL_NAME,
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ],
)

    return (response.choices[0].message.content or "").strip() + "\n"


def handle_ibes_pdf(filename: str) -> None:
    print(f"-> IBES PDF: {filename}")
    src = INPUT_DIR / filename
    dst = output_csv_path(filename)
    text = read_text_from_pdf(src)
    csv_text = ask_model_for_csv(filename, text)
    write_output_text(dst, csv_text)


def handle_ibes_txt(filename: str) -> None:
    print(f"-> IBES TXT: {filename}")
    src = INPUT_DIR / filename
    dst = output_csv_path(filename)
    text = src.read_text(encoding="utf-8", errors="replace")
    csv_text = ask_model_for_csv(filename, text)
    write_output_text(dst, csv_text)


def handle_ibes_csv(filename: str) -> None:
    print(f"-> IBES CSV copy: {filename}")
    src = INPUT_DIR / filename
    dst = OUTPUT_DIR / filename
    shutil.copy2(src, dst)


def handle_lseg_file(filename: str) -> None:
    print(f"-> LSEG summary: {filename}")
    src = INPUT_DIR / filename
    dst = output_summary_path(filename)
    text = read_text_from_file(src)
    summary = ask_model_for_summary(filename, text)
    write_output_text(dst, summary)


def handle_python_file(filename: str) -> None:
    print(f"-> Running Python file: {filename}")
    src = INPUT_DIR / filename
    dst = output_runlog_path(filename)

    try:
        completed = subprocess.run(
            ["python", str(src)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        log_text = (
            f"script: {filename}\n"
            f"return_code: {completed.returncode}\n\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}\n"
        )
    except subprocess.TimeoutExpired:
        log_text = (
            f"script: {filename}\n"
            f"return_code: timeout\n\n"
            f"stdout:\n\n"
            f"stderr:\nExecution timed out after 30 seconds.\n"
        )

    write_output_text(dst, log_text)


def handle_invalid_file(filename: str) -> None:
    print(f"-> Ignored: {filename}")


def route_action_name(filename: str) -> str:
    return {
        "ibes_pdf": "handle_ibes_pdf",
        "ibes_txt": "handle_ibes_txt",
        "ibes_csv": "handle_ibes_csv",
        "lseg": "handle_lseg_file",
        "python": "handle_python_file",
        "invalid": "handle_invalid_file",
    }[classify_filename(filename)]


ACTION_FUNCTIONS = {
    "handle_ibes_pdf": handle_ibes_pdf,
    "handle_ibes_txt": handle_ibes_txt,
    "handle_ibes_csv": handle_ibes_csv,
    "handle_lseg_file": handle_lseg_file,
    "handle_python_file": handle_python_file,
    "handle_invalid_file": handle_invalid_file,
}


def make_tool(function_name: str, description: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": function_name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string"}
                },
                "required": ["filename"]
            },
        },
    }


TOOLS = [
    make_tool(
        "handle_ibes_pdf",
        "Use for valid IBES PDF files, including numbered page files and primary_content PDF files.",
    ),
    make_tool(
        "handle_ibes_txt",
        "Use for valid IBES TXT files, including numbered page files and primary_content TXT files.",
    ),
    make_tool(
        "handle_ibes_csv",
        "Use for valid IBES CSV files that should simply be copied to output.",
    ),
    make_tool(
        "handle_lseg_file",
        "Use for LSEG or Refinitiv documentation PDF/TXT files that should be summarized.",
    ),
    make_tool(
        "handle_python_file",
        "Use for Python scripts ending in .py.",
    ),
    make_tool(
        "handle_invalid_file",
        "Use for invalid or unsupported files.",
    ),
]


def choose_tool_with_llm(filename: str) -> str:
    response = client.chat.completions.create(
    model=MODEL_NAME,
    tool_choice="required",
    tools=TOOLS,
    messages=[
        {
            "role": "system",
            "content": (
                "You are a homework file-routing agent. "
                "Choose exactly one function for the filename."
            ),
        },
        {"role": "user", "content": f"Filename: {filename}"},
    ],
)

    tool_call = response.choices[0].message.tool_calls[0]
    parsed_args = json.loads(tool_call.function.arguments)
    chosen_name = tool_call.function.name
    requested_filename = parsed_args["filename"]

    # Final safety alignment
    expected_name = route_action_name(requested_filename)
    if chosen_name != expected_name:
        return "handle_invalid_file"

    return chosen_name


def run() -> None:
    all_files = sorted([p.name for p in INPUT_DIR.iterdir() if p.is_file()])

    if not all_files:
        print("No files found in ./input")
        return

    for filename in all_files:
        print(f"\nAnalyzing: {filename}")
        try:
            chosen = choose_tool_with_llm(filename)
            ACTION_FUNCTIONS[chosen](filename)
        except Exception as exc:
            print(f"-> Error processing {filename}: {exc}")


if __name__ == "__main__":
    run()