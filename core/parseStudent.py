import re
import os
import unicodedata
import pandas as pd
import xlrd

from core.studentData import Lecture, StudentData


def _norm(s: str) -> str:
    """lower, fara diacritice, spatii compacte."""
    if s is None:
        return ""
    s = str(s)
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _looks_empty_row(vals) -> bool:
    return all((_norm(v) == "" or _norm(v) in {"-", "—"}) for v in vals)


def _find_header_row(df: pd.DataFrame) -> int | None:
    """
    Cauta randul unde apar capetele de tabel. Consideram ca headerul
    contine cel putin 'disciplina' SI ( 'credite' sau 'ects' sau 'nota' ).
    Intoarce indexul randului sau None.
    """
    for i in range(len(df)):
        row = [_norm(x) for x in df.iloc[i].tolist()]
        row_join = " | ".join(row)
        if "disciplina" in row_join and ("credite" in row_join or "ects" in row_join or "nota" in row_join):
            return i
    return None


def _map_columns(header_vals: list[str]) -> dict:
    """
    Mapeaza coloanele dupa sinonime. Intoarce dict cu chei:
    name, grade, credit, sem, lec, prac  (unele pot lipsi)
    """
    synonyms = {
        "name": ["disciplina", "denumirea disciplinei", "denumirea", "disciplina/activitatea", "disciplina activitatea"],
        "grade": ["nota", "nota finala", "media", "calificativ", "final"],
        "credit": ["credite", "ects", "puncte credit"],
        "sem": ["sem", "semestru", "semestrul"],
        "lec": ["curs", "ore curs"],
        "prac": ["l/p/s", "lp", "laborator", "seminar", "aplicatii", "ore aplicatii", "ore l/p/s", "practic"]
    }

    colmap = {}
    for j, raw in enumerate(header_vals):
        cell = _norm(raw)
        for key, keysyn in synonyms.items():
            if any(k in cell for k in keysyn):
                # nu suprascrie deja setat (ia prima potrivire mai buna)
                if key not in colmap:
                    colmap[key] = j
    return colmap


def _extract_meta(df: pd.DataFrame) -> dict:
    """
    Extrage nume, nr matricol si profil din textul foii.
    Foloseste mai multe pattern-uri si normalizeaza.
    """
    meta = {"name": "", "nr": "", "profile": "", "years_labels": []}

    all_lines = []
    for i in range(len(df)):
        row = [str(x) for x in df.iloc[i].tolist()]
        all_lines.append(" ".join(row))

        # capteaza etichete de ani (ex: "Anul I", "Anul II")
        row_join_norm = _norm(" ".join(row))
        m = re.findall(r"anul\s*[ivx1]+", row_join_norm)
        for tag in m:
            if tag not in meta["years_labels"]:
                meta["years_labels"].append(tag)

    big = "\n".join(all_lines)
    big_norm = _norm(big)

    # Nume intre "student" si "cnp"
    m = re.search(r"(student[aă]?:?\s*)(.+?)(\s*cnp)", big_norm)
    if m:
        raw_name = m.group(2).strip()
        # reface capitalizarea minimal (first upper)
        meta["name"] = " ".join([w.capitalize() for w in raw_name.split() if w])

    # Alternativa: "Notele obtinute de student ..."
    if not meta["name"]:
        m2 = re.search(r"notele\s+obtinu?te\s+de\s+student[aă]?\s+(.+?)\s*cnp", big_norm)
        if m2:
            raw_name = m2.group(1).strip()
            meta["name"] = " ".join([w.capitalize() for w in raw_name.split() if w])

    # Nr matricol: cauta "nr. matric" sau "numarul matricol"
    m = re.search(r"(nr\.?\s*matric[^:]*:\s*)([a-z0-9\-\/\\]+)", big_norm)
    if m:
        meta["nr"] = m.group(2).upper()

    # Programul de studii
    m = re.search(r"(programul\s+de\s+studii[^:]*:\s*)(.+?)(\n|$)", big_norm)
    if m:
        profile = m.group(2).strip()
        meta["profile"] = profile

    return meta


def parseFromPdf(fileName):
    # momentan ignoram PDF-urile
    return StudentData()


def parseFromXls(dirr, fileName):
    s = StudentData()
    s._dirr = dirr
    s._listLecture = []
    s._years = []

    workbook = xlrd.open_workbook(dirr + "/" + fileName)
    sheet = workbook.sheet_by_index(0)
    nCol = sheet.ncols
    nRow = sheet.nrows
    year = 0
    i = 0

    idxName = 3
    idxHLec = 7
    idxHPrac = 8
    idxGrade = 11
    idxCredit = 14
    idxSem = 18

    while i < nRow:
        startRow = i
        # nume student
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "CNP" in text:
                s._name = text[text.find("Notele ob") + 43:text.find("CNP") - 1]

        # nr matricol
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "Extras din Registrul matricol" in text:
                strIndex = text.find("nr. matric")
                strIndex = text.find(":", strIndex) + 2
                s._nr = text[strIndex:text.find("\n", strIndex)]

        # program studii
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "Programul de studii" in text:
                strIndex = text.find(":") + 2
                s._profile = text[strIndex:text.find("\n", strIndex)]

        # detectam anul
        for j in range(nCol):
            if ("Disciplina de" in str(sheet.cell_value(i, j))):
                previous = startRow - 1
                for j in range(nCol):
                    text = str(sheet.cell_value(previous, j))
                    if "Anul" in text:
                        s._years.append(text)
                startRow = i + 1
                break

        if (startRow == i + 1):
            i = i + 2
            year = year + 1
            while (i < nRow and "PROMOVAT" not in str(sheet.cell_value(i, 2))):
                name = sheet.cell_value(i, idxName)
                sem = sheet.cell_value(i, idxSem)
                grade = str(sheet.cell_value(i, idxGrade))
                if (not grade.isnumeric()) or (int(grade) < 5):
                    grade = "-"
                nrHLec = sheet.cell_value(i, idxHLec)
                nrHPrac = sheet.cell_value(i, idxHPrac)
                credit = sheet.cell_value(i, idxCredit)
                l = Lecture(name, year, sem, nrHLec, nrHPrac, grade, credit)
                s._listLecture.append(l)

                i = i + 1
                if i == nRow:
                    break

        i = i + 1
    s._year = year
    return s

 