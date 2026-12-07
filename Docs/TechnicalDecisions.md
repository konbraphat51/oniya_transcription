# 技術的な判断の記録

## 既存ソフトウェアの利用

チャンネル全体を書き起こす既存ツールを調査しました（2026-12-07 時点）。

| ツール        | ライセンス | 採用しなかった理由                                                                           |
| ------------- | ---------- | -------------------------------------------------------------------------------------------- |
| ytpipe        | MIT        | faster-whisper 対応だが、再開機能と「ライブ」タブ指定が文書化されていない                    |
| yt-transcribe | MIT        | ライブタブ指定と再開に対応するが、whisper.cpp / Apple Silicon 前提で NVIDIA GPU の手順が無い |

全要件（ライブタブ、再開、Windows + NVIDIA GPU、日本語、独自用語の扱い）を満たすものが無かったため、実績のあるライブラリの機能を最大限使い、自前のコードは処理の流れの制御に絞りました。

| 用途                       | 利用ライブラリ                                                                             | ライセンス          |
| -------------------------- | ------------------------------------------------------------------------------------------ | ------------------- |
| 配信一覧・字幕・音声の取得 | [yt-dlp](https://github.com/yt-dlp/yt-dlp)                                                 | Unlicense           |
| 音声認識（既定）           | [qwen-asr](https://pypi.org/project/qwen-asr/)（Qwen3-ASR-1.7B, Qwen3-ForcedAligner-0.6B） | Apache-2.0          |
| 音声認識（代替）           | [faster-whisper](https://github.com/SYSTRAN/faster-whisper)（Whisper large-v3）            | MIT（モデルも MIT） |
| 長尺音声の分割             | qwen-asr の `split_audio_into_chunks`                                                      | Apache-2.0          |
| 音声デコード               | FFmpeg（外部コマンドとして呼び出し、同梱しない）                                           | LGPL/GPL            |
| CLI                        | Typer                                                                                      | MIT                 |
| 進捗表示                   | tqdm                                                                                       | MPL-2.0 / MIT       |
| `.env` 読み込み            | python-dotenv                                                                              | BSD-3-Clause        |
| CUDA ライブラリ            | PyTorch（BSD-3-Clause）、nvidia-cublas / nvidia-cudnn（NVIDIA のライセンス）               | 再配布はしない      |

本リポジトリはこれらを再配布せず、`uv sync` 時に各配布元から取得します。

## YouTube 字幕の再利用

天才おにやの配信アーカイブには手動字幕が無く（`subtitles` にあるのはチャットリプレイの `live_chat` のみ）、YouTube の自動字幕（`ja-orig`）はあることを確認しました（2026-12 の配信 2 件で確認）。

- 利点: 音声のダウンロードも GPU 処理も不要なので、全アーカイブをすぐに処理できます。最近の自動字幕には句読点も付いています。
- 欠点: 固有名詞の誤りが目立ち（例: 「NVIDIA」→「NVIA」、「半導体密輸」→「反動隊密化」）、用語を事前に指定できません。

既定（`CAPTION_POLICY=any`）では、ユーザーの指示どおり YouTube 字幕を優先して再利用し、誤りは `Glossary/Corrections.tsv` で補正します。独自用語の精度を優先する場合は `CAPTION_POLICY=none` に切り替えると、全配信を用語辞書付きの音声認識で処理できます。

`<lang>-orig` を `<lang>` より優先しています。`<lang>-orig` は元の言語での認識結果で、`<lang>` は機械翻訳の場合があるためです。

## 音声認識モデルの選定

| 根拠                      | 内容                                                                                                                                             |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 日本語の文字誤り率（CER） | 2026 年の複数の比較記事で、Qwen3-ASR-1.7B が Whisper large-v3 や kotoba-whisper-v2.0 と同等以上でした（ただし評価データは朗読・IT 用語が中心）。 |
| 独自用語への対応          | Qwen3-ASR は任意の文章を `context` として受け取れるので、用語辞書をそのまま渡せます。                                                            |
| タイムスタンプ            | Qwen3-ForcedAligner で単語単位の時刻が得られます（入力は 1 回 180 秒まで）。                                                                     |
| Windows での動作          | qwen-asr の transformers バックエンドは Windows で import と CUDA 認識を確認済みです（vLLM バックエンドは Windows では使いません）。             |

固有名詞の再現率では Whisper の方が良かったという評価もあるため、`ASR_ENGINE=faster-whisper` に切り替えられるようにしています。この場合、用語辞書は `initial_prompt` として渡し、長尺で同じ文が繰り返される問題を避けるため `condition_on_previous_text=False` にしています。

くだけた話し言葉やスラングの多い配信で各モデルを比べた公開ベンチマークは見つかりませんでした。数本の配信で両方のエンジンを試し、結果を比べてから全件処理することを推奨します。

## 参考資料

- [日本語ASRモデル11種を比較（HEROZ Tech Blog, 2026-08）](https://techblog.heroz.jp/entry/2026/08/18/120000)
- [日本語音声認識モデル比較（neosophie, 2026）](https://neosophie.com/ja/blog/20260226-japanese-asr-benchmark)
- [名詞・固有名詞 F1 による再評価（neosophie, 2026）](https://neosophie.com/ja/blog/20260421-asr-evaluation)
- [Qwen/Qwen3-ASR-1.7B（Hugging Face）](https://huggingface.co/Qwen/Qwen3-ASR-1.7B)
