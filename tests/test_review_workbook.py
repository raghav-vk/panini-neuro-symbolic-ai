"""Excel review workbooks: build, fill in as a reviewer would, import, validate."""

import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("openpyxl")
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import review_workbook as rw

ITEMS = ROOT / "data/reviews/silver_sample.jsonl"


def column(ws, title):
    return next(c.column for c in ws[1] if c.value == title)


def sign(wb, name="R. Reviewer", date=datetime.date(2026, 12, 20)):
    ws = wb["Start"]
    ws.cell(rw.find_row(ws, "Your name"), 2, name)
    ws.cell(rw.find_row(ws, "Review date"), 2, date)


def silver_args(tmp_path, **extra):
    return argparse.Namespace(items=ITEMS, output=tmp_path / "book.xlsx", ids=None, title="T",
                              workbook=tmp_path / "book.xlsx", reviewer=None, date=None, **extra)


def test_silver_workbook_round_trip_passes_the_validator(tmp_path):
    args = silver_args(tmp_path)
    rw.build_silver(args)
    wb = load_workbook(args.output)
    ws = wb["Items"]
    assert ws.max_row == 201 and ws["H2"].protection.locked is False and ws["C2"].protection.locked is True
    answer, left, right, note = (column(ws, t) for t in ("Your answer", "Correct first word", "Correct second word", "Note"))
    for r in range(2, 202):
        ws.cell(r, answer, "Correct")
    ws.cell(2, answer, "Wrong")
    ws.cell(2, left, "cā")
    ws.cell(2, right, "api")
    ws.cell(3, answer, "Unsure")
    ws.cell(3, note, "two readings")
    ws.cell(4, answer, "Not a junction")
    sign(wb)
    wb.save(args.output)
    args.output = tmp_path / "answers.jsonl"
    rw.import_silver(args)
    rows = [json.loads(line) for line in args.output.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 200 and rows[0]["decision"] == "wrong" and rows[0]["left"] == "cā"
    assert rows[1] == {"item_id": rows[1]["item_id"], "decision": "unsure", "left": "", "right": "",
                       "notes": "two readings", "reviewer": "R. Reviewer", "reviewed_at": "2026-12-20"}
    assert rows[2]["decision"] == "not_boundary"


def test_incomplete_silver_workbook_is_reported(tmp_path):
    args = silver_args(tmp_path)
    rw.build_silver(args)
    wb = load_workbook(args.output)
    wb["Items"].cell(2, column(wb["Items"], "Your answer"), "Unsure")
    sign(wb)
    wb.save(args.output)
    args.output = tmp_path / "answers.jsonl"
    with pytest.raises(SystemExit, match="problems"):
        rw.import_silver(args)


def test_rlcd_workbook_round_trip(tmp_path, monkeypatch):
    for name in ("ROOTS", "STEMS"):
        copy = tmp_path / getattr(rw, name).name
        shutil.copy(getattr(rw, name), copy)
        monkeypatch.setattr(rw, name, copy)
    monkeypatch.setattr(rw, "ROOT", tmp_path)
    book = tmp_path / "rlcd.xlsx"
    rw.build_rlcd(argparse.Namespace(output=book))
    args = argparse.Namespace(workbook=book, notes=tmp_path / "notes.md", dry_run=False, reviewer=None, date=None)
    with pytest.raises(SystemExit, match="nothing was written"):
        rw.import_rlcd(args)
    assert "draft_unreviewed" in rw.ROOTS.read_text(encoding="utf-8")

    wb = load_workbook(book)
    for name in ("Checks", "Cases", "Roots", "Stems"):
        ws = wb[name]
        for r in range(2, ws.max_row + 1):
            ws.cell(r, column(ws, "Your verdict"), "Agreed")
    ws = wb["Roots"]  # row 2 is BU, akarmaka
    ws.cell(2, column(ws, "Your verdict"), "Corrected")
    ws.cell(2, column(ws, "Correct karmakatva"), "sakarmaka")
    ws.cell(2, column(ws, "Your note"), "test reason")
    ws = wb["Stems"]  # row 2 is rAma, Pum
    ws.cell(2, column(ws, "Your verdict"), "Corrected")
    ws.cell(2, column(ws, "Correct genders"), "puṃ, strī")
    ws.cell(3, column(ws, "Your verdict"), "Rejected")
    ws.cell(3, column(ws, "Your note"), "not a stem")
    ws = wb["Simplifications"]
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 3, str(r - 1))
    sign(wb)
    wb.save(book)
    rw.import_rlcd(args)

    header, roots = rw.read_tsv(rw.ROOTS)
    assert header == ["code", "aupadeshika", "gana", "artha", "karmakatva", "status", "note"]
    assert (roots[0]["karmakatva"], roots[0]["status"]) == ("sakarmaka", "reviewed_corrected")
    assert roots[0]["note"] == "review (R. Reviewer): test reason"
    assert all(r["status"] == "reviewed_agreed" for r in roots[1:])
    assert roots[4]["note"] == "Atmanepada" and roots[1]["karmakatva"] == "sakarmaka"
    _, stems = rw.read_tsv(rw.STEMS)
    assert (stems[0]["lingas"], stems[0]["status"]) == ("Pum,Stri", "reviewed_corrected")
    assert stems[1]["status"] == "reviewed_rejected" and stems[1]["lingas"] == "Pum"
    notes = args.notes.read_text(encoding="utf-8")
    assert "BHAVE_FORM" in notes and "## Simplifications" in notes


def test_genders_are_read_tolerantly():
    assert rw.parse_lingas("napuṃsaka, puṃ") == "Napumsaka,Pum"
    assert rw.parse_lingas("M / F") == "Pum,Stri"
    with pytest.raises(ValueError):
        rw.parse_lingas("common")
