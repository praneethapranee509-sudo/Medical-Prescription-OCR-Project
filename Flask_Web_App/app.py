
import os
import uuid

from flask import Flask, render_template, request, send_from_directory
from werkzeug.utils import secure_filename
from PIL import Image

from ocr_model import predict_text
from medicine_extractor import extract_medicine_details
from database import create_database, save_prescription, get_patient_history


app = Flask(__name__)

create_database()

MAX_FILE_SIZE = 5 * 1024 * 1024
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "uploads"
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )


# Patient Prescription History

@app.route("/history", methods=["GET", "POST"])
def history():

    patient_id = ""
    records = []
    message = None

    if request.method == "POST":

        patient_id = request.form.get("patient_id", "").strip()

        if patient_id:
            records = get_patient_history(patient_id)

            if not records:
                message = "No prescription records found for this Patient ID."

        else:
            message = "Please enter Patient ID."

    return render_template(
        "history.html",
        patient_id=patient_id,
        records=records,
        message=message
    )


# Multiple Prescription Image Upload and OCR

@app.route("/", methods=["GET", "POST"])
def home():

    results = []
    message = None
    patient_id = None

    if request.method == "POST":

        patient_id = request.form.get("patient_id", "").strip()

        files = request.files.getlist("prescription")

        if not patient_id:
            message = "Please enter Patient ID."

        elif not files or all(file.filename == "" for file in files):
            message = "Please select at least one image."

        else:
            success_count = 0

            for file in files:

                if file.filename == "":
                    continue

                if not allowed_file(file.filename):
                    results.append({
                        "filename": file.filename,
                        "error": "Only JPG, JPEG and PNG images are allowed."
                    })
                    continue

                original_name = secure_filename(file.filename)

                unique_name = (
                    uuid.uuid4().hex[:8] + "_" + original_name
                )

                file_path = os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    unique_name
                )

                try:
                    file.save(file_path)

                    image = Image.open(file_path).convert("RGB")

                    predicted_text, confidence = predict_text(image)

                    medicine_details = extract_medicine_details(
                        predicted_text
                    )

                    save_prescription(
                        patient_id,
                        unique_name,
                        predicted_text,
                        confidence,
                        medicine_details
                    )

                    results.append({
                        "filename": unique_name,
                        "predicted_text": predicted_text,
                        "confidence": confidence,
                        "medicine_details": medicine_details
                    })

                    success_count += 1

                except Exception as e:
                    results.append({
                        "filename": unique_name,
                        "error": f"OCR processing failed: {str(e)}"
                    })

            if success_count > 0:
                message = (
                    f"{success_count} prescription image(s) "
                    "uploaded and saved successfully!"
                )
            else:
                message = "No images were processed successfully."

    return render_template(
        "index.html",
        message=message,
        results=results,
        patient_id=patient_id
    )


if __name__ == "__main__":
    app.run(debug=True)
