# 📋 Doc Eligibility Checker

公募要領・補助金ガイドライン・社内規定などの長文PDFを構造化解析し、入力した条件との **適合判定・根拠ページ番号・不足ヒアリング項目** を自動生成するWebアプリケーション＆APIです。

単なるチャットUIではなく、**Structured Outputs（Pydantic / JSON Schema）** によってLLMの出力を厳密に制御し、業務フローへ組み込める設計を目指しています。

## 📸 デモ画面

![Doc Eligibility Checker デモ画面](docs/images/demo_result.png)

## 💡 開発背景・解決したい課題

補助金申請支援や規定チェックの実務では、数十ページに及ぶ公募要領・規定PDFから以下の確認作業を手作業で行う必要があり、大きな工数とミス（見落とし）のリスクが発生します。

- 対象要件（業種・従業員数・資本金など）や特例条件の照合
- 締切・補助上限額・必須提出書類の抜き出し
- 判断材料が足りない項目についての追加ヒアリングリスト作成

本アプリでは、**根拠となるページ番号と該当箇所の直接引用** を必ずセットで出力させることで、ハルシネーションのリスクを抑えつつ人間が数秒で検算できる業務支援ツールを実現しています。

## ✨ 主な機能

- **ページ番号付きPDF解析**：PyMuPDFにより長文PDFからページ境界を保持したテキストを高速抽出
- **Structured Outputs による厳密な要件照合**：Pydanticスキーマ（`EvaluationReport`）で出力型を固定し、`適合` / `要確認` / `対象外` の判定と理由を構造化
- **根拠ページ＆引用の明示**：各判定項目に参照ページ（`Page X`）と原文抜粋を紐づけて検算コストを削減
- **不足情報・追加ヒアリング項目の自動生成**：判断材料が不足している項目をチェックボックス付きの確認リストとして出力
- **汎用プリセット対応**：補助金（製造業・個人事業主）だけでなく、社内規定（リモートワーク・経費申請）などのダミー条件をワンクリックで切り替え可能
- **REST API & Docker対応**：FastAPIによる `/evaluate` エンドポイント（Swagger UI付き）と Docker Compose での一括起動に対応

## 🏗️ アーキテクチャ・技術スタック

```mermaid
graph LR
    A[公募要領・規定 PDF] --> B[PyMuPDF<br>ページ番号付きテキスト抽出]
    C[申請者・対象者の条件] --> D[Groq API<br>Structured Outputs / JSON]
    B --> D
    D --> E[Pydantic バリデーション<br>EvaluationReport]
    E --> F[FastAPI /evaluate]
    E --> G[Streamlit UI<br>適合判定・根拠・ヒアリング項目]
```

| レイヤー | 採用技術 | 役割 |
| --- | --- | --- |
| **Backend API** | FastAPI / Uvicorn | PDFアップロード＆要件照合のREST API（`/evaluate`, `/health`） |
| **Schema / Validation** | Pydantic v2 | LLM出力のJSON Schema定義と厳密な型検証 |
| **PDF Processing** | PyMuPDF (`pymupdf`) | ページ番号付きテキストの高速抽出 |
| **LLM** | Groq API (`qwen/qwen3.8-27b`) | 高速な構造化出力（JSONモード）による要件抽出・適合判定 |
| **Frontend UI** | Streamlit | PDFアップロード、プリセット入力、判定レポート＆チェックリスト表示 |
| **Infrastructure** | Docker / Docker Compose | Backend・Frontendの一括コンテナ起動 |

### 設計上の工夫

- **業務組み込みを見据えたスキーマ設計**：自由記述のチャットではなく、`RequirementCheck` / `EvaluationReport` のPydanticモデルで出力を固定し、UI表示や外部API連携にそのまま利用できるデータ構造にしました。
- **ハルシネーション対策と検算性**：判断材料がない項目は推測で「適合」にせず「要確認」＋追加質問リストへ振り分け、すべての判定に根拠ページと直接引用を必須化しています。
- **APIレート制限への配慮**：長文PDFに対して入力文字数スライダー（`max_chars`）と出力トークン制御を組み合わせ、無料枠APIでも約2〜3秒で安定動作するよう最適化しました。

## 📂 ディレクトリ構成

```text
doc-eligibility-checker/
├── .streamlit/
│   └── config.toml                # UIカラーテーマ設定
├── backend/
│   └── app/
│       ├── main.py                # FastAPI エントリポイント (/evaluate, /health)
│       ├── schemas.py             # Pydantic 出力スキーマ定義
│       ├── pdf_parser.py          # PyMuPDF ページ番号付きテキスト抽出
│       └── evaluator.py           # LLM (Structured Outputs) 照合ロジック
├── frontend/
│   └── app.py                     # Streamlit メインUI
├── sample_data/
│   └── dummy_profiles.json        # デモ用プリセット条件（架空データ）
├── docs/
│   └── images/
│       └── demo_result.png        # README用デモ画面スクリーンショット
├── Dockerfile
├── docker-compose.yml
├── .env.example                   # 環境変数テンプレート
├── requirements.txt
└── README.md
```

## 🚀 セットアップ手順

### 1. リポジトリのクローン & 環境変数の設定

```bash
git clone [https://github.com/h410-oss/doc-eligibility-checker.git](https://github.com/h410-oss/doc-eligibility-checker.git)
cd doc-eligibility-checker
cp .env.example .env
```

`.env` ファイルを開き、Groq APIキーを設定します。

```env
GROQ_API_KEY=your_groq_api_key_here
```

### 2. 起動方法

#### パターンA：Docker Compose で一括起動（推奨）

```bash
docker compose up --build
```

- **Webアプリ (Streamlit)**：`http://localhost:8501`
- **APIドキュメント (Swagger UI)**：`http://localhost:8000/docs`

#### パターンB：ローカルPython環境で起動

```bash
pip install -r requirements.txt

# Streamlit UI の起動
streamlit run frontend/app.py

# FastAPI の起動（別ターミナル）
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```