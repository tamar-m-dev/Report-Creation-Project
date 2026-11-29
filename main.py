
from pathlib import Path
import json
from dataclasses import asdict

from src.services.report_pipeline import ReportPipeline


def process_all_reports():

    input_dir = Path("input_pdfs")
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_dir.exists():
        print(f"[!] Input directory not found at: {input_dir}")
        return

    pdf_files = sorted(input_dir.glob("*.pdf"))

    if not pdf_files:
        print("[!] No PDF files found in the input directory.")
        return

    pipeline = ReportPipeline()

    successful = 0
    failed = 0

    for pdf_path in pdf_files:

        print(f"\n{'=' * 50}")
        print(f"מעבד את הקובץ: {pdf_path.name}")
        print(f"{'=' * 50}")

        try:
            # עיבוד מלא והפקת Excel דרך ה-Pipeline
            report_result = pipeline.process(
                pdf_path,
                output_dir=output_dir,
            )

            # שמירת JSON
            json_path = output_dir / f"{pdf_path.stem}_output.json"

            with open(json_path, "w", encoding="utf-8") as file:
                json.dump(
                    asdict(report_result),
                    file,
                    ensure_ascii=False,
                    indent=4,
                    default=str,
                )

            excel_path = output_dir / f"{pdf_path.stem}_output.xlsx"

            print(f"[✓] JSON נשמר: {json_path}")
            print(f"[✓] Excel נשמר: {excel_path}")

            successful += 1

        except Exception as error:
            print(f"[!] שגיאה בעיבוד {pdf_path.name}: {error}")
            failed += 1

    print("\n========== סיכום עיבוד ==========")
    print(f"קבצים שהצליחו: {successful}")
    print(f"קבצים שנכשלו: {failed}")
    print(f"סה\"כ קבצים: {len(pdf_files)}")
    print(f"תיקיית פלט: {output_dir.resolve()}")


if __name__ == "__main__":
    process_all_reports()
