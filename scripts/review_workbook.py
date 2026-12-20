#!/usr/bin/env python3
"""Excel worksheets for reviewers who do not use GitHub, and their way back into the repository.

    review_workbook.py build-silver ITEMS --output BOOK.xlsx [--ids IDS] [--title TITLE]
    review_workbook.py import-silver ITEMS BOOK.xlsx --output ANSWERS.jsonl [--ids IDS]
    review_workbook.py build-rlcd --output BOOK.xlsx
    review_workbook.py import-rlcd BOOK.xlsx [--notes NOTES.md] [--dry-run]

The silver workbook is the Excel form of the browser worksheet (issues #67 and #68): the same
items, the same four answers, and import-silver writes the same answers file, checked by
validate_review.check_answers. The RLCD workbook is the Excel form of issue #78: import-rlcd
writes the reviewed rows back to the root and stem tables and the remaining answers to a notes file.

The reviewer needs only Excel (or LibreOffice, or Google Sheets) and email. Items are SLP1 in
the repository; the workbooks show IAST and Devanagari. Needs openpyxl, and vidyut for Devanagari.
"""

import argparse
import datetime
import json
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from panini.translit import slp1_to_devanagari, slp1_to_iast
from validate_review import check_answers, read_jsonl

ROOTS, STEMS = ROOT / "data/rlcd/dhatu_constraints.tsv", ROOT / "data/rlcd/stem_lexicon.tsv"
GUIDE = ROOT / "docs/RLCD_CONSTRAINTS.md"

ANSWERS = {"Correct": "correct", "Wrong": "wrong", "Not a junction": "not_boundary", "Unsure": "unsure"}
VERDICTS = {"Agreed": "reviewed_agreed", "Corrected": "reviewed_corrected", "Rejected": "reviewed_rejected"}
LINGA_NAMES = {"Pum": "puṃ", "Stri": "strī", "Napumsaka": "napuṃsaka"}
LINGA_INPUT = {"pum": "Pum", "puṃ": "Pum", "m": "Pum", "masculine": "Pum", "पुं": "Pum",
               "stri": "Stri", "strī": "Stri", "f": "Stri", "feminine": "Stri", "स्त्री": "Stri",
               "napumsaka": "Napumsaka", "napuṃsaka": "Napumsaka", "napum": "Napumsaka", "napuṃ": "Napumsaka",
               "n": "Napumsaka", "neuter": "Napumsaka", "नपुंसक": "Napumsaka"}
LOOK_CLOSELY = {"01.0979", "04.0086", "01.1160", "02.0026"}  # named in issue #78

FONT = "Arial"
BASE, BOLD = Font(name=FONT, size=11), Font(name=FONT, size=11, bold=True)
HEAD = Font(name=FONT, size=11, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="305496")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")  # yellow: the cells the reviewer fills in
FLAG_FILL = PatternFill("solid", fgColor="FCE4D6")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


# ---------- shared sheet helpers ----------

def devanagari(text):
    """Devanagari, or an empty string when vidyut is not installed."""
    try:
        return slp1_to_devanagari(text)
    except ImportError:
        return ""


def table(ws, header_row, headers, rows, inputs, widths):
    """Write a table. `inputs` are the 0-based columns the reviewer fills in."""
    for c, title in enumerate(headers, 1):
        cell = ws.cell(header_row, c, title)
        cell.font, cell.fill, cell.border = HEAD, HEAD_FILL, BOX
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for r, row in enumerate(rows, header_row + 1):
        for c, value in enumerate(row, 1):
            cell = ws.cell(r, c, value)
            cell.font, cell.border, cell.alignment = BASE, BOX, WRAP
            if c - 1 in inputs:
                cell.fill, cell.protection = INPUT_FILL, Protection(locked=False)
    for c, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(header_row, c).column_letter].width = width
    ws.freeze_panes = ws.cell(header_row + 1, 1)


def dropdown(ws, choices, cells, strict=True):
    rule = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True)
    rule.showErrorMessage = strict
    rule.error, rule.errorTitle = "Please choose one of: " + ", ".join(choices), "Choose from the list"
    ws.add_data_validation(rule)
    rule.add(cells)


def protect(ws):
    """Lock everything but the yellow cells. No password: this only prevents accidents."""
    ws.protection.sheet = True
    ws.protection.formatColumns = ws.protection.formatRows = False  # resizing stays allowed


