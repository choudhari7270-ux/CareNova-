import os
import certifi
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
load_dotenv()

app = Flask(__name__)


# DATABASE CONNECTION

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 4000)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        ssl_ca=certifi.where(),
        ssl_verify_cert=True
    )




# CREATE DATABASE TABLES
def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(150) NOT NULL,
            date_of_birth DATE NOT NULL,
            gender VARCHAR(30) NOT NULL,
            phone VARCHAR(20),
            address TEXT,
            admission_date DATE NOT NULL,
            ward VARCHAR(100) NOT NULL,
            bed_number VARCHAR(30),
            doctor VARCHAR(150),
            consent_recorded BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ADD DISCHARGE FIELDS TO EXISTING PATIENTS TABLE

    cursor.execute("SHOW COLUMNS FROM patients LIKE 'patient_status'")
    if not cursor.fetchone():
        cursor.execute("""
            ALTER TABLE patients
            ADD COLUMN patient_status VARCHAR(30) NOT NULL DEFAULT 'Admitted'
        """)

    cursor.execute("SHOW COLUMNS FROM patients LIKE 'discharge_date'")
    if not cursor.fetchone():
        cursor.execute("""
            ALTER TABLE patients
            ADD COLUMN discharge_date DATE NULL
        """)


    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            medicine_id INT AUTO_INCREMENT PRIMARY KEY,
            medicine_name VARCHAR(150) NOT NULL,
            category VARCHAR(100),
            manufacturer VARCHAR(150),
            batch_number VARCHAR(100),
            manufacturing_date DATE,
            expiry_date DATE,
            quantity INT NOT NULL,
            price DECIMAL(10,2) NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
          CREATE TABLE IF NOT EXISTS appointments (
            appointment_id INT AUTO_INCREMENT PRIMARY KEY,
            patient_name VARCHAR(150) NOT NULL,
            doctor_name VARCHAR(150) NOT NULL,
            appointment_date DATE NOT NULL,
            appointment_time TIME NOT NULL,
            reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)    
    conn.commit()
    cursor.close()
    conn.close()
    


# HOME DASHBOARD
@app.route("/")
def home():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM patients")
    total_patients = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM medicines")
    total_medicines = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM patients
        WHERE patient_status = 'Admitted'
        AND admission_date >= CURDATE() - INTERVAL 7 DAY
    """)
    new_admissions = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM patients
        WHERE patient_status = 'Admitted'
        AND bed_number IS NOT NULL
    """)
    occupied_beds = cursor.fetchone()["total"]

    available_beds = max(38 - occupied_beds, 0)

    cursor.execute("""
        SELECT patient_id, full_name, ward, bed_number,
               doctor, admission_date
        FROM patients
        ORDER BY created_at DESC
        LIMIT 5
    """)
    recent_patients = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        total_patients=total_patients,
        total_medicines=total_medicines,
        new_admissions=new_admissions,
        available_beds=available_beds,
        recent_patients=recent_patients
    )


# ADD PATIENT
@app.route("/add-patient", methods=["GET", "POST"])
def add_patient():

    if request.method == "POST":
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO patients
            (full_name, date_of_birth, gender, phone, address,
             admission_date, ward, bed_number, doctor, consent_recorded)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            request.form["full_name"],
            request.form["date_of_birth"],
            request.form["gender"],
            request.form.get("phone"),
            request.form.get("address"),
            request.form["admission_date"],
            request.form["ward"],
            request.form.get("bed_number"),
            request.form.get("doctor"),
            request.form.get("consent_recorded") == "on"
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("all_patients"))

    return render_template("add_patient.html")


# ALL PATIENTS
@app.route("/all-patients")
def all_patients():

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM patients
        ORDER BY patient_id DESC
    """)

    patients = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "all_patients.html",
        patients=patients
    )


# ADD MEDICINE
@app.route("/add-medicine", methods=["GET", "POST"])
def add_medicine():

    if request.method == "POST":
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO medicines
            (medicine_name, category, manufacturer, batch_number,
             manufacturing_date, expiry_date, quantity, price, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            request.form["medicine_name"],
            request.form.get("category"),
            request.form.get("manufacturer"),
            request.form.get("batch_number"),
            request.form.get("manufacturing_date") or None,
            request.form.get("expiry_date") or None,
            request.form["quantity"],
            request.form["price"],
            request.form.get("description")
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("all_medicines"))

    return render_template("add_medicine.html")


# ALL MEDICINES
@app.route("/all-medicines")
def all_medicines():

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM medicines
        ORDER BY medicine_id DESC
    """)

    medicines = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "all_medicines.html",
        medicines=medicines
    )


