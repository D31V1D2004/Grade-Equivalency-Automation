import os
import re
from flask import Flask, render_template, request, send_file
from models import Session, Template
from core.studentData import parseFromXls, lecturesID
from core.parseTemplate import parseTemplate
from core.utils import normalize_subject_name, calculate_similarity, apply_synonyms



app = Flask(__name__)
UPLOAD_FOLDER = 'uploaded'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def _parse_credit_value(val):
    try:
        s = str(val).replace(',', '.').strip()
        if s.lower() in ("", "nan"):
            return None
        return float(s)
    except:
        return None

def create_equivalency_pairs(student, template_lectures):
    """Versiune imbunatatita: foloseste match exact normalizat, match prin lecturesID,
       apoi scor de similaritate + bonus credite."""
    equivalent = []
    used_student_subjects = set()

    print(f"[DEBUG] Student are {len(student._listLecture)} materii")
    print(f"[DEBUG] Template are {len(template_lectures)} materii")

    # precompute maps pentru student
    student_by_norm = {}
    student_by_id = {}
    for idx, ssub in enumerate(student._listLecture):
        # folosim atributul _norm (definit in Lecture)
        norm = getattr(ssub, "_norm", normalize_subject_name(ssub._name))
        student_by_norm.setdefault(norm, []).append((idx, ssub))
        sid = get_lecture_id(ssub._name)
        if sid:
            student_by_id.setdefault(sid, []).append((idx, ssub))

    for template_subject in template_lectures:
        best_student_match = None
        best_score = 0.0
        best_student_idx = -1

        template_norm = apply_synonyms(template_subject._name)
        template_id = get_lecture_id(template_subject._name)
        template_credit = _parse_credit_value(template_subject._credit)

        # 1) match exact normalizat (prioritate)
        candidates = student_by_norm.get(template_norm, [])
        for idx, cand in candidates:
            if idx in used_student_subjects:
                continue
            if not is_passing_grade(cand._grade):
                continue
            best_student_match = cand
            best_score = 1.0
            best_student_idx = idx
            print(f"[DEBUG] Matched exact norm: '{cand._name}' == '{template_subject._name}'")
            break

        # 2) match prin lecturesID (daca nu gasit pana acum)
        if not best_student_match and template_id and template_id in student_by_id:
            for idx, cand in student_by_id[template_id]:
                if idx in used_student_subjects:
                    continue
                if not is_passing_grade(cand._grade):
                    continue
                best_student_match = cand
                best_score = 1.0
                best_student_idx = idx
                print(f"[DEBUG] Matched by ID '{template_id}': '{cand._name}' -> '{template_subject._name}'")
                break

        # 3) daca inca nimic, calculam scoruri prin similaritate
        if not best_student_match:
            for i, ssub in enumerate(student._listLecture):
                if i in used_student_subjects:
                    continue
                if not is_passing_grade(ssub._grade):
                    continue

                score = calculate_similarity(ssub._norm if hasattr(ssub, "_norm") else ssub._name, template_subject._name)

                # bonus daca creditele coincid numeric
                s_credit = _parse_credit_value(ssub._credit)
                if s_credit is not None and template_credit is not None and abs(s_credit - template_credit) < 0.01:
                    score += 0.12

                # mic bonus daca numele contine exact un cuvant-cheie important
                if score > best_score:
                    best_score = score
                    best_student_match = ssub
                    best_student_idx = i
                print(f"[DEBUG] Compare: '{ssub._name}' vs '{template_subject._name}' => score {score:.3f}")

        # 4) decizie: praguri prag1/prag2
        accepted = False
        reason = ""
        if best_student_match:
            if best_score >= 0.55:
                accepted = True
                reason = "score>=0.55"
            elif best_score >= 0.40 and template_credit is not None:
                # daca scor decent si credite coincid, acceptam
                s_credit = _parse_credit_value(best_student_match._credit)
                if s_credit is not None and abs(s_credit - template_credit) < 0.01:
                    accepted = True
                    reason = "score>=0.40 + credits match"
            elif best_score == 1.0:
                accepted = True
                reason = "exact match"

        if accepted:
            equivalent.append([best_student_match, template_subject])
            used_student_subjects.add(best_student_idx)
            print(f"[DEBUG] Echivalenta ACCEPTATA ({reason}): '{best_student_match._name}' <-> '{template_subject._name}' (score: {best_score:.2f}, nota: {best_student_match._grade}, credite stud: {best_student_match._credit}, credite templ: {template_subject._credit})")
        else:
            from core.studentData import Lecture
            empty_lecture = Lecture("", "", "", "", "", "", "")
            equivalent.append([empty_lecture, template_subject])
            print(f"[DEBUG] Neechivalata: '{template_subject._name}' -> RECONTRACTARE (best_score={best_score:.2f})")

    return equivalent



