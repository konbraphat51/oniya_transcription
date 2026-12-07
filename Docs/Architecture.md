# アーキテクチャ

## 全体の流れ

1. `StreamListerYtDlp` がチャンネルの「ライブ」タブ（`/streams`）を yt-dlp でフラット取得し、配信アーカイブの一覧を作ります。結果は `StreamCatalog`（`Data/Streams.json`）にキャッシュします。
2. `TranscriptionPipeline` が `ProgressStore`（`Data/Progress.json`）を見て未処理の配信を選び、1 件ずつ処理します。
3. 各配信について、`CaptionSourceYtDlp` が動画の詳細情報（配信日など）を取得します。`CAPTION_POLICY` が `manual` / `any` の場合は YouTube 字幕も探します（手動字幕 → `ja-orig` 自動字幕）。既定の `none` では字幕を使いません。
4. 字幕が無ければ、`PromptBuilder` がその配信用のプロンプトを作ります。プロンプトは用語辞書から成り、設定で配信タイトルと、`ChatReplaySourceYtDlp` で取得したチャットリプレイに多く出る語も加えられます（既定では無効）。次に `AudioDownloaderYtDlp` が音声だけをダウンロードし、`Transcriber`（Qwen3-ASR または faster-whisper）がプロンプトを手がかりに書き起こします。
5. どちらの経路でも `Glossary` の補正を適用し（`TextNormalizer` による表記の正規化 → 補正ルール）、`TranscriptWriter` 群が json / txt / srt を書き出します。
6. 成功・失敗を `ProgressStore` に記録します。1 件の失敗（削除済み、メンバー限定、通信エラーなど）では全体を止めません。

`Cli` が設定（`Settings`）から各部品を組み立てるコンポジションルートです。パイプラインは Protocol（`CaptionSource`, `AudioDownloader`, `Transcriber`, `TranscriptWriter`, `PipelineObserver`, `ChatReplaySource`）にだけ依存するので、部品の差し替えやテストでの偽物への置き換えができます。

## クラス図

```mermaid
classDiagram
    class Cli {
        list_streams()
        run_transcription()
        show_status()
        recorrect_all()
        search_text()
        mine_chat_terms()
        check_terms()
    }
    class Settings
    class TranscriptionPipeline {
        select_targets(streams, retry_failed)
        run(streams) PipelineSummary
    }
    class StreamLister {
        <<Protocol>>
        list_streams() list~Stream~
    }
    class CaptionSource {
        <<Protocol>>
        look_up(stream) CaptionLookup
    }
    class AudioDownloader {
        <<Protocol>>
        download(stream) AudioFile
    }
    class Transcriber {
        <<Protocol>>
        model_name
        transcribe(audio_path, prompt, on_progress) list~Segment~
    }
    class ChatReplaySource {
        <<Protocol>>
        fetch(stream) list~ChatMessage~
    }
    class PromptBuilder {
        build(stream) str
    }
    class TranscriptWriter {
        <<Protocol>>
        extension
        write(transcript, path)
    }
    class PipelineObserver {
        <<Protocol>>
    }
    class Glossary {
        build_prompt() str
        correct_segments(segments) list~Segment~
    }
    class ProgressStore
    class StreamCatalog

    Cli --> Settings
    Cli --> StreamCatalog
    Cli --> TranscriptionPipeline
    Cli ..> StreamListerYtDlp
    StreamLister <|.. StreamListerYtDlp
    CaptionSource <|.. CaptionSourceYtDlp
    AudioDownloader <|.. AudioDownloaderYtDlp
    Transcriber <|.. TranscriberQwen3Asr
    Transcriber <|.. TranscriberFasterWhisper
    TranscriptWriter <|.. TranscriptWriterJson
    TranscriptWriter <|.. TranscriptWriterText
    TranscriptWriter <|.. TranscriptWriterSrt
    PipelineObserver <|.. ConsoleObserver
    TranscriptionPipeline --> CaptionSource
    TranscriptionPipeline --> AudioDownloader
    TranscriptionPipeline --> Transcriber
    TranscriptionPipeline --> PromptBuilder
    PromptBuilder --> Glossary
    PromptBuilder --> ChatReplaySource
    PromptBuilder ..> ChatTermExtractor
    ChatReplaySource <|.. ChatReplaySourceYtDlp
    Cli ..> TermMining
    Cli ..> TermCoverage
    TermCoverage ..> ChatTermExtractor
    TermMining --> ChatReplaySource
    TermMining ..> ChatTermExtractor
    Glossary ..> TextNormalizer
    TranscriptionPipeline --> TranscriptWriter
    TranscriptionPipeline --> Glossary
    TranscriptionPipeline --> ProgressStore
    TranscriptionPipeline --> PipelineObserver
    TranscriberQwen3Asr ..> SegmentBuilder
    TranscriberQwen3Asr ..> AudioDecoder
    TranscriberFasterWhisper ..> CudaLibraries
```