def text_lines(ws, lines, width=110):
    """A column of wrapped paragraphs; a line that starts with '# ' is a heading."""
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 26, width - 26
    for r, line in enumerate(lines, 1):
        if isinstance(line, tuple):  # (label, value) pair
            ws.cell(r, 1, line[0]).font = BOLD
            ws.cell(r, 2, line[1]).font = BASE
            ws.cell(r, 2).alignment = WRAP
            continue
        heading = line.startswith("# ")
        cell = ws.cell(r, 1, line[2:] if heading else line)
        cell.font = Font(name=FONT, size=14 if r == 1 else 12, bold=True) if heading else BASE
        cell.alignment = WRAP
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        ws.row_dimensions[r].height = 22 if heading else 15 * max(1, -(-len(line) // width))


def find_row(ws, label):
    for row in ws.iter_rows(min_col=1, max_col=1):
        if row[0].value == label:
            return row[0].row
    raise SystemExit(f"{ws.title}: the row '{label}' is missing; was the layout changed?")


def text(value):
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.strftime("%Y-%m-%d")
    return "" if value is None else str(value).strip()


def signature(ws, args):
    """Reviewer name and ISO date from the Start sheet, unless given on the command line."""
    name = args.reviewer or text(ws.cell(find_row(ws, "Your name"), 2).value)
    date = args.date or text(ws.cell(find_row(ws, "Review date"), 2).value)
    for pattern in ("%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y"):  # typed as text, day first
        try:
            date = datetime.datetime.strptime(date, pattern).date().isoformat()
        except ValueError:
            pass
    return name, date


def sheet_rows(ws, header_row=1):
    """Rows under the header as dicts keyed by the header text."""
    headers = [text(c.value) for c in ws[header_row]]
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        if any(v is not None for v in row):
            yield dict(zip(headers, (text(v) for v in row)))


def start_sheet(wb, lines):
    """The Start sheet: instructions, then yellow name and date cells."""
    ws = wb.active
    ws.title = "Start"
    text_lines(ws, lines + [("Your name", ""), ("Review date", "")])
    for label in ("Your name", "Review date"):
        cell = ws.cell(find_row(ws, label), 2)
        cell.fill, cell.border, cell.protection = INPUT_FILL, BOX, Protection(locked=False)
    ws.cell(find_row(ws, "Review date"), 2).number_format = "yyyy-mm-dd"
    return ws


# ---------- silver sample (issues #67, #68) ----------

def highlighted(item, convert):
    """The sentence with the fused form in bold red."""
    start, end = item["span"]
    before, hit, after = (convert(item["sentence"][a:b]) for a, b in ((0, start), (start, end), (end, None)))
    mark = InlineFont(rFont=FONT, sz=11, b=True, color="C00000")
    plain = InlineFont(rFont=FONT, sz=11)
    return CellRichText(*[TextBlock(font, part) for font, part in ((plain, before), (mark, hit), (plain, after)) if part])


def build_silver(args):
    items = read_jsonl(args.items)
    if args.ids:
        wanted = set(json.loads(args.ids.read_text(encoding="utf-8")))
        items = [i for i in items if i["item_id"] in wanted]
    with_devanagari = bool(devanagari("a"))
    n, last = len(items), len(items) + 1
    wb = Workbook()
    start = start_sheet(wb, [
        f"# {args.title}",
        f"Thank you for reviewing. There are {n} items on the sheet named Items (tab at the bottom). "
        "Each row is one place where two words were joined by sandhi in a sentence.",
        "# What each row shows",
        "Sentence: the sentence, with the joined (fused) form in bold red. Fused form: that form alone. "
        "Proposed first word and second word: the two separate words our program thinks it was made from, sandhi undone.",
        "# What to do: fill in the yellow cells only",
        "Your answer: click the cell and choose from the list.",
        "   Correct: the two proposed words are right as written.",
        "   Wrong: the split is wrong. Type the right two words in the next two columns (sandhi undone).",
        "   Not a junction: this is not sandhi between two separate words, for example it is inside a compound, "
        "or the red word is the wrong one.",
        "   Unsure: you cannot decide. Please say why in the Note column.",
        "You may type in Devanagari or in Roman letters with diacritics (IAST); both are accepted. "
        "A note is welcome on any row. The Check column turns to OK when a row is complete.",
        "# Example",
        "Fused form cāpi, proposed ca + api: choose Correct. If the proposal had been ca + pi, you would choose "
        "Wrong and type ca and api in the two columns.",
        "# Saving and sending it back",
        "Save the file as usual (keep it an Excel .xlsx file) as often as you like; you can stop and continue "
        "any day. When Progress below shows every item answered and nothing left to fix, type your name and "
        "the date below and email the file back.",
        ("Progress", f'=COUNTA(Items!H2:H{last})&" of {n} answered"'),
        ("Rows to fix", f'=COUNTIF(Items!L2:L{last},"Type both words")+COUNTIF(Items!L2:L{last},"Add a note")'),
    ])
    start.cell(find_row(start, "Rows to fix"), 2).alignment = Alignment(horizontal="left")

    ws = wb.create_sheet("Items")
    rows = []
    for number, item in enumerate(items, 1):
        r = number + 1
        rows.append([
            number, item["item_id"], highlighted(item, slp1_to_iast),
            highlighted(item, slp1_to_devanagari) if with_devanagari else "",
            slp1_to_iast(item["surface"]) + (f"\n{devanagari(item['surface'])}" if with_devanagari else ""),
            slp1_to_iast(item["proposed_left"]) + (f"\n{devanagari(item['proposed_left'])}" if with_devanagari else ""),
            slp1_to_iast(item["proposed_right"]) + (f"\n{devanagari(item['proposed_right'])}" if with_devanagari else ""),
            "", "", "", "",
            f'=IF(H{r}="","",IF(AND(H{r}="Wrong",OR(TRIM(I{r})="",TRIM(J{r})="")),"Type both words",'
            f'IF(AND(H{r}="Unsure",TRIM(K{r})=""),"Add a note","OK")))',
        ])
    table(ws, 1, ["No.", "Item ID", "Sentence (fused form in red)", "Sentence in Devanagari", "Fused form",
                  "Proposed first word", "Proposed second word", "Your answer", "Correct first word",
                  "Correct second word", "Note", "Check"],
          rows, inputs={7, 8, 9, 10}, widths=[6, 17, 60, 60, 18, 18, 18, 16, 20, 20, 40, 16])
    if not with_devanagari:
        ws.column_dimensions["D"].hidden = True
    ws.row_dimensions[1].height = 32
    dropdown(ws, list(ANSWERS), f"H2:H{last}")
    protect(ws)
    wb.save(args.output)
    print(f"Built {args.output} ({n} items{'' if with_devanagari else '; no Devanagari, vidyut is not installed'})")


def import_silver(args):
    wb = load_workbook(args.workbook, data_only=True)
    reviewer, date = signature(wb["Start"], args)
    answers = []
    for row in sheet_rows(wb["Items"]):
        answer = row["Your answer"]
        if not answer and not row["Note"]:
            continue
        decision = ANSWERS.get(answer, answer)
        wrong = decision == "wrong"
        answers.append({"item_id": row["Item ID"], "decision": decision,
                        "left": row["Correct first word"] if wrong else "",
                        "right": row["Correct second word"] if wrong else "",
                        "notes": row["Note"], "reviewer": reviewer, "reviewed_at": date})
    ids = json.loads(args.ids.read_text(encoding="utf-8")) if args.ids else None
    errors = check_answers(read_jsonl(args.items), answers, ids)
    args.output.write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in answers), encoding="utf-8")
    print(f"Wrote {args.output} ({len(answers)} answers)")
    for error in errors:
        print(error)
    if errors:
        raise SystemExit(f"{args.workbook}: {len(errors)} problems; the answers file is not ready to hand in")
    print("The answers pass the validator.")


