from typing import Literal
from pydantic import BaseModel, Field


class RequirementCheck(BaseModel):
    """個別の要件に対する適合判定と根拠"""
    category: str = Field(
        description="要件のカテゴリ（例：対象者要件、金額・補助率、対象経費、締切、必須書類など）"
    )
    requirement_summary: str = Field(
        description="PDFに記載されている要件の要約"
    )
    status: Literal["適合", "要確認", "対象外"] = Field(
        description="入力条件との照合結果"
    )
    reason: str = Field(
        description="その判定に至った具体的な理由"
    )
    evidence_page: int = Field(
        description="根拠が記載されているPDFのページ番号（1始まり）"
    )
    evidence_quote: str = Field(
        description="PDF内の該当箇所からの短い直接引用（検算用）"
    )


class EvaluationReport(BaseModel):
    """PDF全体の要件チェック最終レポート"""
    document_title: str = Field(
        description="読み込んだ公募要領・規定のタイトル"
    )
    overall_status: Literal["適合", "要確認", "対象外"] = Field(
        description="全体の総合判定"
    )
    summary: str = Field(
        description="総合判定の簡潔なサマリー（2〜3文）"
    )
    deadline: str | None = Field(
        default=None,
        description="申請締切や実施期限（記載がなければNone）"
    )
    required_documents: list[str] = Field(
        default_factory=list,
        description="提出が必要な書類リスト"
    )
    checks: list[RequirementCheck] = Field(
        description="項目ごとの詳細な適合判定リスト"
    )
    missing_or_hearing_items: list[str] = Field(
        default_factory=list,
        description="判定に不足している情報や、申請者・クライアントへ追加確認すべき質問リスト"
    )