## シーケンス図（`run` コマンド）

```mermaid
sequenceDiagram
    actor User
    participant Cli
    participant Catalog as StreamCatalog
    participant Pipeline as TranscriptionPipeline
    participant Caption as CaptionSourceYtDlp
    participant Prompt as PromptBuilder
    participant Chat as ChatReplaySourceYtDlp
    participant Downloader as AudioDownloaderYtDlp
    participant ASR as Transcriber
    participant Glossary
    participant Writers as TranscriptWriter群
    participant Store as ProgressStore

    User->>Cli: run
    Cli->>Catalog: load()（無ければ StreamLister で取得して save）
    Cli->>Pipeline: select_targets(streams)
    Pipeline->>Store: get_status(video_id)
    loop 未処理の配信ごと
        Pipeline->>Caption: look_up(stream)
        alt YouTube 字幕あり
            Caption-->>Pipeline: CaptionLookup(segments)
        else 字幕なし
            Pipeline->>Prompt: build(stream)
            Prompt->>Chat: fetch(stream)（Data/Chats/ にキャッシュ）
            Prompt-->>Pipeline: 用語辞書 + タイトル + チャットの頻出語
            Pipeline->>Downloader: download(stream)
            Downloader-->>Pipeline: AudioFile
            Pipeline->>ASR: transcribe(audio_path, prompt)
            ASR-->>Pipeline: segments
            Pipeline->>Pipeline: 音声ファイルを削除（KEEP_AUDIO=false の場合）
        end
        Pipeline->>Glossary: correct_segments(segments)
        Pipeline->>Writers: write(transcript)
        Pipeline->>Store: mark_done / mark_failed
    end
    Pipeline-->>Cli: PipelineSummary
```

## Qwen3-ASR による認識の詳細

1. `AudioDecoder` が FFmpeg で音声を 16 kHz モノラルの float32 配列にデコードします。
2. qwen-asr の `split_audio_into_chunks` で、音量の小さい位置を境に約 170 秒ずつに分割します（ForcedAligner の入力上限が 180 秒のため）。
3. `QWEN_BATCH_SIZE` 個ずつまとめて `Qwen3ASRModel.transcribe(context=配信ごとのプロンプト, language="Japanese", return_time_stamps=True)` を呼びます。
4. ForcedAligner が返す単語単位のタイムスタンプには句読点が含まれないので、`SegmentBuilder` が全文と突き合わせて句読点を戻し、文末・無音（1 秒超）・80 文字を区切りとしてセグメントにまとめます。

## 独自用語の扱い

独自用語は 3 段階で扱います。

