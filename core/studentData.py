import re
import xlrd
from core.utils import normalize_subject_name

# --- lista lecturesID (preluata din ce ai trimis) ---
lecturesID = [("Limba","lang1"),
              ("English Language  1", "lang1"),
              ("Limba străină 1", "lang1"),
              ("Limbă străină I", "lang1"),
              ("Limbă engleză 1", "lang1"),
              (" Limbă engleză   1", "lang1"),
              ("Limba engleză 1", "lang1"),
              ("Limbă engleză  1", "lang1"),
              ("Foreign Language I", "lang1"),
              ("English Language I", "lang1"),
              ("Limba engleză I", "lang1"),
              ("Limba engleză. ", "lang1"),
              ("Limbă germană 1", "lang1"),
              ("Limba străină 2", "lang2"),
              ("Limbă străină II", "lang2"),
              ("Limbă engleză 2", "lang2"),
              ("Limba  engleză 2", "lang2"),
              ("English Language 2", "lang2"),
              ("Foreign Language II", "lang2"),
              ("English Language II", "lang2"),
              ("Limba engleză II", "lang2"),
              ("Limba engleză   2", "lang2"),
              ("Limba engleză 2", "lang2"),
              ("Limbă germană 2", "lang2"),
              ("Limba străină 3", "lang3"),
              ("Limba straina 3", "lang3"),
              ("Limbă străină III", "lang3"),
              ("Limba străină III", "lang3"),
              ("Limbă engleză 3", "lang3"),
              ("Limba engleză 3", "lang3"),
              ("Limba engleză  3", "lang3"),
              ("Limba  engleză 3", "lang3"),
              ("English   Language  3", "lang3"),
              ("Foreign Language III", "lang3"),
              ("Limba engleză III", "lang3"),
              ("Limba germană 3", "lang3"),
              ("Limba străină 4", "lang4"),
              ("Limba straina 4", "lang4"),
              ("Limbă străină IV", "lang4"),
              ("Limbă engleză 4", "lang4"),
              (" Limba engleză 4", "lang4"),
              ("Limba engleză 4", "lang4"),
              ("English Language  4", "lang4"),
              ("Foreign Language IV", "lang4"),
              ("Limba engleză IV", "lang4"),
              ("Limba germană  4", "lang4"),
              # ... (restul listei tale rămâne neschimbat)
              ]

class Lecture:
    """
    Reprezintă o materie. 
    - _name = numele afișat (curățat de sufixe '- Echivalata' dar păstrat cu diacritice/capitalizare)
    - _norm = versiunea normalizată (folosită pentru matching intern)
    """
    def __init__(self, name, year, sem, nrHLec, nrHPrac, grade, credit):
        raw = "" if name is None else str(name)
        # scoatem sufixul "- Echivalata" daca exista (nu vrem sa scriem asta in doc final)
        clean = re.sub(r'\s*-\s*[Ee]chivalata.*$', '', raw).strip()
        self._raw_name = raw
        self._name = clean
        self._norm = normalize_subject_name(clean)
        self._year = year
        self._sem = sem
        self._nrHLec = str(nrHLec)
        self._nrHPrac = str(nrHPrac)
        self._grade = str(grade)
        self._credit = str(credit)
        self._id = ""

class StudentData:
    def __init__(self):
        self._name = ""
        self._nr = ""
        self._profile = ""
        self._dirr = ""
        self._years = []
        self._year = 0
        self._listLecture = []

def parseFromXls(dirr, fileName):
    """Parcurge foaia matricola (.xls) si returneaza un StudentData robust."""
    s = StudentData()
    s._dirr = dirr

    path = dirr + "/" + fileName
    workbook = xlrd.open_workbook(path)
    sheet = workbook.sheet_by_index(0)
    nCol = sheet.ncols
    nRow = sheet.nrows
    year = 0
    i = 0

    # Indici default (se pot ajusta manual daca un format e diferit)
    idxName = 3
    idxHLec = 7
    idxHPrac = 8
    idxGrade = 11
    idxCredit = 14
    idxSem = 18

    while i < nRow:
        startRow = i

        # Nume student (incercam sa gasim linia cu "Notele obtinute...")
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "CNP" in text or "CNP:" in text:
                # incercam extragerea intr-un mod robust:
                # cautam sirul "Notele obtinute" si luam ceva dupa el, altfel luam textul curent
                if "Notele" in text:
                    try:
                        # fallback la o extragere simpla (poate fi ajustata in functie de foaie)
                        s._name = text
                    except:
                        s._name = text
                else:
                    # alte fisiere pun numele in alta coloana/format; punem tot textul
                    if not s._name:
                        s._name = text

        # Nr matricol
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "Extras din Registrul matricol" in text:
                strIndex = text.find("nr. matric")
                if strIndex != -1:
                    strIndex = text.find(":", strIndex) + 2
                    s._nr = text[strIndex:text.find("\n", strIndex)]
                continue

        # Program studii
        for j in range(nCol):
            text = str(sheet.cell_value(i, j))
            if "Programul de studii" in text:
                strIndex = text.find(":") + 2
                s._profile = text[strIndex:text.find("\n", strIndex)]
                continue

        # Cauta inceput sectiune discipline
        for j in range(nCol):
            if "Disciplina de" in str(sheet.cell_value(i, j)) or "Disciplina de învăţământ" in str(sheet.cell_value(i, j)):
                previous = max(0, startRow - 1)
                for jj in range(nCol):
                    text = str(sheet.cell_value(previous, jj))
                    if "Anul" in text:
                        s._years.append(text)
                startRow = i + 1
                break

        if startRow == i + 1:
            i += 2
            year += 1
            while i < nRow and "PROMOVAT" not in str(sheet.cell_value(i, 2)):
                # extragem valori
                try:
                    name = sheet.cell_value(i, idxName)
                except IndexError:
                    name = ""
                try:
                    sem = sheet.cell_value(i, idxSem)
                except IndexError:
                    sem = "-"
                try:
                    grade_raw = str(sheet.cell_value(i, idxGrade)).strip()
                except IndexError:
                    grade_raw = "-"

                # Normalizam grade: "P" sau numeric >=5 sunt trecatoare
                if (grade_raw.upper() == "P") or (grade_raw.replace('.', '').replace(',', '').isdigit() and float(grade_raw) >= 5):
                    grade = grade_raw
                else:
                    grade = "-"

                nrHLec = sheet.cell_value(i, idxHLec) if idxHLec < nCol else "0"
                nrHPrac = sheet.cell_value(i, idxHPrac) if idxHPrac < nCol else "0"
                credit = sheet.cell_value(i, idxCredit) if idxCredit < nCol else "0"

                # cream obiectul Lecture (Lecture va curata sufixul "- Echivalata")
                l = Lecture(name, year, sem, nrHLec, nrHPrac, grade, credit)
                s._listLecture.append(l)

                i += 1
                if i >= nRow:
                    break
        i += 1

    s._year = year
    return s
