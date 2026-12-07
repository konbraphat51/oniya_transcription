"""Console message catalog with English (default) and Japanese translations."""

from typing import Any

DEFAULT_LANGUAGE = "en"

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "app.help": "Transcribes every past live stream of a YouTube channel.",
        "list.help": "Fetch the list of past live streams and cache it.",
        "run.help": "Transcribe every stream that is not transcribed yet.",
        "status.help": "Show how many streams are done, failed and pending.",
        "recorrect.help": "Re-apply Glossary/Corrections.tsv to every existing transcript.",
        "search.help": "Search transcripts with a regular expression.",
        "option.refresh": "Re-fetch the stream list instead of using the cache.",
        "option.limit": "Process at most this many streams.",
        "option.retry_failed": "Also retry streams that failed before.",
        "option.video_id": "Process only this video ID (repeatable).",
        "option.oldest_first": "Process the oldest streams first.",
        "option.raw": "Search the uncorrected recognition output.",
        "option.max_hits": "Show at most this many hits.",
        "argument.pattern": "Regular expression to search for.",
        "list.fetching": "Fetching past live streams from {url} ...",
        "list.saved": "Found {count} past live streams. Saved to {path}.",
        "list.cached": "Using cached stream list ({count} streams) from {path}. Use --refresh to re-fetch.",
        "run.targets": "{count} streams to transcribe.",
        "run.stream_started": "[{index}/{total}] {date} {title} ({video_id})",
        "run.stream_done": "  Saved ({source}): {paths}",
        "run.stream_failed": "  Failed: {error}",
        "run.summary": "Finished. Succeeded: {succeeded}, failed: {failed}.",
        "run.progress": "Recognizing",
        "status.no_catalog": "No stream list yet. Run the `list` command first.",
        "status.summary": "Streams: {total} / done: {done} / failed: {failed} / pending: {pending}",
        "recorrect.done": "Re-corrected {count} transcripts.",
        "search.none": "No matches.",
        "mine_terms.help": "Collect terms viewers often write in chat replays, as candidates for Glossary/Terms.txt.",
        "option.mine_limit": "Scan the chat replays of this many streams (newest first).",
        "option.min_streams": "List only terms used in the chat of at least this many streams.",
        "option.show": "Print at most this many terms.",
        "mine_terms.fetching": "[{index}/{total}] Reading chat replay of {video_id} ...",
        "mine_terms.saved": "Found {count} candidate terms not in the glossary. Saved to {path}.",
        "check_terms.help": "List terms viewers often wrote in chat but the transcript lacks (likely misrecognized), with what was transcribed when chat mentioned them.",
        "option.min_messages": "Report only terms written in at least this many chat messages.",
        "option.examples": "Show at most this many transcript excerpts per term.",
        "check_terms.stream": "== {date} {title} ({video_id})",
        "check_terms.term": "{term}: chat {chat} messages / transcript {transcript} times",
        "check_terms.none": "No transcripts to check.",
        "error.settings": "Invalid setting: {name}. Check your .env file.",
        "error.unknown_format": "Unknown output format: {name}. Use json, txt or srt.",
        "error.glossary": "Invalid glossary: {error}",
    },
    "ja": {
        "app.help": "YouTubeチャンネルの過去のライブ配信を全て書き起こします。",
        "list.help": "過去のライブ配信の一覧を取得してキャッシュします。",
        "run.help": "未処理の配信を全て書き起こします。",
        "status.help": "完了・失敗・未処理の配信数を表示します。",
        "recorrect.help": "Glossary/Corrections.tsv を既存の全書き起こしに再適用します。",
        "search.help": "書き起こしを正規表現で検索します。",
        "option.refresh": "キャッシュを使わず配信一覧を再取得します。",
        "option.limit": "処理する配信数の上限。",
        "option.retry_failed": "以前に失敗した配信も再試行します。",
        "option.video_id": "指定した動画IDのみ処理します（複数指定可）。",
        "option.oldest_first": "古い配信から順に処理します。",
        "option.raw": "補正前の認識結果を検索します。",
        "option.max_hits": "表示する件数の上限。",
        "argument.pattern": "検索する正規表現。",
        "list.fetching": "{url} から過去のライブ配信を取得しています...",
        "list.saved": "過去のライブ配信を {count} 件見つけました。{path} に保存しました。",
        "list.cached": "キャッシュ済みの配信一覧（{count} 件, {path}）を使用します。再取得するには --refresh を指定してください。",
        "run.targets": "書き起こし対象: {count} 件",
        "run.stream_started": "[{index}/{total}] {date} {title} ({video_id})",
        "run.stream_done": "  保存しました（{source}）: {paths}",
        "run.stream_failed": "  失敗しました: {error}",
        "run.summary": "完了しました。成功: {succeeded} 件, 失敗: {failed} 件",
        "run.progress": "音声認識中",
        "status.no_catalog": "配信一覧がまだありません。先に `list` コマンドを実行してください。",
        "status.summary": "配信: {total} / 完了: {done} / 失敗: {failed} / 未処理: {pending}",
        "recorrect.done": "{count} 件の書き起こしを再補正しました。",
        "search.none": "見つかりませんでした。",
        "mine_terms.help": "チャットリプレイで視聴者がよく書く用語を集め、Glossary/Terms.txt の候補を作ります。",
        "option.mine_limit": "チャットリプレイを読む配信数（新しい順）。",
        "option.min_streams": "この配信数以上のチャットで使われた用語だけを出します。",
        "option.show": "表示する用語数の上限。",
        "mine_terms.fetching": "[{index}/{total}] {video_id} のチャットリプレイを読み込んでいます...",
        "mine_terms.saved": "用語辞書にない候補を {count} 件見つけました。{path} に保存しました。",
        "check_terms.help": "チャットでよく書かれたのに書き起こしに出てこない語（誤認識の疑い）と、チャットに出た時刻の書き起こしを表示します。",
        "option.min_messages": "この件数以上のチャットメッセージに出た語だけを表示します。",
        "option.examples": "語ごとに表示する書き起こしの抜粋の上限。",
        "check_terms.stream": "== {date} {title} ({video_id})",
        "check_terms.term": "{term}: チャット {chat} 件 / 書き起こし {transcript} 回",
        "check_terms.none": "確認できる書き起こしがありません。",
        "error.settings": "設定値が不正です: {name}。.env ファイルを確認してください。",
        "error.unknown_format": "不明な出力形式です: {name}。json, txt, srt のいずれかを指定してください。",
        "error.glossary": "用語辞書が不正です: {error}",
    },
}


class Localizer:
    """Looks up console messages in one language, falling back to English."""

    def __init__(self, language: str) -> None:
        """Creates a Localizer.

        Args:
            language: Language code ("en" or "ja"); unknown codes fall back to English.
        """
        self._language = language if language in MESSAGES else DEFAULT_LANGUAGE

    @property
    def language(self) -> str:
        """The language actually in use."""
        return self._language

    def translate(self, key: str, **arguments: Any) -> str:
        """Returns the message for key, formatted with arguments.

        Args:
            key: Message key, e.g. "run.summary".
            arguments: Values substituted into the message's placeholders.
        """
        template = MESSAGES[self._language].get(key) or MESSAGES[DEFAULT_LANGUAGE][key]
        return template.format(**arguments)
