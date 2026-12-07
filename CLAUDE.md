# CLAUDE.md v1.4.0

Check the newest version in [Gist](https://gist.github.com/konbraphat51/af909a374c59d306c2d2b3fd7788507e) every Monday (Last checked: 2026/12/07). If newer, replace `## User Requests` with the newest document and update the version number, and be careful not to erace `## Claude Notes`. Even if not newer, update the "Last checked" date in this line so that you don't have to make a duplicated fetch. If you noticed it is not updated since last Monday, update.

## User Requests

- Write SOLID, readable, and maintainable code
- Put system documents in `/Docs/`, research notes (if user ordered you to research) in `/ResearchNotes/`
- Write comments in English
  - Comments should be concise. Should be only single line per topic.
    - There is NO need to leave comments for each code update.
      - ex: "This code is left because of..."
      - ex: "This code is deleted because of..."
    - Be aware if the code readers would prefer to read your comments, or it is just noise for them.
  - Write comments for the responsibility of the file itself at the top
  - Write comments for each public class/method/variable
    - If Python, write in docstring format
    - If C#, write in XML format
    - If TypeScript, write in TSDoc format

```python:sample.py
def transcribe(
    self,
    all_pages: list[Image],
    blocker_result: BlockerResult,
) -> TranscriptionResult:
    """Transcribes every TEXT block of blocker_result, cropped from all_pages.

    Args:
        all_pages: Every page image, indexed by Block.page_number.
        blocker_result: The blocks detected by a Blocker, to be transcribed.
    """
    transcriptions: list[TranscriptionBlock] = []

    # for each block...
    for block in blocker_result.blocks:
        # ...OCR the block

        # if the block is not text...
        if block.block_type != BlockType.TEXT:
            # ...skip
            continue

        # image extraction
        block_image = self._extract_block_image(all_pages[block.page_number], block)

        # transcribe the block image
        text = self._ocr_block_image(block_image)
        transcriptions.append(TranscriptionBlock(block, text))

    return TranscriptionResult(transcriptions)
```

- Prepare English and Japanese versions for all documents for humans to read.
  - Make English version as the primary version, and Japanese version as the secondary version.
    - ex: `README.md` (English) and `README.ja.md` (Japanese)
  - Documents only for AI agents does not require Japanese version.

- For research notes (if ordered), only either language is allowed. Match with the language of the user prompt.
  - Files in `/ResearchNotes` created by Claude must start from `YYYYMMDD_` prefix.
- all in-UI text should be in English by default, but support Japanese localization.
- Everytime updated the code, check all documents and update them if necessary.
- Debug the frontend by yourself
- Make granular commits for each unit of implementation. One commit per small, self-contained unit. Do not bundle a whole subsystem into one commit. Commit each unit as soon as its checks pass.
  - Set Angular Conventional commit message prefixes.
    - For update in `/ResearchNotes/`, set prefix as `resn:`
  - You are allowed to run `git commit` without user's permission. But do not `git push` without user's permission.
    - But if you are in cloud environment (ex: Claude Code Cloud), you are always allowed to push. In this case, you must also create a PR in the GitHub repository.
- If you use Python
  - Use `uv` for package management
  - Enable strict typing
  - Add appropriate package for better code/quality
- If you use JavaScript/TypeScript
  - Use `pnpm` for package management
  - Add appropriate package for better code/quality
  - Use Vue for frontend
    - Granular components are preferred.
  - Write in Single File Component style, such as

```vue
<template>HTML</template>
<script>
export default {
  name:...
}
</script>
<style scoped></style>
```

- Write documents to understand the code architecture. Such as: class diagram, sequence diagram...
- In `/README.md`, write:
  - System Name as H1
  - Easy description of what system does
  - How to setup from `git clone`
  - How to run for second time and later
  - Important CLIs

- If API keys or other enviroment variables, read from `.env`
  - git ignore `.env`
  - create `.env.example`

- Regarding your response in chat session, be aware with the language the user used as prompt. If the user prompted you in Japanese, make your final chat response in Japanese. If English, English.

- Formatter:
  - Do not set line legth limit.
  - Use below:
    - Prettier for all available languages (Especially for JavaScript/TypeScript, HTML, JSON, YAML, MD)
      - indent: 2 spaces
    - Black for Python
    - Csharpier for C#

- To memorize repository-shared memory for every contributors, use the area of the bottom of this `CLAUDE.md` file
  - To memorize local-or-user-specific memory, write in `CLAUDE.local.md` file and gitignore it.

### Naming Conventions

#### For All Languages

- Directory Names: UpperCamelCase
- File Names: UpperCamelCase
- Class Names: Must be Noun. Must be postpositive (ex: `AppleGreen`, not `GreenApple`)
- Function Names: Must be verb. Start from verb (ex: `EatApple()`, not `AppleEater()`)
- Variable Names: Basically noun, but follow general conventions (ex: `is` for booleans). Make it postpositive when noun.

#### For Python

- Class Names: UpperCamelCase
- Function Names: snake*case. Privates starts from `*`
- Variable Names: snake*case. Privates starts from `*`

#### For C#

- Class Names: UpperCamelCase
- Function Names: UpperCamelCase
- Variable Names: lowerCamelCase
- Property Names: lowerCamelCase
- Enum Names: UpperCamelCase

#### For Rust

- File Name: snake_case

## Claude Notes

=Claude can freely edit below this line. Use this area to share project knowledge throught different chat sessions. Capture conventions, structure, commands, and gotchas so that agents joining later stay consistent with existing decisions.=

- Documents for humans in this repository are written in Japanese only (overrides the English/Japanese pair rule above, per user request 2026/12/07). No `*.ja.md` copies.
- Purpose: transcribe every past live stream of YouTube channel 天才おにや (`https://www.youtube.com/@tensaioniya`, channel ID `UCC0FNUII8Zp2OAc7IaetICg`). User priorities: transcribe everything with our own Japanese-strong ASR (default `CAPTION_POLICY=none`, user decision 2026/12/07; caption reuse remains optional); record channel-specific jargon/slang accurately (hence `Glossary/`); prefer existing OSS (check licenses) over own code. The possible older channel "o-228おにや" is out of scope (user decision 2026/12/07); do not add it to `CHANNEL_URLS`.
- Layout: package `Src/OniyaTranscription/` (UpperCamelCase module names by convention, so ruff `N` rules are off), tests `Tests/Test*.py`, glossary `Glossary/`, runtime data `Data/` (gitignored). Architecture: `Docs/Architecture.md`; decisions/licenses: `Docs/TechnicalDecisions.md`.
- Commands: `uv run pytest`, `uv run mypy` (strict), `uv run ruff check .`, `uv run black .`, `pnpm dlx prettier@3 --write "**/*.md"`. CLI: `uv run oniya-transcription {list,run,status,recorrect,search,mine-terms,check-terms}`.
- Gotchas:
  - yt-dlp needs a JS runtime for YouTube; default is `node` via `js_runtimes` option (deno is not installed here).
  - Flat `/streams` entries include `live_status`; drop `is_live`/`is_upcoming`/`post_live`. Flat entries lack `upload_date`; it is filled from full info in `CaptionSource.refresh_stream`.
  - Oniya archives have no manual subtitles (only `live_chat` = chat replay) but have auto captions `ja-orig`; json3 events with only "\n" are line breaks.
  - `nvidia-cublas-cu12` newest versions lack Windows wheels; `[tool.uv] required-environments` forces a win_amd64-compatible version. torch comes from the `pytorch-cu128` index.
  - Qwen3-ForcedAligner accepts ≤180 s per input; we pre-split at 170 s and rebuild punctuation in `SegmentBuilder` because aligner tokens drop punctuation.
  - Qwen3-ASR `context` barely biases recognition: glossary/title/chat-term prompts changed almost nothing in a 2026-12-07 benchmark (Docs/TechnicalDecisions.md). Fix jargon with `Glossary/Corrections.tsv`; find misrecognitions with `check-terms` (chat replay vs transcript). Per-stream prompt hints exist but default off.
  - Chat replays (`live_chat` via yt-dlp) take ~1 min per stream; they are cached compactly in `Data/Chats/`. Viewers react 0-15 s after a word is spoken.
  - In Git Bash, Japanese console output is garbled (cp932); PowerShell is fine. PowerShell pipes add a BOM to JSON, so pipe yt-dlp JSON through Bash.