def get_lecture_id(lecture_name):
    """Gaseste ID-ul unei materii din lecturesID"""
    normalized_name = normalize_subject_name(lecture_name)
    for name, lecture_id in lecturesID:
        if normalize_subject_name(name) == normalized_name:
            return lecture_id
    return None

def get_non_equivalent_subjects(student, equivalent):
    """Returneaza materiile studentului care nu au fost echivalate"""
    non_equivalent = []
    
    # Colectam toate materiile studentului care au fost echivalate
    equivalated_student_subjects = set()
    for eq in equivalent:
        if eq[0]._name:  # Nu e materia goala
            equivalated_student_subjects.add(eq[0]._name)
    
    # Gasim materiile studentului care nu au fost echivalate
    for student_subject in student._listLecture:
        if (student_subject._name not in equivalated_student_subjects and 
            is_passing_grade(student_subject._grade)):
            # Curata numele de sufixe ca "- Echivalata"
            clean_name = re.sub(r'\s*-\s*[Ee]chivalata.*$', '', student_subject._name).strip()
            student_subject._name = clean_name
            non_equivalent.append(student_subject)
            print(f"[DEBUG] Materie promovata dar neechivalata: '{clean_name}' - nota: {student_subject._grade}")
    
    return non_equivalent

def is_passing_grade(grade):
    """Verifica daca nota e trecatoare"""
    if not grade or grade == "-":
        return False
    if grade == "P":  # Promovat
        return True
    grade_str = str(grade).replace('.', '')
    if grade_str.isdigit():
        return float(grade) >= 5
    return False

@app.route("/", methods=["GET", "POST"])
def index():
    generated_file = None
    error_message = None

    if request.method == "POST":
        try:
            file = request.files["foaie"]
            if not file or not (file.filename.endswith(".xls") or file.filename.endswith(".xlsx")):
                error_message = "[EROARE] Te rog sa incarci un fisier .xls sau .xlsx valid"
                return render_template("index.html", generated_file=False, error_message=error_message)

            # Salvam fisierul incarcat
            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            # 1. Extragem template-ul din DB
            session = Session()
            template = session.query(Template).filter_by(nume="Reinmatriculare").first()
            session.close()

            if not template:
                error_message = "[EROARE] Template 'Reinmatriculare' nu exista in DB"
                return render_template("index.html", generated_file=False, error_message=error_message)

            # 2. Citim studentul din fisierul XLS
            print(f"[INFO] Parsez fisierul studentului: {file.filename}")
            student = parseFromXls(UPLOAD_FOLDER, file.filename)
            
            if not student._name:
                error_message = "[EROARE] Nu s-au putut extrage datele studentului din fisier"
                return render_template("index.html", generated_file=False, error_message=error_message)

            print(f"[INFO] Student: {student._name}, Profile: {student._profile}")
            print(f"[INFO] Materii student: {len(student._listLecture)}")

            # Debug: afiseaza toate materiile studentului
            for i, lecture in enumerate(student._listLecture):
                print(f"[DEBUG] Student materia {i+1}: '{lecture._name}' - nota: {lecture._grade}, credite: {lecture._credit}")

            # 3. Parsam template-ul pentru a obtine lista de materii necesare
            print(f"[INFO] Parsez template-ul...")
            parser = parseTemplate(template.continut)
            template_lectures = parser.getListOfLectures()
            
            print(f"[INFO] Materii template: {len(template_lectures)}")

            # Debug: afiseaza toate materiile template-ului
            for i, lecture in enumerate(template_lectures):
                print(f"[DEBUG] Template materia {i+1}: '{lecture._name}' - credite: {lecture._credit}")

            # 4. Cream echivalentele folosind algoritm de matching imbunatatit
            print(f"[INFO] Calculez echivalentele...")
            equivalent = create_equivalency_pairs(student, template_lectures)
            not_equivalent = get_non_equivalent_subjects(student, equivalent)

            print(f"[INFO] Total echivalente: {len(equivalent)}, neechivalente: {len(not_equivalent)}")

            # 5. Generam documentul final
            output_filename = parser.writeDocument(student, equivalent, not_equivalent)
            
            if os.path.exists(os.path.join(UPLOAD_FOLDER, output_filename)):
                generated_file = output_filename
                print(f"[INFO] Document generat cu succes: {output_filename}")
            else:
                error_message = "[EROARE] Documentul nu a fost generat corect"

        except Exception as e:
            error_message = f"[EROARE] La procesarea fisierului: {str(e)}"
            print(f"[ERROR] {error_message}")
            import traceback
            traceback.print_exc()

    return render_template("index.html", generated_file=generated_file, error_message=error_message)


@app.route("/descarca/<filename>")
def descarca(filename):
    try:
        path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(path):
            return send_file(path, as_attachment=True)
        else:
            return "Fisierul nu exista", 404
    except Exception as e:
        return f"Eroare la descarcarea fisierului: {str(e)}", 500

if __name__ == "__main__":
    app.run(debug=True)