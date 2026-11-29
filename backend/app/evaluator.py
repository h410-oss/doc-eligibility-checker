import json
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

try:
    from backend.app.schemas import EvaluationReport
    from backend.app.pdf_parser import extract_text_with_pages
except ImportError:
    from schemas import EvaluationReport
    from pdf_parser import extract_text_with_pages

load_dotenv()

GROQ_MODEL = "qwen/qwen3.8-27b"


def evaluate_document(
    document_text: str,
    applicant_profile: str,
    max_chars: int = 7000,
) -> EvaluationReport:
    """
    ページ番号付きPDFテキストと申請者・対象者の条件を照合し、
    Pydanticスキーマ（EvaluationReport）に沿った厳密なJSONレポートを返す。
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY が .env に設定されていません。")

    client = Groq(api_key=api_key, timeout=60.0)

    # APIのトークン上限エラーを防ぐため、長文すぎる場合は安全に切り詰める
    if len(document_text) > max_chars:
        print(f"※文書が長いため先頭 {max_chars:,} 文字を使用して判定します（元: {len(document_text):,} 文字）")
        document_text = document_text[:max_chars]

    schema_json = json.dumps(EvaluationReport.model_json_schema(), ensure_ascii=False, indent=2)

    system_prompt = f"""
あなたは公募要領・補助金規定・社内規定などの要件審査を行うプロのコンプライアンス担当者です。
提供された「文書テキスト（ページ番号付き）」と「申請者・対象者の条件」を厳密に照合し、必ず以下のJSONスキーマに完全準拠したJSONのみを出力してください。

ルール:
- 出力は純粋なJSONオブジェクトのみとすること（マークダウン記法や余計な説明文は不要）。
- 文書に記載がない事項や判断材料が足りない事項は推測で「適合」にせず、必ず「要確認」とすること。
- ステータスが「要確認」または「対象外」の項目がある場合、または総合判定が「要確認」の場合は、申請者・クライアントへ追加確認すべき具体的な質問を**必ず2〜4個** `missing_or_hearing_items` に出力すること（空配列にしないこと）。
- 各チェック項目（`checks`）は重要な3〜4項目に絞り、必ず根拠ページ番号（`--- [Page X] ---` の数字）と簡潔な直接引用（30〜50文字程度）を記載すること。
- 各説明文は簡潔（1〜2文）にまとめ、すべて自然な日本語で記述すること。


出力JSONスキーマ:
{schema_json}
"""

    user_prompt = f"""
【申請者・対象者の条件】
{applicant_profile}

【文書テキスト】
{document_text}
"""

    print(f"[Groq / {GROQ_MODEL}] で要件チェックを実行中...")
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
        max_tokens=900,
    )


    raw_json = response.choices[0].message.content
    # Pydanticで厳密に型検証・パースする
    return EvaluationReport.model_validate_json(raw_json)


if __name__ == "__main__":
    sample_pdf = Path("data/sample_pdfs/sample.pdf")
    if not sample_pdf.exists():
        print(f"サンプルPDFが見つかりません: {sample_pdf}")
        raise SystemExit(1)

    text, page_count = extract_text_with_pages(sample_pdf)
    print(f"PDF読み込み完了: {page_count} ページ ({len(text):,} 文字)")

    # テスト用の架空プロフィール（必要に応じて中身を変えて試せます）
    dummy_profile = """
- 業種: 製造業（法人・株式会社）
- 従業員数: 12名
- 資本金: 1,000万円
- 予定している取り組み: 老朽化した加工機械の入れ替えと業務効率化ツールの導入（投資予定額 300万円）
- その他: 直近の確定申告・納税は完了済み。賃上げ計画についてはまだ未定。
"""

    report = evaluate_document(text, dummy_profile)

    print("\n================ 判定レポート ================")
    print(f"文書タイトル : {report.document_title}")
    print(f"総合判定     : {report.overall_status}")
    print(f"締切         : {report.deadline or '記載なし'}")
    print(f"サマリー     : {report.summary}")

    print("\n--- 項目別チェック ---")
    for c in report.checks:
        print(f"[{c.status}] {c.category}: {c.requirement_summary}")
        print(f"   理由: {c.reason}")
        print(f"   根拠: P.{c.evidence_page} 「{c.evidence_quote}」")

    print("\n--- 不足情報・追加ヒアリング項目 ---")
    for item in report.missing_or_hearing_items:
        print(f"- {item}")