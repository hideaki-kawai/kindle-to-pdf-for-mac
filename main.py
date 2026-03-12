#!/usr/bin/env python3
"""
Kindle to PDF Converter - Main Entry Point

Kindle for MacアプリからPDFを生成するコマンドラインツール
AppleScript + Pythonハイブリッド方式
"""

import logging
import subprocess
import sys
import json
from pathlib import Path
import argparse

from src.pdf_generator import generate_pdf, read_progress, add_metadata

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/kindle2pdf.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class KindleConverter:
    """Kindle to PDF コンバータクラス"""

    def __init__(self, base_dir: Path = None):
        """
        初期化

        Args:
            base_dir: ベースディレクトリ（デフォルト: プロジェクトディレクトリ）
        """
        if base_dir is None:
            # プロジェクトディレクトリを使用
            base_dir = Path(__file__).parent.absolute()

        self.base_dir = base_dir
        self.capture_dir = base_dir / "capture"
        self.output_dir = base_dir / "output"
        self.applescript_path = Path(__file__).parent / "src" / "kindle_capture.applescript"

    def setup_directories(self):
        """ディレクトリを作成する"""
        self.capture_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Setup directories: {self.base_dir}")

    def check_permissions(self) -> bool:
        """
        macOSアクセシビリティ権限をチェックする

        Returns:
            権限がある場合True
        """
        # TerminalまたはPythonがアクセシビリティ権限を持っているかチェック
        try:
            result = subprocess.run([
                "osascript",
                "-e", 'tell application "System Events" to get name of processes'
            ], capture_output=True, text=True, timeout=5)

            if result.returncode == 0:
                logger.info("Accessibility permissions: OK")
                return True
            else:
                logger.error("Accessibility permissions: DENIED")
                return False

        except Exception as e:
            logger.warning(f"Could not check permissions: {e}")
            return True  # チェック不能な場合は続行

    def check_kindle_running(self) -> bool:
        """
        Kindleアプリが起動しているかチェック

        Returns:
            起動している場合True
        """
        try:
            result = subprocess.run([
                "osascript",
                "-e", 'tell application "System Events" to return (name of processes) contains "Kindle"'
            ], capture_output=True, text=True)

            is_running = result.stdout.strip() == "true"
            return is_running

        except Exception as e:
            logger.warning(f"Could not check Kindle status: {e}")
            return False

    def run_capture(self) -> bool:
        """
        AppleScriptを実行してキャプチャを行う

        Returns:
            成功時True
        """
        if not self.applescript_path.exists():
            logger.error(f"AppleScript not found: {self.applescript_path}")
            return False

        logger.info("Starting Kindle capture via AppleScript...")

        try:
            # 環境変数を設定してAppleScriptを実行
            import os
            env = os.environ.copy()
            env["KINDLE_PDF_OUTPUT"] = str(self.capture_dir) + "/"

            # AppleScriptを実行
            result = subprocess.run([
                "osascript",
                str(self.applescript_path)
            ], capture_output=True, text=True, timeout=7200, env=env)  # 2時間タイムアウト

            # 標準出力とエラーをログ
            if result.stdout:
                logger.info(f"AppleScript output: {result.stdout}")

            if result.stderr:
                logger.warning(f"AppleScript stderr: {result.stderr}")

            return result.returncode == 0

        except subprocess.TimeoutExpired:
            logger.error("AppleScript execution timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to run AppleScript: {e}")
            return False

    def generate_pdf(
        self,
        output_name: str = "KindleBook.pdf",
        title: str = "Kindle Book",
        author: str = "Amazon Kindle",
        cleanup: bool = False
    ) -> bool:
        """
        キャプチャ画像からPDFを生成

        Args:
            output_name: 出力ファイル名
            title: PDFタイトル
            author: PDF作成者
            cleanup: 画像を削除するか

        Returns:
            成功時True
        """
        # 進捗ファイルを読み込み
        progress = read_progress(self.capture_dir)

        if not progress:
            logger.error("No progress file found. Capture may have failed.")
            return False

        total_pages = progress.get("total_pages", 0)

        if total_pages == 0:
            logger.error("No pages captured")
            return False

        logger.info(f"Found {total_pages} captured pages")

        # PDFを生成
        output_path = self.output_dir / output_name

        try:
            page_count = generate_pdf(
                self.capture_dir,
                output_path,
                title=title,
                author=author,
                cleanup=cleanup
            )

            logger.info(f"✓ PDF生成完了: {output_path} ({page_count} pages)")

            # メタデータを追加
            add_metadata(output_path, title=title, author=author)

            return True

        except Exception as e:
            logger.error(f"Failed to generate PDF: {e}")
            return False

    def convert(
        self,
        output_name: str = "KindleBook.pdf",
        title: str = "Kindle Book",
        author: str = "Amazon Kindle",
        cleanup: bool = False
    ) -> bool:
        """
        キャプチャからPDF生成までの一連の処理を実行

        Args:
            output_name: 出力ファイル名
            title: PDFタイトル
            author: PDF作成者
            cleanup: キャプチャ画像を削除するか

        Returns:
            成功時True
        """
        logger.info("=== Kindle to PDF Converter ===")

        # ディレクトリ設定
        self.setup_directories()

        # 権限チェック
        if not self.check_permissions():
            logger.error("\n" + "="*60)
            logger.error("アクセシビリティ権限が必要です")
            logger.error("="*60)
            logger.error("\n以下の手順で権限を設定してください：")
            logger.error("1. [システム設定] → [プライバシーとセキュリティ] → [アクセシビリティ]")
            logger.error("2. [ターミナル] または [Python] にチェックを入れる")
            logger.error("3. 設定後、再度実行してください\n")
            return False

        # Kindle起動チェック
        if not self.check_kindle_running():
            logger.error("\n" + "="*60)
            logger.error("Kindle for Macアプリが起動していません")
            logger.error("="*60)
            logger.error("\n以下の手順で準備してください：")
            logger.error("1. Kindle for Macアプリを起動")
            logger.error("2. ログインする")
            logger.error("3. PDF化したい本を開く")
            logger.error("4. 1ページ目に移動する")
            logger.error("5. 準備ができたら再度実行してください\n")
            return False

        logger.info("✓ Kindleアプリが起動しています")

        # キャプチャ実行
        if not self.run_capture():
            logger.error("Capture failed")
            return False

        # PDF生成
        if not self.generate_pdf(output_name, title, author, cleanup):
            return False

        logger.info("\n" + "="*60)
        logger.info("✓ 変換完了！")
        logger.info("="*60)
        logger.info(f"\n出力先: {self.output_dir / output_name}\n")

        return True


def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description='Kindle to PDF Converter - Kindle for Macの本をPDFに変換'
    )

    parser.add_argument(
        '--output', '-o',
        default='KindleBook.pdf',
        help='出力PDFファイル名 (default: KindleBook.pdf)'
    )

    parser.add_argument(
        '--title', '-t',
        default='Kindle Book',
        help='PDFタイトル (default: "Kindle Book")'
    )

    parser.add_argument(
        '--author', '-a',
        default='Amazon Kindle',
        help='PDF作成者 (default: "Amazon Kindle")'
    )

    parser.add_argument(
        '--cleanup', '-c',
        action='store_true',
        help='PDF作成後、キャプチャ画像を削除'
    )

    parser.add_argument(
        '--base-dir',
        type=lambda p: Path(p).absolute(),
        default=None,
        help='ベースディレクトリ (default: ~/kindle-pdf)'
    )

    args = parser.parse_args()

    # コンバータを作成して実行
    converter = KindleConverter(base_dir=args.base_dir)

    success = converter.convert(
        output_name=args.output,
        title=args.title,
        author=args.author,
        cleanup=args.cleanup
    )

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
