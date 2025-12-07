import re

def normalize_subject_name(name: str) -> str:
    """Normalizează numele materiei pentru comparație"""
    if not name:
        return ""
    name = str(name).strip().lower()

    # Elimină marcaje gen "- Echivalata", "- Echivalată*", etc.
    name = re.sub(r'-\s*echivalat[ăa]\*?', '', name, flags=re.IGNORECASE)

    # Elimină textul din paranteze (ex. Programare II (P2) -> Programare II)
    name = re.sub(r'\([^)]*\)', '', name)

    # Normalizează diacritice
    replacements = {
        'ș': 's', 'ş': 's',
        'ț': 't', 'ţ': 't',
        'ă': 'a',
        'â': 'a',
        'î': 'i'
    }
    for old, new in replacements.items():
        name = name.replace(old, new)

    # Normalizează numerele romane -> cifre
    roman_map = {
        ' iiii': ' 4', ' iii': ' 3', ' ii': ' 2', ' i': ' 1'
    }
    for old, new in roman_map.items():
        name = name.replace(old, new)

    # Elimină caractere speciale și spații multiple
    name = re.sub(r'[^\w\s]', ' ', name)
    name = re.sub(r'\s+', ' ', name)

    return name.strip()


def calculate_similarity(name1: str, name2: str) -> float:
    """Calculează similaritatea între două nume de materii"""
    if not name1 or not name2:
        return 0.0
    if name1 == name2:
        return 1.0

    keywords1 = set(name1.split())
    keywords2 = set(name2.split())

    # Elimină cuvintele comune fără valoare
    common_words = {
        'si', 'de', 'in', 'la', 'cu', 'pe', 'pentru', 'din',
        'al', 'ale', 'a', 'an', 'anul',
        'i', 'ii', 'iii', 'iv', '1', '2', '3', '4'
    }
    keywords1 -= common_words
    keywords2 -= common_words

    if not keywords1 or not keywords2:
        return 0.0

    intersection = len(keywords1 & keywords2)
    union = len(keywords1 | keywords2)
    similarity = intersection / union if union > 0 else 0

    # Bonus pentru cuvinte cheie importante
    important_words = {
        'algoritmi', 'structuri', 'date', 'programare', 'logica',
        'fundamente', 'matematica', 'arhitectura', 'calculatoare',
        'limba', 'engleza', 'educatie', 'fizica', 'etica',
        'automatelor', 'baze', 'date', 'retele', 'probabilitati',
        'statistica', 'inteligenta', 'artificiala'
    }
    bonus = sum(0.1 for word in important_words if word in keywords1 and word in keywords2)

    return min(1.0, similarity + bonus)


def apply_synonyms(name: str) -> str:
    """Aplică dicționar de sinonime pentru materii"""
    synonyms = {
        "asdi": "algoritmi si structuri de date i",
        "asd i": "algoritmi si structuri de date i",
        "asd ii": "algoritmi si structuri de date ii",
        "p1": "programare i",
        "p2": "programare ii",
        "p3": "programare iii",
        "lc": "logica computationala",
        "fm": "fundamente de matematica",
        "ac": "arhitectura calculatoarelor",
        "eia": "etica integritate si scriere academica",
        "cpoc": "consiliere profesionala si orientare in cariera",
        "lfta": "limbaje formale si teoria automatelor",
        "cdi": "calcul diferential si integral",
        "pp": "proiect de programare",
        "mpi": "metode si practici in informatica",
        "efd": "educatie fizica",
    }

    norm = normalize_subject_name(name)
    return synonyms.get(norm, norm)