# APPOINTMENTS
@app.route("/appointments")
def appointments():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM appointments
        ORDER BY appointment_id DESC
    """)

    appointments = cursor.fetchall()
    print("Appointments fetched:", appointments)

    cursor.close()
    conn.close()

    return render_template(
        "appointments.html",
        appointments=appointments
    )
@app.route("/add-appointment", methods=["GET", "POST"])
def add_appointment():

    if request.method == "POST":
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO appointments
            (patient_name, doctor_name, appointment_date,
             appointment_time, reason)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            request.form["patient_name"],
            request.form["doctor_name"],
            request.form["appointment_date"],
            request.form["appointment_time"],
            request.form.get("reason")
        ))

        conn.commit()
        print("Inserted rows:", cursor.rowcount)
        cursor.close()
        conn.close()

        return redirect(url_for("appointments"))

    return render_template("add_appointment.html")


# LIVE WARD BED MONITOR
@app.route("/bed-monitor")
def bed_monitor():

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT patient_id, full_name, ward, bed_number, patient_status
        FROM patients
        WHERE patient_status = 'Admitted'
        
    """)

    patients = cursor.fetchall()

    cursor.close()
    conn.close()

    ward_beds = {
        "Emergency Ward": 10,
        "Private Ward": 8,
        "General Ward": 20
    }

    return render_template(
        "bed_monitor.html",
        patients=patients,
        ward_beds=ward_beds
    )


# ASSIGN BED TO PATIENT
@app.route("/assign-bed", methods=["POST"])
def assign_bed():

    patient_id = request.form.get("patient_id")
    ward = request.form.get("ward")
    bed_number = request.form.get("bed_number")

    ward_beds = {
        "Emergency Ward": (101, 110),
        "Private Ward": (201, 208),
        "General Ward": (301, 320)
    }

    if ward not in ward_beds:
        return "Invalid ward."

    try:
        bed_number = int(bed_number)
        patient_id = int(patient_id)
    except (TypeError, ValueError):
        return "Invalid patient or bed number."

    start, end = ward_beds[ward]

    if bed_number < start or bed_number > end:
        return "Invalid bed number for this ward."

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT patient_id FROM patients
        WHERE patient_id = %s
        AND patient_status = 'Admitted'
    """, (patient_id,))

    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return "Patient not found or not admitted."

    cursor.execute("""
        SELECT patient_id FROM patients
        WHERE ward = %s
        AND bed_number = %s
        AND patient_status = 'Admitted'
        AND patient_id != %s
    """, (ward, str(bed_number), patient_id))

    if cursor.fetchone():
        cursor.close()
        conn.close()
        return "This bed is already occupied."

    cursor.execute("""
        UPDATE patients
        SET ward = %s, bed_number = %s
        WHERE patient_id = %s
    """, (ward, str(bed_number), patient_id))

    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("bed_monitor"))

@app.route("/documents")
def documents():
    upload_folder = os.path.join(app.root_path, "uploads")
    os.makedirs(upload_folder, exist_ok=True)

    uploaded_documents = os.listdir(upload_folder)

    return render_template(
        "documents.html",
        uploaded_documents=uploaded_documents
    )
@app.route("/upload-document", methods=["POST"])
def upload_document():

    file = request.files.get("document_file")

    if not file or file.filename == "":
        return "Please select a file."

    filename = secure_filename(file.filename)


    allowed_extensions = {
        "pdf", "png", "jpg", "jpeg",
        "heic", "heif", "webp", "gif",
        "doc", "docx"
    }

    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in allowed_extensions:
        return "File type not allowed."

    upload_folder = os.path.join(app.root_path, "uploads")
    os.makedirs(upload_folder, exist_ok=True)

    file.save(os.path.join(upload_folder, filename))

    return redirect(url_for("documents"))

@app.route("/view-document/<filename>")
def view_document(filename):
    upload_folder = os.path.join(app.root_path, "uploads")

    return send_from_directory(
        upload_folder,
        filename
    )
# RUN APPLICATION
if __name__ == "__main__":
    create_tables()
    app.run(debug=True, port=5001)