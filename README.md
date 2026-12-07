# oniya-transcription

YouTube チャンネル「[天才おにや](https://www.youtube.com/@tensaioniya)」の過去のライブ配信（アーカイブ）を全て書き起こすコマンドラインツールです。

- チャンネルの「ライブ」タブから配信アーカイブの一覧を取得します（配信中・予約枠・処理中の枠は除外します）。
- 各配信の音声をダウンロードし、日本語に強い音声認識モデル **Qwen3-ASR** で書き起こします（faster-whisper にも切り替えられます）。
- YouTube の字幕は既定では使いません。YouTube の自動字幕では独自用語を指定できないためです。設定で再利用に切り替えることもできます（`CAPTION_POLICY`）。
- 配信者独自の用語は **用語辞書**（[Glossary/](Glossary/)）で扱います。認識時に用語を渡して優先させ、認識後には誤認識を補正辞書で直します。
- 結果は配信ごとに JSON / テキスト（タイムスタンプ付き）/ SRT で保存します。途中で止めても、次回は続きから処理します。

## 必要なもの

- Windows 11（Linux でも動く想定です）
- NVIDIA GPU と CUDA 12 対応ドライバ（RTX 4070 12GB で構成を確認しています）
- [uv](https://docs.astral.sh/uv/)
- [FFmpeg](https://ffmpeg.org/)（PATH が通っていること）
- [Node.js](https://nodejs.org/)（yt-dlp が YouTube の処理に使います。`YTDLP_JS_RUNTIME` で deno なども選べます）

## セットアップ（git clone から）

```powershell
git clone <このリポジトリの URL> oniya_transcription
cd oniya_transcription
uv sync                       # Python 3.12 と依存パッケージ（CUDA 版 PyTorch を含む）を導入
Copy-Item .env.example .env   # 必要に応じて .env を編集
uv run oniya-transcription list
```

初回の音声認識時に、モデル（Qwen3-ASR-1.7B と ForcedAligner-0.6B）が Hugging Face から自動でダウンロードされます。

## 実行方法（2 回目以降）

```powershell
uv run oniya-transcription run           # 未処理の配信を全て書き起こし（中断しても次回は続きから）
uv run oniya-transcription status        # 進捗の確認
uv run oniya-transcription run --refresh # 新しい配信を取り込んでから書き起こし
```

## 主なコマンド

| コマンド                    | 内容                                                                                                  |
| --------------------------- | ----------------------------------------------------------------------------------------------------- |
| `list [--refresh]`          | 過去のライブ配信の一覧を取得し、`Data/Streams.json` に保存します。                                    |
| `run`                       | 未処理の配信を全て書き起こします。                                                                    |
| `run --limit 3`             | 3 件だけ処理します（お試し用）。                                                                      |
| `run --video-id <ID>`       | 指定した配信だけを処理します（処理済みでもやり直します。複数指定できます）。                          |
| `run --oldest-first`        | 古い配信から処理します。                                                                              |
| `run --retry-failed`        | 以前に失敗した配信も再試行します。                                                                    |
| `status`                    | 完了・失敗・未処理の件数を表示します。                                                                |
| `recorrect`                 | 補正辞書を更新した後、既存の全書き起こしに再適用します（再認識は不要です）。                          |
| `search <正規表現> [--raw]` | 書き起こしを検索し、該当時刻から再生できる URL を表示します。`--raw` は補正前の認識結果を検索します。 |

`python -m OniyaTranscription <コマンド>` でも実行できます。

## 出力

`Data/Transcripts/` に、配信ごとに `YYYYMMDD_<動画ID>.{json,txt,srt}` を保存します。

- `json`: 全情報（配信情報、取得元、モデル名、各セグメントの補正後テキスト `text` と補正前テキスト `raw_text`）
- `txt`: `[HH:MM:SS] テキスト` 形式の読みやすいテキスト
- `srt`: 字幕ファイル

`Data/Progress.json` に処理済み・失敗の記録が残ります。

## 独自用語を正確に残すには（用語辞書）

[Glossary/](Glossary/) の 3 ファイルを編集します。

| ファイル                                    | 役割                                                                                                               |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [Context.txt](Glossary/Context.txt)         | どんな音声かの説明文。認識モデルに渡されます。                                                                     |
| [Terms.txt](Glossary/Terms.txt)             | 優先させたい固有名詞・独自用語（1 行 1 語）。認識モデルに渡されます。                                              |
| [Corrections.tsv](Glossary/Corrections.tsv) | `誤<TAB>正` の置換ルール。認識結果（YouTube 字幕を使う場合はそれにも）に適用されます。`re:` で正規表現も使えます。 |

おすすめの手順:

1. `run --limit 3` で数件だけ処理し、出力を読んで誤認識されている用語を探す
2. `search` や `search --raw` で、同じ誤り方が他の配信にもあるか確認する
3. 用語を `Terms.txt` に、誤り方を `Corrections.tsv` に追加する
4. `recorrect` で既存の書き起こしを直す（`Corrections.tsv` の変更はこれで反映されます。`Terms.txt` と `Context.txt` の変更は認識し直さないと反映されないので、必要なら `run --video-id <ID>` で認識し直します）

用語辞書を育ててから全件を処理すると、認識し直す手間が減ります。

`CAPTION_POLICY=any` にすると YouTube 字幕（手動 → 自動の順）を再利用し、音声認識を省いて短時間で処理できます。ただし YouTube 自動字幕には用語を事前に指定できず、効くのは `Corrections.tsv` だけです。

## 主な設定（.env）

全項目は [.env.example](.env.example) を参照してください。

| 変数                                    | 既定値                                 | 内容                                                                                          |
| --------------------------------------- | -------------------------------------- | --------------------------------------------------------------------------------------------- |
| `CHANNEL_URLS`                          | `https://www.youtube.com/@tensaioniya` | 対象チャンネル（カンマ区切りで複数指定可）                                                    |
| `CAPTION_POLICY`                        | `none`                                 | `none`: 常に音声認識 / `manual`: 手動字幕があれば再利用 / `any`: 手動 → 自動字幕を再利用      |
| `ASR_ENGINE`                            | `qwen3-asr`                            | `qwen3-asr` または `faster-whisper`                                                           |
| `QWEN_BATCH_SIZE`                       | `4`                                    | 一度に認識するチャンク数。VRAM 12GB では 4 が目安（超えると共有メモリに溢れて極端に遅くなる） |
| `KEEP_AUDIO`                            | `false`                                | 認識後も音声を残すか                                                                          |
| `COOKIES_FILE` / `COOKIES_FROM_BROWSER` | なし                                   | メンバー限定配信を処理する場合に指定                                                          |
| `DOWNLOAD_SLEEP_SECONDS`                | `5`                                    | 各ダウンロード前の待ち時間（YouTube のアクセス制限対策）                                      |
| `UI_LANGUAGE`                           | `en`                                   | 画面表示の言語（`en` / `ja`）                                                                 |

## 開発

```powershell
uv run pytest        # テスト
uv run mypy          # 型チェック（strict）
uv run ruff check .  # Lint
uv run black .       # 整形
```

設計は [Docs/Architecture.md](Docs/Architecture.md)、モデル選定などの判断理由とライセンスは [Docs/TechnicalDecisions.md](Docs/TechnicalDecisions.md) を参照してください。
