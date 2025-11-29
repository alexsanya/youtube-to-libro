import asyncio
import os
from pathlib import Path

import aiofiles
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openrouter import OpenRouterProvider


async def format_single_file(
    agent: Agent,
    input_path: Path,
    output_path: Path,
    semaphore: asyncio.Semaphore,
    index: int,
) -> dict:
    """Process one file: read -> format via OpenAI -> save"""
    async with semaphore:
        try:
            # Read input file
            async with aiofiles.open(input_path, "r", encoding="utf-8") as f:
                text = await f.read()

            # Validate non-empty
            if not text.strip():
                return {"status": "error", "index": index, "message": "Empty file"}

            print(f"[{index:02d}] Processing: {input_path.name}")

            # Format with OpenAI via PydanticAI
            prompt = f"Format this text in Markdown, don't use emoji and don't output anything else:\n\n{text}"
            result = await agent.run(prompt)
            formatted_text = result.output

            # Ensure output directory exists
            output_path.parent.mkdir(exist_ok=True)

            # Write output file (always overwrite)
            async with aiofiles.open(output_path, "w", encoding="utf-8") as f:
                await f.write(formatted_text)

            print(f"[{index:02d}] ✓ Saved to {output_path.name}")
            return {
                "status": "success",
                "index": index,
                "input": str(input_path),
                "output": str(output_path),
            }

        except FileNotFoundError:
            return {"status": "error", "index": index, "message": "File not found"}
        except Exception as e:
            return {
                "status": "error",
                "index": index,
                "message": f"Error: {str(e)}",
            }


async def main():
    """Main orchestrator"""
    # Load environment
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    base_url = os.getenv("OPENROUTER_BASE_URL")

    if not api_key:
        print("ERROR: OPENROUTER_API_KEY not found in .env file")
        return

    # Create OpenRouter provider
    provider = OpenRouterProvider(api_key=api_key)

    # Create model with OpenRouter provider
    model = OpenAIChatModel(
        "google/gemini-3-pro-preview",
        provider=provider,
    )

    # Create PydanticAI agent
    agent = Agent(
        model=model,
        system_prompt=(
            "You are a text formatter. Format the provided text in Markdown. "
            "Do not use emoji. Do not add any commentary or explanation. "
            "Output only the formatted Markdown text."
        ),
    )

    # Discover input files
    paragraphs_dir = Path("paragraphs")
    input_files = sorted(paragraphs_dir.glob("[0-9][0-9]-*.txt"))

    if not input_files:
        print("ERROR: No files found in paragraphs/")
        return

    print(f"Processing {len(input_files)} files with max 5 concurrent requests...\n")

    # Create file pairs (input -> output)
    file_pairs = []
    for idx, input_path in enumerate(input_files, 1):
        stem = input_path.stem  # e.g., "01-uDJMQqJ67E8"
        output_path = Path("formatted") / f"{stem}.md"
        file_pairs.append((input_path, output_path, idx))

    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(5)

    # Create tasks
    tasks = [
        format_single_file(agent, input_path, output_path, semaphore, idx)
        for input_path, output_path, idx in file_pairs
    ]

    # Execute all tasks concurrently (with semaphore limiting to 5)
    results = await asyncio.gather(*tasks)

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    success_count = sum(1 for r in results if r["status"] == "success")
    error_count = sum(1 for r in results if r["status"] == "error")

    print(f"✓ Success: {success_count}")
    print(f"✗ Errors:  {error_count}")

    if error_count > 0:
        print("\nErrors:")
        for r in results:
            if r["status"] == "error":
                print(f"  [{r['index']:02d}] {r['message']}")


if __name__ == "__main__":
    asyncio.run(main())
