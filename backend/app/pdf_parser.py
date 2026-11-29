from pathlib import Path
import pymupdf


def extract_text_with_pages(pdf_path: str | Path, max_pages: int | None = None) -> tuple[str, int]:
    """
    PDFからページ番号付きのテキストを抽出する。
    Returns:
        (ページ番号付き結合テキスト, 読み込んだページ数)
    """
    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)
    limit = min(total_pages, max_pages) if max_pages else total_pages

    pages_text: list[str] = []
    for i in range(limit):
        text = doc[i].get_text("text").strip()
        if text:
            pages_text.append(f"--- [Page {i + 1}] ---\n{text}")

    doc.close()
    return "\n\n".join(pages_text), limit


if __name__ == "__main__":
    sample_pdf = Path("data/sample_pdfs/sample.pdf")
    if not sample_pdf.exists():
        print(f"サンプルPDFが見つかりません: {sample_pdf}")
        print("data/sample_pdfs/ にテスト用PDFを sample.pdf という名前で置いてください。")
    else:
        extracted, count = extract_text_with_pages(sample_pdf)
        print(f"抽出完了: {count} ページ / 合計 {len(extracted):,} 文字")
        print("\n--- 先頭300文字プレビュー ---")
        print(extracted[:300])