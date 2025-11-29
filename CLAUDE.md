# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This project creates a book from YouTube video transcripts. It follows a three-stage pipeline:

1. **Transcript Extraction** (`main.py`): Fetches transcripts from YouTube URLs via ScrapeCreators API
2. **LLM Formatting** (`format_markdown.py`): Converts raw transcripts to formatted Markdown using PydanticAI
3. **Concatenation** (`concatenate_book.py`): Merges all formatted files into a single book

## Development Commands

### Setup
```bash
# Activate virtual environment (already exists at .venv/)
source .venv/bin/activate

# Install dependencies (uses uv or pip)
uv pip install -e .
# or
pip install -e .
```

### Running the Pipeline

**Step 1: Fetch transcripts**
```bash
python main.py
```
- Reads URLs from `videos-list.json`
- Fetches Spanish transcripts only
- Outputs to `paragraphs/NN-VIDEO_ID.txt` (e.g., `01-uDJMQqJ67E8.txt`)
- Requires `SCRAPE_CREATORS_KEY` in `.env`

**Step 2: Format with LLM**
```bash
python format_markdown.py
```
- Processes all `paragraphs/NN-*.txt` files
- Uses PydanticAI with OpenRouter (Gemini 3 Pro Preview)
- Outputs to `formatted/NN-VIDEO_ID.md`
- Requires `OPENROUTER_API_KEY` and `OPENROUTER_BASE_URL` in `.env`
- Always overwrites existing files in `formatted/`

**Step 3: Concatenate**
```bash
python concatenate_book.py
```
- Merges all `formatted/*.md` files in numeric order
- Creates `book.md` with `---` delimiters between chapters
- Note: Currently outputs to root directory (may need to update output path to `formatted/book.md`)

## Architecture Details

### File Naming Convention
All files use zero-padded numeric prefixes to maintain order:
- `NN-VIDEO_ID.txt` in `paragraphs/`
- `NN-VIDEO_ID.md` in `formatted/`
- The index starts at 1 and matches the position in `videos-list.json`

### Concurrency Model
Both `main.py` and `format_markdown.py` use:
- `asyncio.Semaphore(5)` to limit concurrent requests to 5
- `asyncio.gather()` for parallel processing
- Structured results with `{"status": "success"|"error", "index": int, ...}`

### LLM Integration (format_markdown.py)
- Uses **PydanticAI** framework with OpenRouter provider
- Model: `google/gemini-3-pro-preview`
- System prompt enforces Markdown output without emoji or commentary
- Each file is processed independently (no context sharing between files)

### Environment Variables (.env)
Required keys:
- `SCRAPE_CREATORS_KEY`: For YouTube transcript API
- `OPENROUTER_API_KEY`: For LLM formatting
- `OPENROUTER_BASE_URL`: OpenRouter endpoint (optional, defaults to standard URL)

## Directory Structure

```
.
├── main.py                  # Step 1: Fetch transcripts
├── format_markdown.py       # Step 2: LLM formatting
├── concatenate_book.py      # Step 3: Merge into book
├── videos-list.json         # Input: YouTube URLs
├── paragraphs/              # Output of Step 1 (raw transcripts)
├── formatted/               # Output of Step 2 (formatted markdown)
│   └── .obsidian/          # Obsidian vault configuration
├── formatted_old/           # Backup of previous formatting run
└── book.md                  # Output of Step 3 (final book)
```

## Key Behavior Notes

1. **Language Filtering**: `main.py` only processes Spanish transcripts, skips all others
2. **Idempotency**: `format_markdown.py` always overwrites existing formatted files
3. **Error Handling**: Both async scripts collect all results and print summary at end
4. **Obsidian Integration**: `formatted/` is an Obsidian vault for manual review/editing
5. **Index Preservation**: File numbering is critical - maintains chapter order from `videos-list.json`

## Modifying the Pipeline

**To add new videos:**
- Append URLs to `videos-list.json`
- Existing files won't be re-processed (check by video ID)

**To change LLM model:**
- Edit `format_markdown.py:78` - update model string
- Ensure OpenRouter supports the model

**To adjust formatting instructions:**
- Edit `format_markdown.py:85-89` - modify system prompt
- Consider also updating the user prompt at `format_markdown.py:33`

**To change concurrency:**
- Edit semaphore value in `main.py:134` or `format_markdown.py:110`
- Default is 5 concurrent requests
