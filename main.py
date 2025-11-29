import asyncio
import json
import os
from pathlib import Path

import aiofiles
import httpx
from dotenv import load_dotenv


async def fetch_transcript(
    session: httpx.AsyncClient,
    url: str,
    index: int,
    semaphore: asyncio.Semaphore,
    api_key: str,
) -> dict:
    """Fetch transcript for a single video URL."""
    async with semaphore:
        try:
            print(f"[{index}] Fetching transcript for: {url}")

            api_url = f"https://api.scrapecreators.com/v1/youtube/video/transcript?url={url}"
            response = await session.get(
                api_url,
                headers={"x-api-key": api_key},
                timeout=30.0,
            )
            response.raise_for_status()

            data = response.json()

            # Validate success
            if not data.get("success"):
                return {
                    "index": index,
                    "url": url,
                    "status": "error",
                    "message": "API returned success=false",
                }

            # Check language
            language = data.get("language", "")
            if language != "Spanish":
                return {
                    "index": index,
                    "url": url,
                    "status": "skipped",
                    "message": f"Non-Spanish video (language: {language})",
                }

            # Extract data
            video_id = data.get("videoId")
            transcript_text = data.get("transcript_only_text")

            if not video_id or not transcript_text:
                return {
                    "index": index,
                    "url": url,
                    "status": "error",
                    "message": "Missing videoId or transcript_only_text",
                }

            # Write to file
            output_dir = Path("paragraphs")
            output_dir.mkdir(exist_ok=True)

            filename = output_dir / f"{index}-{video_id}.txt"
            async with aiofiles.open(filename, "w", encoding="utf-8") as f:
                await f.write(transcript_text)

            print(f"[{index}] ✓ Saved to {filename}")
            return {
                "index": index,
                "url": url,
                "status": "success",
                "filename": str(filename),
            }

        except httpx.HTTPStatusError as e:
            return {
                "index": index,
                "url": url,
                "status": "error",
                "message": f"HTTP {e.response.status_code}: {e.response.text[:100]}",
            }
        except httpx.TimeoutException:
            return {
                "index": index,
                "url": url,
                "status": "error",
                "message": "Request timeout",
            }
        except json.JSONDecodeError:
            return {
                "index": index,
                "url": url,
                "status": "error",
                "message": "Invalid JSON response",
            }
        except Exception as e:
            return {
                "index": index,
                "url": url,
                "status": "error",
                "message": f"Unexpected error: {str(e)}",
            }


async def main():
    """Main function to process all videos."""
    # Load environment variables
    load_dotenv()
    api_key = os.getenv("SCRAPE_CREATORS_KEY")

    if not api_key:
        print("ERROR: SCRAPE_CREATORS_KEY not found in .env file")
        return

    # Load video URLs
    try:
        with open("videos-list.json", "r") as f:
            video_urls = json.load(f)
    except FileNotFoundError:
        print("ERROR: videos-list.json not found")
        return
    except json.JSONDecodeError:
        print("ERROR: Invalid JSON in videos-list.json")
        return

    print(f"Processing {len(video_urls)} videos with max 5 concurrent requests...\n")

    # Create semaphore to limit concurrent requests
    semaphore = asyncio.Semaphore(5)

    # Create shared HTTP client
    async with httpx.AsyncClient() as session:
        # Create tasks for all videos (index starts at 1)
        tasks = [
            fetch_transcript(session, url, idx + 1, semaphore, api_key)
            for idx, url in enumerate(video_urls)
        ]

        # Run all tasks concurrently
        results = await asyncio.gather(*tasks)

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    success_count = sum(1 for r in results if r["status"] == "success")
    skipped_count = sum(1 for r in results if r["status"] == "skipped")
    error_count = sum(1 for r in results if r["status"] == "error")

    print(f"✓ Success: {success_count}")
    print(f"⊘ Skipped: {skipped_count}")
    print(f"✗ Errors:  {error_count}")

    # Print details of skipped/errored videos
    if skipped_count > 0:
        print("\nSkipped videos:")
        for r in results:
            if r["status"] == "skipped":
                print(f"  [{r['index']}] {r['message']}")

    if error_count > 0:
        print("\nErrors:")
        for r in results:
            if r["status"] == "error":
                print(f"  [{r['index']}] {r['message']}")
                print(f"      URL: {r['url']}")


if __name__ == "__main__":
    asyncio.run(main())
