import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from backend.app.evaluator import evaluate_document
from backend.app.pdf_parser import extract_text_with_pages
from backend.app.schemas import EvaluationReport

app = FastAPI(
    title="Doc Eligibility Checker API",
    description="公募要領・補助金ガイドライン・社内規定などの長文PDFを構造化解析し、適合判定と不足項目リストを返すAPI",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/evaluate", response_model=EvaluationReport)
async def evaluate_pdf(
    file: UploadFile = File(..., description="解析対象のPDFファイル"),
    applicant_profile: str = Form(..., description="照合する事業者情報・申請条件"),
    max_chars: int = Form(7000, description="解析する最大文字数"),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDFファイルをアップロードしてください。")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(await file.read())
            tmp_path = Path(tmp.name)

        doc_text, _ = extract_text_with_pages(tmp_path)
        report = evaluate_document(doc_text, applicant_profile, max_chars=max_chars)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)