"""Command-line entry point and composition root that wires settings into the pipeline components."""

import os
from typing import Annotated

import typer
from dotenv import load_dotenv

from OniyaTranscription.AudioDownloader import AudioDownloaderYtDlp
from OniyaTranscription.CaptionSource import CaptionSourceYtDlp
from OniyaTranscription.ChatReplay import ChatReplaySourceYtDlp
from OniyaTranscription.ConsoleObserver import ConsoleObserver
from OniyaTranscription.Glossary import Glossary, load_glossary
from OniyaTranscription.Localization import Localizer
from OniyaTranscription.Models import Stream
from OniyaTranscription.ProgressStore import ProgressStatus, ProgressStore
from OniyaTranscription.PromptBuilder import PromptBuilder
from OniyaTranscription.Settings import Settings, SettingsError, load_settings
from OniyaTranscription.StreamCatalog import StreamCatalog
from OniyaTranscription.StreamLister import StreamListerYtDlp
from OniyaTranscription.TermCoverage import find_term_gaps
from OniyaTranscription.TermMining import mine_terms, write_term_candidates
from OniyaTranscription.Transcriber import Transcriber
from OniyaTranscription.TranscriberFasterWhisper import TranscriberFasterWhisper
from OniyaTranscription.TranscriberQwen3Asr import TranscriberQwen3Asr
from OniyaTranscription.TranscriptionPipeline import TranscriptionPipeline
from OniyaTranscription.TranscriptMaintenance import recorrect_transcripts, search_transcripts
from OniyaTranscription.TranscriptWriter import TranscriptWriter, create_writers, format_clock, format_date, load_transcript
from OniyaTranscription.YtDlpOptions import build_base_options

# Help texts are built at import time, so the UI language is read before Typer is set up.
load_dotenv()
_localizer = Localizer(os.environ.get("UI_LANGUAGE", "en"))
_text = _localizer.translate

# A chat term is reported when the transcript holds it at most this often per chat message.
TERM_GAP_MAX_RATIO = 0.1

app = typer.Typer(help=_text("app.help"), no_args_is_help=True, add_completion=False)


@app.command("list", help=_text("list.help"))
def list_streams(refresh: Annotated[bool, typer.Option("--refresh", help=_text("option.refresh"))] = False) -> None:
    """Fetches (or loads the cached) stream list and reports its size."""
    settings = _load_settings_or_exit()
    _obtain_streams(settings, refresh)


@app.command("run", help=_text("run.help"))
def run_transcription(
    limit: Annotated[int | None, typer.Option("--limit", min=1, help=_text("option.limit"))] = None,
    retry_failed: Annotated[bool, typer.Option("--retry-failed", help=_text("option.retry_failed"))] = False,
    video_ids: Annotated[list[str] | None, typer.Option("--video-id", help=_text("option.video_id"))] = None,
    oldest_first: Annotated[bool, typer.Option("--oldest-first", help=_text("option.oldest_first"))] = False,
    refresh: Annotated[bool, typer.Option("--refresh", help=_text("option.refresh"))] = False,
) -> None:
    """Transcribes every pending stream."""
    settings = _load_settings_or_exit()
    glossary = _load_glossary_or_exit(settings)
    streams = _obtain_streams(settings, refresh)
    if video_ids:
        streams = [stream for stream in streams if stream.video_id in set(video_ids)]
    if oldest_first:
        streams = list(reversed(streams))

    base_options = build_base_options(settings.js_runtime, settings.cookies_file, settings.cookies_from_browser, settings.transcription_language)
    pipeline = TranscriptionPipeline(
        caption_source=CaptionSourceYtDlp(base_options, settings.transcription_language, settings.caption_policy),
        audio_downloader=AudioDownloaderYtDlp(settings.audio_directory, base_options, settings.download_sleep_seconds),
        transcriber=_create_transcriber(settings),
        prompt_builder=PromptBuilder(
            glossary=glossary,
            chat_source=ChatReplaySourceYtDlp(settings.chat_directory, base_options, settings.download_sleep_seconds),
            include_title=settings.prompt_include_title,
            chat_term_count=settings.prompt_chat_terms,
        ),
        glossary=glossary,
        writers=_create_writers_or_exit(settings),
        progress_store=ProgressStore(settings.progress_path),
        transcript_directory=settings.transcript_directory,
        language=settings.transcription_language,
        keep_audio=settings.keep_audio,
        observer=ConsoleObserver(_localizer),
    )
    # Explicitly requested streams are redone even if already done.
    targets = streams if video_ids else pipeline.select_targets(streams, retry_failed)
    if limit is not None:
        targets = targets[:limit]
    typer.echo(_text("run.targets", count=len(targets)))

    summary = pipeline.run(targets)
    typer.echo(_text("run.summary", succeeded=summary.succeeded, failed=summary.failed))