# ---------- RLCD tables (issue #78) ----------

def read_tsv(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    return header, [dict(zip(header, line.split("\t") + [""] * len(header))) for line in lines[1:] if line]


def guide_tables():
    """The checks table, the case table and the simplifications, read from the guide."""
    lines = GUIDE.read_text(encoding="utf-8").splitlines()
    tables, current = [], None
    for line in lines:
        if line.startswith("|"):
            cells = [c.strip().replace("`", "").replace("*", "") for c in line.strip("|").split("|")]
            if current is None:
                current = []
                tables.append(current)
            if not set(cells[0]) <= set("- :"):
                current.append(cells)
        else:
            current = None
    start = next(i for i, line in enumerate(lines) if line.startswith("**Known simplifications"))
    simplifications, item = [], None
    for line in lines[start + 1:]:
        if line[:2] in {f"{k}." for k in range(1, 10)}:
            item = [line[2:].strip()]
            simplifications.append(item)
        elif line.startswith("   ") and item:
            item.append(line.strip())
        elif line.startswith("#"):
            break
    return tables[0][1:], tables[1][1:], [" ".join(s).replace("*", "").replace("`", "") for s in simplifications]


def both(slp1, strict=True):
    shown = slp1_to_iast(slp1, strict=strict).replace("\\", "")  # accent marks stay in the Devanagari only
    return f"{shown}\n{devanagari(slp1)}" if devanagari("a") else shown


def build_rlcd(args):
    checks, cases, simplifications = guide_tables()
    _, roots = read_tsv(ROOTS)
    _, stems = read_tsv(STEMS)
    verdicts = list(VERDICTS)
    wb = Workbook()
    start_sheet(wb, [
        "# Grammarian review: RLCD constraint layer, root table and stem table",
        "Our program builds a simple Sanskrit clause from grammatical choices (root, voice, tense, person, "
        "number, participants and their roles). Before any form is derived, a set of checks decides whether "
        "the choices are allowed. Those checks rest on two small tables: which roots are sakarmaka or "
        "akarmaka, and which genders each nominal stem takes. Everything here is a draft and needs your review.",
        "# What to do: fill in the yellow cells only",
        "There are five sheets after this one (tabs at the bottom). In each, choose a verdict from the list "
        "in the yellow Your verdict cell, and add a correction or note where needed.",
        "   Agreed: the row is right as it stands.",
        "   Corrected: something is wrong. Give the right value in the Correct... column, and the reason in the note.",
        "   Rejected: the row should be removed, or cannot be fixed as it stands. Please say why in the note.",
        ("1. Checks", "Is each rule right, and is its sūtra basis right? Entries with a question mark are the ones we doubt most."),
        ("2. Cases", "The vibhakti given to each role in each voice. Is each row and its basis right?"),
        ("3. Roots", f"{len(roots)} roots. Is sakarmaka / akarmaka right for the meaning given? The four shaded rows deserve the closest look."),
        ("4. Stems", f"{len(stems)} stems. Are the genders right, and the kind? Kind is nyap for stems ending in a feminine suffix (sītā, nadī), otherwise basic."),
        ("5. Simplifications", "Five things the program does not handle yet. Number them 1 (lift first) to 5 (can wait)."),
        "# Example",
        "Root row vas (nivāse), draft akarmaka. If you agree, choose Agreed. If you hold it should be sakarmaka "
        "for this meaning, choose Corrected, choose sakarmaka under Correct karmakatva, and give the reason in the note.",
        "You may type notes in English, Devanagari or Roman letters, whichever is easiest.",
        "# Saving and sending it back",
        "Save the file as usual (keep it an Excel .xlsx file); you can stop and continue any day. When every "
        "row has a verdict, type your name and the date below and email the file back.",
        ("Progress", f'=(COUNTA(Checks!D2:D{len(checks) + 1})+COUNTA(Cases!F2:F{len(cases) + 1})'
                     f'+COUNTA(Roots!G2:G{len(roots) + 1})+COUNTA(Stems!E2:E{len(stems) + 1}))'
                     f'&" of {len(checks) + len(cases) + len(roots) + len(stems)} rows have a verdict"'),
    ])

    ws = wb.create_sheet("Checks")
    table(ws, 1, ["Code", "Rule as implemented", "Draft basis", "Your verdict", "Correct rule or basis", "Note"],
          [row + ["", "", ""] for row in checks], inputs={3, 4, 5}, widths=[30, 58, 44, 14, 40, 40])
    dropdown(ws, verdicts, f"D2:D{len(checks) + 1}")

    ws = wb.create_sheet("Cases")
    table(ws, 1, ["Role", "Kartari", "Karmaṇi", "Bhāve", "Draft basis", "Your verdict", "Correction", "Note"],
          [row + ["", "", ""] for row in cases], inputs={5, 6, 7}, widths=[14, 12, 12, 12, 30, 14, 40, 40])
    dropdown(ws, verdicts, f"F2:F{len(cases) + 1}")

    ws = wb.create_sheet("Roots")
    table(ws, 1, ["Code", "Root (as in the Dhātupāṭha)", "Gaṇa", "Meaning (artha)", "Draft karmakatva",
                  "Our note", "Your verdict", "Correct karmakatva", "Your note"],
          [[r["code"], both(r["aupadeshika"], strict=False), r["gana"], both(r["artha"]), r["karmakatva"],
            slp1_note(r["note"]), "", "", ""] for r in roots],
          inputs={6, 7, 8}, widths=[10, 22, 12, 26, 16, 44, 14, 18, 44])
    for r, row in enumerate(roots, 2):
        if row["code"] in LOOK_CLOSELY:
            for c in range(1, 7):
                ws.cell(r, c).fill = FLAG_FILL
    dropdown(ws, verdicts, f"G2:G{len(roots) + 1}")
    dropdown(ws, ["sakarmaka", "akarmaka"], f"H2:H{len(roots) + 1}")

    ws = wb.create_sheet("Stems")
    table(ws, 1, ["Stem", "Draft genders", "Draft kind", "Our note", "Your verdict", "Correct genders",
                  "Correct kind", "Your note"],
          [[both(s["stem"]), ", ".join(LINGA_NAMES[g] for g in s["lingas"].split(",")), s["kind"],
            slp1_note(s["note"]), "", "", "", ""] for s in stems],
          inputs={4, 5, 6, 7}, widths=[18, 24, 12, 40, 14, 24, 14, 44])
    dropdown(ws, verdicts, f"E2:E{len(stems) + 1}")
    dropdown(ws, ["puṃ", "strī", "napuṃsaka", "puṃ, napuṃsaka", "napuṃsaka, puṃ", "puṃ, strī",
                  "puṃ, strī, napuṃsaka"], f"F2:F{len(stems) + 1}", strict=False)
    dropdown(ws, ["basic", "nyap"], f"G2:G{len(stems) + 1}")

    ws = wb.create_sheet("Simplifications")
    table(ws, 1, ["No.", "Known simplification", "Priority (1 = lift first)", "Note"],
          [[k, s, "", ""] for k, s in enumerate(simplifications, 1)], inputs={2, 3}, widths=[6, 80, 14, 50])
    dropdown(ws, [str(k) for k in range(1, len(simplifications) + 1)], f"C2:C{len(simplifications) + 1}")

    for ws in wb.worksheets[1:]:
        ws.row_dimensions[1].height = 32
        protect(ws)
    wb.save(args.output)
    print(f"Built {args.output} ({len(checks)} checks, {len(cases)} case rows, {len(roots)} roots, {len(stems)} stems)")


def slp1_note(note):
    """Our table notes mix English with a few SLP1 words; show them as written, with the known ones in IAST."""
    for slp1, shown in (("Atmanepada", "ātmanepada"), ("ubhayapada", "ubhayapada"), ("aDi/upa/anu/AN", "adhi/upa/anu/āṅ"),
                        ("aDi", "adhi"), ("caturthI", "caturthī"), ("aSvA", "aśvā"), ("purusha", "puruṣa")):
        note = note.replace(slp1, shown)
    return note


def parse_lingas(typed):
    out = []
    for token in typed.replace(";", ",").replace("/", ",").split(","):
        key = token.strip().lower().rstrip(".")
        if not key:
            continue
        if key not in LINGA_INPUT:
            raise ValueError(f"gender '{token.strip()}' is not understood")
        if LINGA_INPUT[key] not in out:
            out.append(LINGA_INPUT[key])
    return ",".join(out)


def merged_note(ours, theirs, reviewer):
    return "; ".join(part for part in (ours, f"review ({reviewer}): {theirs}" if theirs else "") if part).replace("\t", " ").replace("\n", " ")


def write_tsv(path, header, rows):
    lines = ["\t".join(header)] + ["\t".join(row[h] for h in header).rstrip("\t") for row in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def import_rlcd(args):
    wb = load_workbook(args.workbook, data_only=True)
    reviewer, date = signature(wb["Start"], args)
    errors = []
    if not reviewer:
        errors.append("Start: the reviewer's name is empty")
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        errors.append("Start: the review date must be a date like 2026-11-02")

    def verdict(where, row, changed):
        choice, note = row["Your verdict"], row.get("Your note", row.get("Note", ""))
        if choice not in VERDICTS:
            errors.append(f"{where}: no verdict")
        elif choice == "Agreed" and changed:
            errors.append(f"{where}: marked Agreed but a correction is given")
        elif choice == "Corrected" and not changed and not note:
            errors.append(f"{where}: marked Corrected but no correction or note is given")
        elif choice == "Rejected" and not note:
            errors.append(f"{where}: marked Rejected without a note")
        return VERDICTS.get(choice, "draft_unreviewed")

    root_header, roots = read_tsv(ROOTS)
    answers = {r["Code"]: r for r in sheet_rows(wb["Roots"])}
    for row in roots:
        answer = answers.get(row["code"])
        if answer is None:
            errors.append(f"Roots {row['code']}: the row is missing from the workbook")
            continue
        new = answer["Correct karmakatva"]
        changed = bool(new) and new != row["karmakatva"]
        row["status"] = verdict(f"Roots {row['code']}", answer, changed)
        if changed and answer["Your verdict"] == "Corrected":
            row["karmakatva"] = new
        row["note"] = merged_note(row["note"], answer["Your note"], reviewer)

    stem_header, stems = read_tsv(STEMS)
    answers = {r["Stem"].split("\n")[0]: r for r in sheet_rows(wb["Stems"])}
    for row in stems:
        where = f"Stems {row['stem']}"
        answer = answers.get(slp1_to_iast(row["stem"]))
        if answer is None:
            errors.append(f"{where}: the row is missing from the workbook")
            continue
        try:
            lingas = parse_lingas(answer["Correct genders"])
        except ValueError as error:
            errors.append(f"{where}: {error}")
            lingas = ""
        kind = answer["Correct kind"]
        changed = (bool(lingas) and lingas != row["lingas"]) or (bool(kind) and kind != row["kind"])
        row["status"] = verdict(where, answer, changed)
        if answer["Your verdict"] == "Corrected":
            row["lingas"], row["kind"] = lingas or row["lingas"], kind or row["kind"]
        row["note"] = merged_note(row["note"], answer["Your note"], reviewer)

    notes = [f"# RLCD grammarian review (issue #78)\n\nReviewer: {reviewer}. Date: {date}. "
             f"Transcribed from `{args.workbook.name}` by `scripts/review_workbook.py import-rlcd`.\n"]
    for sheet, key, extra in (("Checks", "Code", "Correct rule or basis"), ("Cases", "Role", "Correction")):
        notes.append(f"\n## {sheet}\n\n| {key} | Verdict | Correction | Note |\n| --- | --- | --- | --- |")
        for row in sheet_rows(wb[sheet]):
            verdict(f"{sheet} {row[key]}", row, bool(row[extra]))
            notes.append(f"| {row[key]} | {row['Your verdict']} | {row[extra]} | {row['Note']} |".replace("\n", " "))
    notes.append("\n## Simplifications\n\n| No. | Simplification | Priority | Note |\n| --- | --- | --- | --- |")
    for row in sheet_rows(wb["Simplifications"]):
        if not row["Priority (1 = lift first)"]:
            errors.append(f"Simplifications {row['No.']}: no priority")
        notes.append(f"| {row['No.']} | {row['Known simplification']} | {row['Priority (1 = lift first)']} | {row['Note']} |")

    for problem in errors:
        print(problem)
    if errors:
        raise SystemExit(f"{args.workbook}: {len(errors)} problems; nothing was written")
    if args.dry_run:
        print("The workbook is complete. Dry run: nothing was written.")
        return
    write_tsv(ROOTS, root_header, roots)
    write_tsv(STEMS, stem_header, stems)
    args.notes.write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(f"Updated {ROOTS.relative_to(ROOT)} and {STEMS.relative_to(ROOT)}; wrote {args.notes}")
    print("The provisional acceptance in data/rlcd/provisional_acceptance.json has lapsed: the tables changed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build-silver")
    b.add_argument("items", type=Path)
    b.add_argument("--output", type=Path, required=True)
    b.add_argument("--ids", type=Path, help="JSON list of item IDs to include")
    b.add_argument("--title", default="Silver sample: checking proposed splits")
    b.set_defaults(run=build_silver)
    i = sub.add_parser("import-silver")
    i.add_argument("items", type=Path)
    i.add_argument("workbook", type=Path)
    i.add_argument("--output", type=Path, required=True)
    i.add_argument("--ids", type=Path)
    i.set_defaults(run=import_silver)
    r = sub.add_parser("build-rlcd")
    r.add_argument("--output", type=Path, required=True)
    r.set_defaults(run=build_rlcd)
    j = sub.add_parser("import-rlcd")
    j.add_argument("workbook", type=Path)
    j.add_argument("--notes", type=Path, default=ROOT / "data/reviews/rlcd_grammarian_review.md")
    j.add_argument("--dry-run", action="store_true", help="check the workbook without writing anything")
    j.set_defaults(run=import_rlcd)
    for p in (i, j):
        p.add_argument("--reviewer", help="overrides the name typed in the workbook")
        p.add_argument("--date", help="overrides the date typed in the workbook (2026-11-02)")
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
