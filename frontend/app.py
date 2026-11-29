import json
import sys
import tempfile
import time
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR / "backend" / "app"))

from pdf_parser import extract_text_with_pages
from evaluator import evaluate_document

st.set_page_config(
    page_title="Doc Eligibility Checker",
    page_icon="📋",
    layout="wide",
)

# カスタムCSS（ヘッダーバナー・カード・バッジのスタイル調整）
st.markdown(
    """
    <style>
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
    }
    .hero-banner h1 {
        margin: 0;
        font-size: 1.8rem;
        font-weight: 700;
        color: #FFFFFF;
    }
    .hero-banner p {
        margin: 0.4rem 0 0 0;
        font-size: 0.95rem;
        color: #CBD5E1;
    }
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .metric-label {
        font-size: 0.8rem;
        color: #64748B;
        margin-bottom: 0.25rem;
    }
    .metric-value {
        font-size: 1.25rem;
        font-weight: 700;
        color: #0F172A;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .badge-ok { background:#DCFCE7; color:#166534; padding:2px 10px; border-radius:999px; font-weight:700; font-size:0.8rem; }
    .badge-warn { background:#FEF3C7; color:#92400E; padding:2px 10px; border-radius:999px; font-weight:700; font-size:0.8rem; }
    .badge-ng { background:#FEE2E2; color:#991B1B; padding:2px 10px; border-radius:999px; font-weight:700; font-size:0.8rem; }
    .quote-box {
        background-color: #F8FAFC;
        border-left: 3px solid #1E3A8A;
        padding: 0.5rem 0.75rem;
        margin-top: 0.5rem;
        font-size: 0.85rem;
        color: #334155;
        border-radius: 0 6px 6px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ヘッダーバナー
st.markdown(
    """
    <div class="hero-banner">
        <h1>📋 Doc Eligibility Checker</h1>
        <p>公募要領・補助金ガイドライン・社内規定などの長文PDFを構造化解析し、適合判定・根拠ページ・不足ヒアリング項目を自動生成</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# プリセットの読み込み
preset_path = ROOT_DIR / "sample_data" / "dummy_profiles.json"
presets: dict[str, str] = {}
if preset_path.exists():
    presets = json.loads(preset_path.read_text(encoding="utf-8"))

# セッション状態の初期化
if "eval_result" not in st.session_state:
    st.session_state.eval_result = None

# サイドバー：PDFアップロードと設定
with st.sidebar:
    st.header("1. 対象PDFの設定")
    uploaded_file = st.file_uploader(
        "公募要領・規定などのPDFを選択",
        type=["pdf"],
    )
    max_chars = st.slider(
        "解析する最大文字数（API上限対策）",
        min_value=3000,
        max_value=8000,
        value=7000,
        step=500,
    )
    st.divider()
    st.caption("※顧客情報や機密資料は入力せず、公開資料やダミー条件でお試しください。")

# メインエリア：条件入力（折りたたみ可能にして結果を見やすく）
with st.expander("2. 照合する条件（プロフィール）を入力", expanded=st.session_state.eval_result is None):
    preset_names = ["（自由入力）"] + list(presets.keys())
    selected_preset = st.selectbox("デモ用プリセットを選択（任意）", preset_names)

    default_text = "" if selected_preset == "（自由入力）" else presets[selected_preset]
    applicant_profile = st.text_area(
        "事業者情報・申請条件・対象者の状況などを箇条書きで入力してください",
        value=default_text,
        height=130,
        placeholder="例：\n- 業種: 製造業\n- 従業員数: 15名\n- 投資予定額: 500万円",
    )

    run_button = st.button("要件チェックを実行する", type="primary", use_container_width=True)

if run_button:
    if uploaded_file is None:
        st.warning("左側のサイドバーからPDFファイルをアップロードしてください。")
    elif not applicant_profile.strip():
        st.warning("照合する条件（プロフィール）を入力してください。")
    else:
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.getbuffer())
                tmp_path = Path(tmp.name)

            with st.spinner("PDFからページ番号付きテキストを抽出中..."):
                t0 = time.time()
                doc_text, page_count = extract_text_with_pages(tmp_path)
                parse_time = time.time() - t0

            with st.spinner("AI（Structured Outputs）で要件照合・判定レポートを生成中..."):
                t1 = time.time()
                report = evaluate_document(doc_text, applicant_profile, max_chars=max_chars)
                eval_time = time.time() - t1

            tmp_path.unlink(missing_ok=True)

            st.session_state.eval_result = {
                "report": report,
                "page_count": page_count,
                "elapsed": parse_time + eval_time,
            }
            st.rerun()

        except Exception as e:
            st.error(f"エラーが発生しました: {e}")

# 判定レポートの表示
if st.session_state.eval_result is not None:
    report = st.session_state.eval_result["report"]
    page_count = st.session_state.eval_result["page_count"]
    elapsed = st.session_state.eval_result["elapsed"]

    st.subheader(f"📄 {report.document_title}")

    status_icon = {"適合": "✅", "要確認": "⚠️", "対象外": "❌"}.get(report.overall_status, "ℹ️")
    c1, c2, c3, c4 = st.columns([1, 1.9, 0.9, 0.9])

    c1.markdown(
        f'<div class="metric-card"><div class="metric-label">総合判定</div><div class="metric-value">{status_icon} {report.overall_status}</div></div>',
        unsafe_allow_html=True,
    )
    c2.markdown(
        f'<div class="metric-card"><div class="metric-label">申請締切・期限</div><div class="metric-value">{report.deadline or "記載なし"}</div></div>',
        unsafe_allow_html=True,
    )
    c3.markdown(
        f'<div class="metric-card"><div class="metric-label">総ページ数</div><div class="metric-value">{page_count} ページ</div></div>',
        unsafe_allow_html=True,
    )
    c4.markdown(
        f'<div class="metric-card"><div class="metric-label">処理時間</div><div class="metric-value">{elapsed:.1f} 秒</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    st.info(f"**総合サマリー：** {report.summary}")

    col_left, col_right = st.columns([1.45, 1])

    with col_left:
        st.markdown("#### 🔍 項目別の適合判定（根拠ページ付き）")
        for check in report.checks:
            badge_cls = {"適合": "badge-ok", "要確認": "badge-warn", "対象外": "badge-ng"}.get(
                check.status, "badge-warn"
            )
            with st.container(border=True):
                st.markdown(
                    f'<span class="{badge_cls}">{check.status}</span> &nbsp; **{check.category}**',
                    unsafe_allow_html=True,
                )
                st.markdown(f"**要件：** {check.requirement_summary}")
                st.markdown(f"**判定理由：** {check.reason}")
                st.markdown(
                    f'<div class="quote-box">📖 <b>Page {check.evidence_page}</b>：『{check.evidence_quote}』</div>',
                    unsafe_allow_html=True,
                )

    with col_right:
        with st.container(border=True):
            st.markdown("#### ❓ 不足情報・追加ヒアリング項目")
            if report.missing_or_hearing_items:
                for idx, item in enumerate(report.missing_or_hearing_items):
                    st.checkbox(item, key=f"hearing_{idx}")
            else:
                st.write("追加で確認が必要な項目はありません。")

        with st.container(border=True):
            st.markdown("#### 📑 提出が必要な書類")
            if report.required_documents:
                for doc in report.required_documents:
                    st.markdown(f"- {doc}")
            else:
                st.write("書類の記載なし")

        with st.expander("🔧 構造化出力（JSON Schema）を確認"):
            st.json(report.model_dump())