1. **認識前（プロンプト）**: 用語辞書をモデルに渡します。設定（`PROMPT_INCLUDE_TITLE`, `PROMPT_CHAT_TERMS`）で、配信タイトルと、その配信のチャットで 3 件以上のメッセージに出たカタカナ語・英字語も加えられます。ただし検証では効果が小さかったため、既定では無効です（[TechnicalDecisions.md](TechnicalDecisions.md)）。
2. **認識後（補正）**: `TextNormalizer` で表記ゆれ（全角英数字、「F M C」のような空白入りの略語）をそろえてから、`Corrections.tsv` の置換ルールを適用します。モデルが一貫して聞き違える語（例:「王守」→「ウォーシュ」）はここで直します。主な対策はこの段階です。
3. **辞書を育てる**: `check-terms`（`TermCoverage`）が、チャットでは多く書かれるのに書き起こしにほとんど出ない語を、チャットで話題になった時刻の書き起こしの抜粋と一緒に挙げます。人が聞き違え方を確かめて `Corrections.tsv` に加えます。`mine-terms`（`TermMining`）は、多数の配信のチャットから用語辞書にまだない頻出語を `Data/TermCandidates.tsv` に集計します。

## データ配置

| パス                      | 内容                                                     | Git 管理 |
| ------------------------- | -------------------------------------------------------- | -------- |
| `Glossary/`               | 用語辞書                                                 | する     |
| `Data/Streams.json`       | 配信一覧のキャッシュ                                     | しない   |
| `Data/Progress.json`      | 処理済み・失敗の記録                                     | しない   |
| `Data/Audio/`             | 一時的な音声ファイル                                     | しない   |
| `Data/Chats/`             | チャットリプレイのキャッシュ（配信ごとに本文と時刻のみ） | しない   |
| `Data/TermCandidates.tsv` | `mine-terms` が出力する用語候補                          | しない   |
| `Data/Transcripts/`       | 書き起こし結果                                           | しない   |

## ソース構成

| ファイル                      | 責務                                                               |
| ----------------------------- | ------------------------------------------------------------------ |
| `Cli.py`                      | コマンド定義と部品の組み立て                                       |
| `Settings.py`                 | 環境変数（`.env`）からの設定読み込み                               |
| `Localization.py`             | 画面表示の英語・日本語メッセージ                                   |
| `Models.py`                   | 共通データ型（`Stream`, `Segment`, `Transcript` など）             |
| `YtDlpOptions.py`             | yt-dlp 共通オプション（JS ランタイム、Cookie）                     |
| `StreamLister.py`             | 配信アーカイブ一覧の取得                                           |
| `StreamCatalog.py`            | 配信一覧のキャッシュ                                               |
| `CaptionSource.py`            | YouTube 字幕の検索と json3 の解析                                  |
| `AudioDownloader.py`          | 音声のダウンロード                                                 |
| `AudioDecoder.py`             | FFmpeg による音声デコード                                          |
| `Transcriber.py`              | 音声認識の共通インターフェース                                     |
| `TranscriberQwen3Asr.py`      | Qwen3-ASR による認識                                               |
| `TranscriberFasterWhisper.py` | faster-whisper による認識                                          |
| `CudaLibraries.py`            | Windows で pip 版 CUDA DLL を読めるようにする                      |
| `SegmentBuilder.py`           | 単語タイムスタンプからセグメントを組み立てる                       |
| `Glossary.py`                 | 用語辞書の読み込み、プロンプト生成、補正                           |
| `TextNormalizer.py`           | 表記の正規化（全角英数字 → 半角、「F M C」→「FMC」）               |
| `ChatReplay.py`               | チャットリプレイの取得・解析・キャッシュ                           |
| `ChatTermExtractor.py`        | チャットから頻出するカタカナ語・英字語を抽出                       |
| `PromptBuilder.py`            | 配信ごとの認識プロンプト（用語辞書 + タイトル + チャットの頻出語） |
| `TermMining.py`               | 多数の配信のチャットから用語辞書の候補を集計                       |
| `TermCoverage.py`             | チャットで多く書かれるのに書き起こしに出ない語の検出               |
| `TranscriptWriter.py`         | json / txt / srt の書き出しと JSON の読み込み                      |
| `ProgressStore.py`            | 進捗の永続化                                                       |
| `TranscriptionPipeline.py`    | 配信ごとの処理の流れ                                               |
| `TranscriptMaintenance.py`    | 再補正と検索                                                       |
| `ConsoleObserver.py`          | 進捗のコンソール表示                                               |
