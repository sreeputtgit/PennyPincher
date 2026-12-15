"""Prepare searchable sections and rows from the bundled FY2026 sources."""

import re
from pathlib import Path

import pandas as pd

from .loaders import SAMPLE_FOLDER

CONTRACT_FOLDER = SAMPLE_FOLDER.parent / "contracts"
ACTUALS_FILE = SAMPLE_FOLDER / "Actuals_FY2026.xlsx"
PO_FILE = SAMPLE_FOLDER / "PO_Report_FY2026.xlsx"

Document = dict[str, str | int | float]


def _known(**fields) -> Document:
    """Omit missing tags, keeping valid values such as a zero balance."""
    return {
        key: value for key, value in fields.items()
        if pd.notna(value) and str(value).strip()
    }


def load_contracts(folder: Path = CONTRACT_FOLDER) -> list[Document]:
    """Keep the opening table and each Markdown section separately for citation."""
    documents = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"^> Mock document\..*$", "", text, flags=re.MULTILINE)
        intro, *sections = re.split(r"^## +", text, flags=re.MULTILINE)
        title, _, table = intro.partition("\n")
        name = title.removeprefix("# ").strip()
        fields = dict(re.findall(r"^\| (.*?) \| (.*?) \|$", table, re.MULTILINE))
        vendor = fields.get("Vendor") or fields.get("Supplier")
        centers = re.findall(r"\bCC\d+\b", table)
        tags = _known(
            source_type="policy" if path.stem.startswith("Policy_") else "contract",
            source_file=path.name,
            document_name=name,
            vendor=vendor,
            po_number=fields.get("Purchase order"),
            cost_center=centers[0] if len(centers) == 1 else None,
        )
        for part in ["Overview\n" + table, *sections]:
            heading, _, body = part.partition("\n")
            heading = heading.strip()
            header = " | ".join(item for item in (name, vendor, heading) if item)
            documents.append({
                **tags,
                "section": heading.split(". ", 1)[0],
                "section_title": heading,
                "chunk_text": f"{header}\n{body.strip()}",
            })
    return documents


def load_actuals(path: Path = ACTUALS_FILE) -> list[Document]:
    """Keep every posting, even when two lines share an invoice reference."""
    lines = pd.read_excel(path, sheet_name="Actuals", dtype={"PO_Number": "string"})
    documents = []
    for excel_row, row in enumerate(lines.itertuples(index=False), start=2):
        po = row.PO_Number
        if pd.isna(po) or not po.strip():
            match = re.search(r"\bPO\s*(\d{10})\b", row.CoDoc_Line_Text, re.I)
            po = match.group(1) if match else None
        tags = _known(
            source_type="actual",
            source_file=path.name,
            excel_row=excel_row,
            document_no=row.Document_No,
            reference=row.Reference,
            vendor=row.Creditor,
            po_number=po,
            cost_center=row.Source_Cost_Center,
            month=row.Posting_Period,
            amount_eur=row.Amount_EUR,
            doc_type=row.Doc_Type,
            gl_account=row.GL_Account,
        )
        # Include exact identifiers in the searchable text alongside the original line.
        context = " | ".join(
            str(tags[key]) for key in ("vendor", "reference", "po_number", "month")
            if key in tags
        )
        tags["chunk_text"] = f"{row.CoDoc_Line_Text}\n{context} | €{row.Amount_EUR:,.2f}"
        documents.append(tags)
    return documents


def load_pos(path: Path = PO_FILE) -> list[Document]:
    """Keep the most recent available snapshot for each purchase order."""
    snapshots = pd.read_excel(path, sheet_name="PO_Snapshots", dtype={"PO_Number": "string"})
    latest = snapshots.sort_values("Snapshot_Date").drop_duplicates("PO_Number", keep="last")
    documents = []
    for row in latest.itertuples(index=False):
        snapshot = str(row.Snapshot_Date)[:10]
        documents.append(_known(
            source_type="po",
            source_file=path.name,
            po_number=row.PO_Number,
            vendor=row.Vendor,
            owner=row.PO_Owner,
            cost_center=row.Cost_Center,
            snapshot_date=snapshot,
            month=snapshot[:7],
            start_date=row.Start_Date,
            end_date=row.End_Date,
            amount_eur=row.PO_Amount_EUR,
            invoiced_eur=row.Invoiced_To_Date_EUR,
            remaining_eur=row.Remaining_EUR,
            chunk_text=(
                f"PO {row.PO_Number} | {row.Vendor} | {row.PO_Description}\n"
                f"Owner {row.PO_Owner} | {row.Cost_Center} | {row.Start_Date} to {row.End_Date}\n"
                f"As of {snapshot} | Total €{row.PO_Amount_EUR:,.2f} | "
                f"Invoiced €{row.Invoiced_To_Date_EUR:,.2f} | Remaining €{row.Remaining_EUR:,.2f}"
            ),
        ))
    return documents


def load_documents() -> list[Document]:
    """Collect the three sources without writing files or calling external services."""
    return load_contracts() + load_actuals() + load_pos()
