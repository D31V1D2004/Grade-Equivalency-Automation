# Grade Equivalency Automation System 🎓

An automated web application designed to streamline the equivalency process for university students transferring between study programs. Built with Python (Flask) and Data Processing libraries.

## 🚀 Key Features
* **Automated Parsing:** Extracts student data and grades from unstructured Excel files (`.xls`, `.xlsx`).
* **Fuzzy Matching Logic:** Uses algorithms to match course names between different curriculums even when names slightly differ (e.g., "English Language I" vs "Foreign Language 1").
* **Credit Validation:** Automatically calculates weighted averages and verifies ECTS credits.
* **Document Generation:** Auto-fills administrative Word templates with the final results.

## 🛠️ Tech Stack
* **Backend:** Python 3, Flask
* **Database:** SQLite, SQLAlchemy (ORM)
* **Data Processing:** Pandas, OpenPyXL, xlrd
* **Frontend:** HTML/CSS (Jinja2 templates)

## 📂 Project Structure
* `app.py` - Main Flask application entry point.
* `models.py` - Database schema definitions (SQLAlchemy).
* `doEquivalency.py` - Core logic for matching subjects and grades.
* `parseStudent.py` - Excel parsing pipeline using Pandas.

## 🔧 How to Run
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the server: `python app.py`
4. Access via browser at `http://127.0.0.1:5000`