@app.command("status", help=_text("status.help"))
def show_status() -> None:
    """Prints done/failed/pending counts over the cached stream list."""
    settings = _load_settings_or_exit()
    catalog = StreamCatalog(settings.catalog_path)
    if not catalog.exists():
        typer.echo(_text("status.no_catalog"))
        raise typer.Exit(code=1)

    video_ids = {stream.video_id for stream in catalog.load()}
    counts = ProgressStore(settings.progress_path).count_by_status(video_ids)
    done = counts[ProgressStatus.DONE]
    failed = counts[ProgressStatus.FAILED]
    typer.echo(_text("status.summary", total=len(video_ids), done=done, failed=failed, pending=len(video_ids) - done - failed))


@app.command("recorrect", help=_text("recorrect.help"))
def recorrect_all() -> None:
    """Re-applies the current glossary corrections to every transcript."""
    settings = _load_settings_or_exit()
    count = recorrect_transcripts(settings.transcript_directory, _load_glossary_or_exit(settings), _create_writers_or_exit(settings))
    typer.echo(_text("recorrect.done", count=count))


@app.command("search", help=_text("search.help"))
def search_text(
    pattern: Annotated[str, typer.Argument(help=_text("argument.pattern"))],
    raw: Annotated[bool, typer.Option("--raw", help=_text("option.raw"))] = False,
    max_hits: Annotated[int, typer.Option("--max-hits", min=1, help=_text("option.max_hits"))] = 100,
) -> None:
    """Prints segments matching pattern with a link that starts playback there."""
    settings = _load_settings_or_exit()
    shown = 0
    for hit in search_transcripts(settings.transcript_directory, pattern, raw):
        text = hit.segment.raw_text if raw else hit.segment.text
        typer.echo(f"{format_date(hit.stream.upload_date)} [{format_clock(hit.segment.start_seconds)}] {text}  {hit.timed_url}")
        shown += 1
        if shown >= max_hits:
            break
    if shown == 0:
        typer.echo(_text("search.none"))


@app.command("mine-terms", help=_text("mine_terms.help"))
def mine_chat_terms(
    limit: Annotated[int, typer.Option("--limit", min=1, help=_text("option.mine_limit"))] = 30,
    min_streams: Annotated[int, typer.Option("--min-streams", min=1, help=_text("option.min_streams"))] = 3,
    show: Annotated[int, typer.Option("--show", min=0, help=_text("option.show"))] = 100,
) -> None:
    """Writes glossary candidates found in chat replays to Data/TermCandidates.tsv and prints the top ones."""
    settings = _load_settings_or_exit()
    glossary = _load_glossary_or_exit(settings)
    streams = _obtain_streams(settings, refresh=False)[:limit]
    base_options = build_base_options(settings.js_runtime, settings.cookies_file, settings.cookies_from_browser, settings.transcription_language)
    chat_source = ChatReplaySourceYtDlp(settings.chat_directory, base_options, settings.download_sleep_seconds)

    def report_stream(index: int, total: int, stream: Stream) -> None:
        typer.echo(_text("mine_terms.fetching", index=index, total=total, video_id=stream.video_id))

    terms = mine_terms(streams, chat_source, glossary.terms, min_streams, report_stream)
    write_term_candidates(settings.term_candidates_path, terms)
    for term in terms[:show]:
        typer.echo(f"{term.term}	{term.stream_count}	{term.message_count}")
    typer.echo(_text("mine_terms.saved", count=len(terms), path=settings.term_candidates_path))


