from core.studentData import Lecture
from docx import Document
from core.utils import normalize_subject_name
import os
import tempfile

class parseTemplate():
    def __init__(self, file_bytes):
        # Cream un fisier temporar pentru template
        self._temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.docx')
        self._temp_file.write(file_bytes)
        self._temp_file.close()
        self._fileName = self._temp_file.name

        self._listOfLecture = []
        self._numberOfYears = 0
        self.readListOfLectures()

    def __del__(self):
        # Stergem fisierul temporar la finalizare
        try:
            if hasattr(self, '_fileName') and os.path.exists(self._fileName):
                os.unlink(self._fileName)
        except:
            pass

    def getListOfLectures(self):
        return self._listOfLecture

    def readListOfLectures(self):
        try:
            temp = Document(self._fileName)
            tables = temp.tables

            print(f"[DEBUG] Template are {len(tables)} tabele")

            # luam toate tabelele care contin materiile (excludem ultimele 2 care sunt pentru rezumat/recontractari)
            if len(tables) >= 2:
                for i in range(len(tables) - 2):
                    self._numberOfYears += 1
                    print(f"[DEBUG] Procesam tabela {i+1} (Anul {i+1})")

                    for row_idx, row in enumerate(tables[i].rows):
                        try:
                            toSkip = False
                            for cell in row.cells:
                                if any(phrase in cell.text for phrase in ["Disciplina", "Nr.", "Crt"]):
                                    toSkip = True
                                    break
                            if toSkip:
                                continue

                            if len(row.cells) < 11:
                                continue

                            lectureName = row.cells[6].text.strip()
                            if lectureName and len(lectureName) > 3:
                                l = Lecture(
                                    lectureName,
                                    i + 1,  # anul
                                    "-",    
                                    row.cells[7].text.strip() if len(row.cells) > 7 else "0",  
                                    row.cells[8].text.strip() if len(row.cells) > 8 else "0",  
                                    "-",    
                                    row.cells[10].text.strip() if len(row.cells) > 10 else "0", 
                                )
                                self._listOfLecture.append(l)
                                print(f"[DEBUG] Adaugat: {lectureName}")

                        except Exception as e:
                            print(f"[WARNING] Eroare la procesarea randului {row_idx}: {e}")
                            continue

        except Exception as e:
            print(f"[ERROR] Eroare la citirea template-ului: {e}")
            raise

        print(f"[INFO] Total materii gasite in template: {len(self._listOfLecture)}")

    def printTableNotEquivalent(self, doc, notEquivalent):
        """Adauga tabel cu materiile neechivalate"""
        if not notEquivalent:
            return

        table = doc.add_table(1, 7)
        headers = ["Disciplina", "ORE CURS", "ORE L/P/S", "Nota", "Credite", "Anul", "Semestrul"]
        row = table.rows[0]
        for idx, h in enumerate(headers):
            row.cells[idx].text = h
            for paragraph in row.cells[idx].paragraphs:
                for run in paragraph.runs:
                    run.bold = True

        for l in notEquivalent:
            row = table.add_row()
            cells = row.cells
            cells[0].text = str(l._name)
            cells[1].text = str(l._nrHLec) if l._nrHLec != 'nan' else "0"
            cells[2].text = str(l._nrHPrac) if l._nrHPrac != 'nan' else "0"
            cells[3].text = str(l._grade)
            cells[4].text = str(l._credit) if l._credit != 'nan' else "0"
            cells[5].text = str(l._year)
            cells[6].text = str(l._sem)

    def printTableForAYearAndGetCredits(self, table, equivalent):
        """Completeaza tabela pentru un an cu echivalentele gasite"""
        countNr = 0
        credit = 0

        print(f"[DEBUG] Procesam tabela cu {len(table.rows)} randuri")

        for row_idx, row in enumerate(table.rows):
            try:
                if len(row.cells) < 11:
                    continue

                # Salteaza header-ul
                if any(phrase in row.cells[0].text for phrase in ["Nr.", "Disciplina"]):
                    continue

                lectureName = row.cells[6].text.strip()
                if not lectureName or len(lectureName) <= 3:
                    continue

                print(f"[DEBUG] Caut echivalent pentru: '{lectureName}'")

                # Gaseste echivalentul pentru aceasta materie din template
                equiFound = None
                for equi in equivalent:
                    template_subject = equi[1]
                    if normalize_subject_name(template_subject._name) == normalize_subject_name(lectureName):
                        equiFound = equi
                        break

                if not equiFound:
                    print(f"[DEBUG] Nu s-a gasit echivalent pentru: '{lectureName}'")
                    continue

                student_lecture = equiFound[0]
                template_lecture = equiFound[1]

                # Daca student_lecture e gol, atunci e recontractare
                if not student_lecture._name:
                    print(f"[DEBUG] '{lectureName}' -> RECONTRACTARE")
                    continue

                countNr += 1
                cells = row.cells

                # Numarul de ordine
                cells[0].text = str(countNr)

                # Partea stanga - datele studentului (coloanele 1-5)
                cells[1].text = str(student_lecture._name)
                cells[2].text = str(student_lecture._nrHLec) if str(student_lecture._nrHLec) != 'nan' else "0"
                cells[3].text = str(student_lecture._nrHPrac) if str(student_lecture._nrHPrac) != 'nan' else "0"
                cells[4].text = str(student_lecture._grade)
                cells[5].text = str(student_lecture._credit) if str(student_lecture._credit) != 'nan' else "0"

                # Partea dreapta - datele template-ului (coloanele 6-10)
                cells[6].text = str(template_lecture._name)
                cells[7].text = str(template_lecture._nrHLec) if str(template_lecture._nrHLec) != 'nan' else "0"
                cells[8].text = str(template_lecture._nrHPrac) if str(template_lecture._nrHPrac) != 'nan' else "0"
                cells[9].text = str(student_lecture._grade)  # Nota echivalenta = nota studentului
                cells[10].text = str(template_lecture._credit) if str(template_lecture._credit) != 'nan' else "0"

                # Adauga la totalul de credite
                try:
                    if str(template_lecture._credit).replace('.', '').replace(',', '').isdigit():
                        credit += float(str(template_lecture._credit).replace(',', '.'))
                except (ValueError, AttributeError):
                    pass

                print(f"[DEBUG] Echivalat: '{student_lecture._name}' -> '{template_lecture._name}' (nota: {student_lecture._grade}, credite: {template_lecture._credit})")

            except Exception as e:
                print(f"[WARNING] Eroare la procesarea randului {row_idx} din tabel: {e}")
                continue

        print(f"[DEBUG] Total credite calculate pentru acest an: {credit}")
        return int(credit)

    def writeDocument(self, student, equivalent, notEquivalent):
        """Genereaza documentul final"""
        try:
            doc = Document(self._fileName)
            creditList = []

            print(f"[DEBUG] Documentul are {len(doc.tables)} tabele")
            print(f"[DEBUG] Numarul de ani: {self._numberOfYears}")

            # Procesam tabelele pentru fiecare an
            tables_processed = 0
            for table_idx, table in enumerate(doc.tables):
                if tables_processed >= self._numberOfYears:
                    break
                
                print(f"[DEBUG] Procesam tabela {table_idx + 1} pentru anul {tables_processed + 1}")
                credit = self.printTableForAYearAndGetCredits(table, equivalent)
                creditList.append(credit)
                tables_processed += 1
                print(f"[INFO] Anul {tables_processed}: {credit} credite echivalate")

            # Tabelul de recontractari (penultima tabela)
            if len(doc.tables) >= 2:
                recontract_table = doc.tables[-2]
                recontract_credits = 0
                countNr = 1

                print(f"[DEBUG] Procesam tabelul de recontractari")

                for eq in equivalent:
                    student_subject = eq[0]
                    template_subject = eq[1]
                    
                    # Daca materia studentului e goala, e recontractare
                    if student_subject._name == "":
                        try:
                            row = recontract_table.add_row()
                            cells = row.cells
                            
                            if len(cells) >= 6:
                                cells[0].text = str(countNr)
                                cells[1].text = str(template_subject._name)
                                cells[2].text = str(template_subject._year)
                                cells[3].text = str(template_subject._sem) if template_subject._sem != "-" else "I"
                                cells[4].text = str(template_subject._credit) if str(template_subject._credit) != 'nan' else "0"
                                cells[5].text = "RECONTRACTARE"
                                countNr += 1

                                try:
                                    if str(template_subject._credit).replace('.', '').replace(',', '').isdigit():
                                        recontract_credits += float(str(template_subject._credit).replace(',', '.'))
                                except (ValueError, AttributeError):
                                    pass

                        except Exception as e:
                            print(f"[WARNING] Eroare la adaugarea recontractarii: {e}")

                creditList.append(int(recontract_credits))
                print(f"[INFO] Recontractari: {recontract_credits} credite")

            # Adaugam materiile promovate dar neechivalate
            if notEquivalent:
                doc.add_paragraph().text = "Materii promovate dar neechivalate:"
                self.printTableNotEquivalent(doc, notEquivalent)

            # Actualizam textul din document
            self.updateDocumentText(doc, student, creditList)

            # Salvam documentul
            os.makedirs("uploaded", exist_ok=True)
            safe_name = "".join(c for c in student._name if c.isalnum() or c.isspace()).strip()
            safe_name = safe_name.split()[0] if safe_name else "student"
            output_name = f"{safe_name}.docx"
            output_path = os.path.join("uploaded", output_name)

            doc.save(output_path)
            print(f"[INFO] Document salvat la: {output_path}")
            return output_name

        except Exception as e:
            print(f"[ERROR] Eroare la generarea documentului: {e}")
            import traceback
            traceback.print_exc()
            raise

    def updateDocumentText(self, doc, student, creditList):
        """Actualizeaza textul din document cu datele studentului"""
        year_counter = 0
        credit_counter = 0

        for par in doc.paragraphs:
            text = par.text
            
            try:
                if "Student/ă:" in text or "Studenta:" in text or "Studentul:" in text:
                    par.text = f"Student/ă: {student._name}"
                elif "Programul de la care provine:" in text:
                    par.text = f"Programul de la care provine: {student._profile}"
                elif "Numărul matricol vechi:" in text or "Numarul matricol vechi:" in text:
                    par.text = f"Numărul matricol vechi: {student._nr}"
                elif "Total credite ECTS echivalate:" in text:
                    if credit_counter < len(creditList) - 1:  # Exclude ultimele credite de recontractare
                        credit_value = creditList[credit_counter]
                        par.text = f"Total credite ECTS echivalate: {credit_value}"
                        credit_counter += 1
                elif "Nr. total de credite care urmează a fi obținute" in text or "Nr. total de credite care urmeaza a fi obtinute" in text:
                    recontract_credits = creditList[-1] if creditList else 0
                    par.text = f"Nr. total de credite care urmează a fi obținute: {recontract_credits}"

            except Exception as e:
                print(f"[WARNING] Eroare la actualizarea paragrafului: {e}")
                continue