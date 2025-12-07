from models import Template, Session

with open("5. Reinmatriculare.docx", "rb") as f:
    continut = f.read()

session = Session()
template = Template(nume="Reinmatriculare", continut=continut)
session.add(template)
session.commit()
session.close()

print("Template-ul a fost salvat in baza de date.")