@app.command("check-terms", help=_text("check_terms.help"))
def check_terms(
    video_ids: Annotated[list[str] | None, typer.Option("--video-id", help=_text("option.video_id"))] = None,
    min_messages: Annotated[int, typer.Option("--min-messages", min=1, help=_text("option.min_messages"))] = 10,
    examples: Annotated[int, typer.Option("--examples", min=0, help=_text("option.examples"))] = 3,
) -> None:
    """Prints, per transcript, chat terms that the transcript lacks together with excerpts from when chat mentioned them."""
    settings = _load_settings_or_exit()
    base_options = build_base_options(settings.js_runtime, settings.cookies_file, settings.cookies_from_browser, settings.transcription_language)
    chat_source = ChatReplaySourceYtDlp(settings.chat_directory, base_options, settings.download_sleep_seconds)
    transcripts = [load_transcript(path) for path in sorted(settings.transcript_directory.glob("*.json"))]
    transcripts = [transcript for transcript in transcripts if not video_ids or transcript.stream.video_id in video_ids]
    if not transcripts:
        typer.echo(_text("check_terms.none"))
        return

    for transcript in transcripts:
        stream = transcript.stream
        typer.echo(_text("check_terms.stream", date=format_date(stream.upload_date), title=stream.title, video_id=stream.video_id))
        for gap in find_term_gaps(transcript.segments, chat_source.fetch(stream), min_messages, TERM_GAP_MAX_RATIO, examples):
            typer.echo(_text("check_terms.term", term=gap.term, chat=gap.chat_message_count, transcript=gap.transcript_count))
            for example in gap.examples:
                typer.echo(f"    [{format_clock(example.start_seconds)}] {example.text}")


def run_app() -> None:
    """Runs the Typer application (console script entry point)."""
    app()


def _obtain_streams(settings: Settings, refresh: bool) -> list[Stream]:
    catalog = StreamCatalog(settings.catalog_path)
    if catalog.exists() and not refresh:
        streams = catalog.load()
        typer.echo(_text("list.cached", count=len(streams), path=catalog.path))
        return streams

    base_options = build_base_options(settings.js_runtime, settings.cookies_file, settings.cookies_from_browser, settings.transcription_language)
    streams = []
    seen_ids: set[str] = set()
    for channel_url in settings.channel_urls:
        typer.echo(_text("list.fetching", url=channel_url))
        for stream in StreamListerYtDlp(channel_url, base_options).list_streams():
            if stream.video_id not in seen_ids:
                seen_ids.add(stream.video_id)
                streams.append(stream)
    catalog.save(streams)
    typer.echo(_text("list.saved", count=len(streams), path=catalog.path))
    return streams


def _create_transcriber(settings: Settings) -> Transcriber:
    if settings.asr_engine == "faster-whisper":
        return TranscriberFasterWhisper(
            model_id=settings.whisper_model,
            device=settings.device,
            compute_type=settings.whisper_compute_type,
            language=settings.transcription_language,
            batch_size=settings.whisper_batch_size,
            beam_size=settings.whisper_beam_size,
        )
    return TranscriberQwen3Asr(
        model_id=settings.qwen_model,
        aligner_id=settings.qwen_aligner,
        device=settings.device,
        language=settings.transcription_language,
        batch_size=settings.qwen_batch_size,
    )


def _load_settings_or_exit() -> Settings:
    try:
        return load_settings()
    except SettingsError as error:
        typer.echo(_text("error.settings", name=error.variable_name), err=True)
        raise typer.Exit(code=1) from error


def _load_glossary_or_exit(settings: Settings) -> Glossary:
    try:
        return load_glossary(settings.glossary_directory)
    except ValueError as error:
        typer.echo(_text("error.glossary", error=error), err=True)
        raise typer.Exit(code=1) from error


def _create_writers_or_exit(settings: Settings) -> list[TranscriptWriter]:
    try:
        return create_writers(settings.output_formats)
    except KeyError as error:
        typer.echo(_text("error.unknown_format", name=error.args[0]), err=True)
        raise typer.Exit(code=1) from error
