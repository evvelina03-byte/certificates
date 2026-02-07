from flask import Flask, render_template, request, redirect, url_for, flash
import json
import os
import csv
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key" 

CAUSES_FILE = os.path.join("data", "cauze.json")
CERTIFICATES_FILE = os.path.join("data", "certificates.json")
PERSONS_FILE = os.path.join("data", "persoane.json")
CSV_FILE = os.path.join("data", "certificates.csv")

with open(CAUSES_FILE, "r", encoding="utf-8") as f:
    causes_data = json.load(f)


with open(PERSONS_FILE, "r", encoding="utf-8") as f:
    persons_data = json.load(f)

def load_certificates():
    if not os.path.exists(CERTIFICATES_FILE):
        return []
    with open(CERTIFICATES_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_certificates(certificates):
    with open(CERTIFICATES_FILE, "w", encoding="utf-8") as f:
        json.dump(certificates, f, ensure_ascii=False, indent=4)

def save_certificate_to_csv(cert):
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "IDNP", "Nume si Prenume", "Statut Asigurat",
                "Data Emiterii", "Perioada De la", "Perioada Pana la",
                "Categorie", "Subcategorie"
            ])
        writer.writerow([
            cert["idnp"], cert["name"], cert["insured_status"],
            cert["issue_date"], cert["period_start"], cert["period_end"],
            cert["category_code"], cert["subcategory_code"]
        ])

def rewrite_csv(certificates):
    with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            "IDNP", "Nume si Prenume", "Statut Asigurat",
            "Data Emiterii", "Perioada De la", "Perioada Pana la",
            "Categorie", "Subcategorie"
        ])
        for cert in certificates:
            writer.writerow([
                cert["idnp"], cert["name"], cert["insured_status"],
                cert["issue_date"], cert["period_start"], cert["period_end"],
                cert["category_code"], cert["subcategory_code"]
            ])

@app.route("/")
def index():
    certificates = load_certificates()
    return render_template("index.html", certificates=certificates)

@app.route("/add", methods=["GET", "POST"])
def add_certificate():
    if request.method == "POST":
        idnp = request.form.get("idnp", "").strip()
        name = request.form.get("name", "").strip()
        insured_status = request.form.get("insured_status", "").strip()
        issue_date = request.form.get("issue_date", "").strip()
        period_start = request.form.get("period_start", "").strip()
        period_end = request.form.get("period_end", "").strip()
        category_code = request.form.get("category_code", "").strip()
        subcategory_code = request.form.get("subcategory_code", "").strip()

        if not (idnp and name and issue_date and period_start and period_end and category_code):
            flash("Toate câmpurile obligatorii trebuie completate (subcategoria nu este obligatorie dacă nu există).", "danger")
            return redirect(url_for("add_certificate"))

        try:
            start_date = datetime.strptime(period_start, "%Y-%m-%d")
            end_date = datetime.strptime(period_end, "%Y-%m-%d")
            duration_days = (end_date - start_date).days + 1
            if duration_days <= 0:
                flash("Perioada introdusă este invalidă.", "danger")
                return redirect(url_for("add_certificate"))
        except ValueError:
            flash("Datele introduse nu sunt valide.", "danger")
            return redirect(url_for("add_certificate"))

        selected_category = next((cat for cat in causes_data if cat["Cod categorie"] == category_code), None)
        selected_subcategory = None
        if selected_category and subcategory_code:
            selected_subcategory = next((sub for sub in selected_category.get("Subcategorii", []) if sub["Cod subcategorie"] == subcategory_code), None)

        certificates = load_certificates()
        relevante = [
            cert for cert in certificates
            if cert["idnp"] == idnp
            and cert["category_code"] == category_code
            and cert["subcategory_code"] == subcategory_code
        ]

        def calc_days(start_str, end_str):
            s = datetime.strptime(start_str, "%Y-%m-%d")
            e = datetime.strptime(end_str, "%Y-%m-%d")
            return (e - s).days + 1

        total_zile = duration_days
        for cert in relevante:
            total_zile += calc_days(cert["period_start"], cert["period_end"])

        if selected_subcategory and "Reguli validare" in selected_subcategory:
            max_days = selected_subcategory["Reguli validare"].get("max_days")
            error_msg = selected_subcategory["Reguli validare"].get("error_message", "Perioada cumulată depășește limita permisă.")
            if max_days and total_zile > max_days:
                flash(error_msg, "danger")
                return redirect(url_for("add_certificate"))

        new_cert = {
            "idnp": idnp,
            "name": name,
            "insured_status": insured_status,
            "issue_date": issue_date,
            "period_start": period_start,
            "period_end": period_end,
            "category_code": category_code,
            "subcategory_code": subcategory_code
        }
        certificates.append(new_cert)
        save_certificates(certificates)
        save_certificate_to_csv(new_cert)
        flash("Certificatul a fost adăugat cu succes.", "success")
        return redirect(url_for("index"))

    return render_template("add_certificate.html", causes=causes_data)

@app.route("/delete/<int:index>", methods=["POST"])
def delete_certificate(index):
    certificates = load_certificates()
    if 0 <= index < len(certificates):
        del certificates[index]
        save_certificates(certificates)
        rewrite_csv(certificates)
        flash("Certificatul a fost șters.", "success")
    else:
        flash("Index invalid.", "danger")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
