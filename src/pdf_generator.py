"""
Kindle to PDF Converter - PDF Generator

キャプチャした画像からPDFを生成するモジュール（img2pdf使用）
"""

import img2pdf
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


def generate_pdf(
    image_dir: Path,
    output_path: Path,
    title: str = "Kindle Book",
    author: str = "Amazon Kindle",
    cleanup: bool = False
) -> int:
    """
    キャプチャ画像からPDFを生成する（ロスレス変換）

    Args:
        image_dir: 画像ディレクトリ
        output_path: 出力PDFパス
        title: PDFタイトル
        author: PDF作成者
        cleanup: 完了後画像を削除するか

    Returns:
        ページ数
    """
    try:
        # 画像ファイルを取得（ソート済み）
        images = sorted(image_dir.glob("page_*.png"))

        if not images:
            logger.warning("No images found in capture directory")
            return 0

        logger.info(f"Found {len(images)} images")

        # 出力ディレクトリを作成
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # img2pdfでロスレス変換
        with open(output_path, "wb") as f:
            f.write(img2pdf.convert([str(img) for img in images]))

        logger.info(f"PDF generated successfully: {output_path}")

        # 画像ファイルを削除（オプション）
        if cleanup:
            for img in images:
                img.unlink()
            logger.info(f"Cleaned up {len(images)} image files")

        return len(images)

    except Exception as e:
        logger.error(f"Failed to generate PDF: {e}")
        raise


def read_progress(capture_dir: Path) -> dict:
    """
    キャプチャ進捗ファイルを読み込む

    Args:
        capture_dir: キャプチャディレクトリ

    Returns:
        進捗情報の辞書
    """
    progress_file = capture_dir / "progress.json"

    if not progress_file.exists():
        return {}

    try:
        with open(progress_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to read progress file: {e}")
        return {}


def add_metadata(
    pdf_path: Path,
    title: str = "Kindle Book",
    author: str = "Amazon Kindle",
    creator: str = "Kindle to PDF Converter"
) -> None:
    """
    PDFにメタデータを追加する（PyPDF2使用）

    Args:
        pdf_path: PDFファイルパス
        title: タイトル
        author: 作成者
        creator: 作成ツール
    """
    try:
        from PyPDF2 import PdfReader, PdfWriter

        # PDFを読み込み
        reader = PdfReader(pdf_path)
        writer = PdfWriter()

        # 全ページをコピー
        for page in reader.pages:
            writer.add_page(page)

        # メタデータを設定
        writer.add_metadata({
            "/Title": title,
            "/Author": author,
            "/Creator": creator,
            "/CreationDate": datetime.now().strftime("D:%Y%m%d%H%M%S+00'00'"),
            "/ModDate": datetime.now().strftime("D:%Y%m%d%H%M%S+00'00'")
        })

        # 上書き保存
        with open(pdf_path, "wb") as f:
            writer.write(f)

        logger.info(f"Metadata added to PDF: {pdf_path}")

    except ImportError:
        logger.warning("PyPDF2 not installed, skipping metadata")
    except Exception as e:
        logger.warning(f"Failed to add metadata: {e}")
