#!/usr/bin/env python3
"""Check mandatory Phase 3 deliverables and traceability vocabulary."""
import csv, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=["PHASE3_COMPLETION_REPORT.md","FINAL_PROJECT_AUDIT.md","REQUIREMENT_TRACEABILITY_MATRIX.csv","RESEARCH_RESULTS.md","EXTERNAL_BLOCKERS.md","DEPLOYMENT_GUIDE.md","MODEL_CARD.md","DATASET_CARD.md","SECURITY_ASSESSMENT.md","PRIVACY_ASSESSMENT.md","TEST_EXECUTION_REPORT.md","PERFORMANCE_REPORT.md","FINAL_PROJECT_REPORT.md","FINAL_PROJECT_REPORT.docx","FINAL_PROJECT_REPORT.pdf","RESEARCH_PAPER_MANUSCRIPT.md","RESEARCH_PAPER_MANUSCRIPT.docx","RESEARCH_PAPER_MANUSCRIPT.pdf","VIVA_PREPARATION_GUIDE.md","DEMONSTRATION_GUIDE.md","README.md","PROGRESS.md","DECISIONS.md"]
ALLOWED={"IMPLEMENTED_AND_VERIFIED","IMPLEMENTED_AWAITING_EXTERNAL_VALIDATION","IMPLEMENTED_NOT_FULLY_VERIFIED","BLOCKED_BY_EXTERNAL_DEPENDENCY","NOT_IMPLEMENTED"}
def main():
 missing=[p for p in FILES if not (ROOT/p).exists()]
 rows=list(csv.DictReader((ROOT/"REQUIREMENT_TRACEABILITY_MATRIX.csv").open()))
 bad=[r["requirement_id"] for r in rows if r["status"] not in ALLOWED]
 screenshots=list((ROOT/"reports/screenshots").glob("*.png")); diagrams=ROOT/"docs/TECHNICAL_DIAGRAMS.md"
 report={"mandatory_files":len(FILES),"missing":missing,"traceability_rows":len(rows),"invalid_status_rows":bad,"screenshots":len(screenshots),"diagrams_present":diagrams.exists()}
 print(json.dumps(report,indent=2))
 if missing or bad or len(screenshots)<3 or not diagrams.exists(): raise SystemExit(1)
if __name__=="__main__":main()
