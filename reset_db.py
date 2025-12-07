# reset_db.py
import os
from models import Base, engine, Session, Template

# 1. Stergem fisierul SQLite daca exista
if os.path.exists("echivalare.db"):
    os.remove("echivalare.db")
    print("[INFO] Baza de date veche a fost stearsa.")

# 2. Cream din nou structura DB
Base.metadata.create_all(engine)
print("[INFO] Baza de date noua a fost creata.")

# 3. Incarcam template-ul DOCX in DB
with open("5. Reinmatriculare.docx", "rb") as f:
    continut = f.read()

session = Session()
template = Template(nume="Reinmatriculare", continut=continut)
session.add(template)
session.commit()
session.close()

print("[INFO] Template-ul 'Reinmatriculare' a fost salvat in DB.")
