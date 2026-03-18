import os
import shutil
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
ACTIVE_POINTER_FILE = DATA_DIR / "active_file.txt"
SEED_FILE = BASE_DIR / "SW and SaaS Product Table.XLSX"
ALLOWED_EXTENSIONS = {".xlsx", ".xls"}
REQUIRED_SHEETS = ("SW Product Table", "SaaS Product Table")
REQUIRED_COLUMNS = (
    "Part Number",
    "Deal Registration Code",
    "Part Number Description",
    "License Type",
)
DETAIL_COLUMNS = (
    "Base Sales Incentive Eligible",
    "Select Territory Incentive Eligible",
    "Proficiency Incentive Eligible",
)

app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024

SW_DF = None
SAAS_DF = None
SW_INDEX = None
SAAS_INDEX = None
ACTIVE_FILE = None


def ensure_storage():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def read_bool_env(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def is_debug_enabled():
    return read_bool_env("FLASK_DEBUG", default=True)


def is_reload_enabled():
    return read_bool_env("FLASK_RELOAD", default=True)


def write_active_file(file_path):
    ACTIVE_POINTER_FILE.write_text(str(file_path), encoding="utf-8")


def read_active_file():
    if not ACTIVE_POINTER_FILE.exists():
        return None

    value = ACTIVE_POINTER_FILE.read_text(encoding="utf-8").strip()
    if not value:
        return None

    file_path = Path(value)
    return file_path if file_path.exists() else None


def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def file_payload(file_path):
    if file_path is None or not file_path.exists():
        return None

    stat = file_path.stat()
    return {
        "name": file_path.name,
        "size": stat.st_size,
        "updated_at": stat.st_mtime,
    }


def validate_excel(file_path):
    try:
        workbook = pd.ExcelFile(file_path)
    except Exception as exc:
        return False, f"No se pudo abrir el archivo Excel: {exc}"

    try:
        missing_sheets = [sheet for sheet in REQUIRED_SHEETS if sheet not in workbook.sheet_names]
        if missing_sheets:
            return False, f"Faltan hojas requeridas: {', '.join(missing_sheets)}"

        for sheet_name in REQUIRED_SHEETS:
            header = pd.read_excel(file_path, sheet_name=sheet_name, nrows=0)
            columns = header.columns.str.strip()
            missing_columns = [column for column in REQUIRED_COLUMNS if column not in columns]
            if missing_columns:
                return False, (
                    f"La hoja '{sheet_name}' no contiene las columnas requeridas: "
                    f"{', '.join(missing_columns)}"
                )
    finally:
        workbook.close()

    return True, None


def build_index(df):
    columns = ["Part Number", "Deal Registration Code", "Part Number Description"]
    normalized = df[columns].fillna("").astype(str).apply(lambda col: col.str.lower().str.strip())
    return normalized.agg(" ".join, axis=1)


def load_active_data():
    global SW_DF, SAAS_DF, SW_INDEX, SAAS_INDEX, ACTIVE_FILE

    ensure_storage()
    active_file = read_active_file()
    if active_file is None:
        raise FileNotFoundError("No existe un archivo Excel activo.")

    SW_DF = pd.read_excel(active_file, sheet_name="SW Product Table")
    SAAS_DF = pd.read_excel(active_file, sheet_name="SaaS Product Table")
    SW_DF.columns = SW_DF.columns.str.strip()
    SAAS_DF.columns = SAAS_DF.columns.str.strip()
    SW_INDEX = build_index(SW_DF)
    SAAS_INDEX = build_index(SAAS_DF)
    ACTIVE_FILE = active_file


def bootstrap_seed_file():
    ensure_storage()
    if read_active_file() is None and SEED_FILE.exists():
        target = UPLOAD_DIR / SEED_FILE.name
        if not target.exists():
            shutil.copy2(SEED_FILE, target)
        write_active_file(target)

    if read_active_file() is not None:
        load_active_data()


def save_uploaded_excel(uploaded_file):
    filename = secure_filename(uploaded_file.filename or "")
    if not filename:
        raise ValueError("El archivo no tiene un nombre válido.")
    if not allowed_file(filename):
        raise ValueError("Solo se permiten archivos .xlsx o .xls.")

    ensure_storage()
    target = UPLOAD_DIR / filename
    counter = 1
    while target.exists():
        target = UPLOAD_DIR / f"{Path(filename).stem}_{counter}{Path(filename).suffix}"
        counter += 1

    uploaded_file.save(target)
    return target


def search_rows(df, index_series, query, type_label):
    matches = df[index_series.str.contains(query.lower(), regex=False, na=False)]
    results = matches.to_dict(orient="records")
    return [
        {
            "Type": type_label,
            "MatchedTerm": query,
            "Part Number": row.get("Part Number", "-"),
            "Deal Registration Code": row.get("Deal Registration Code", "-"),
            "Description": row.get("Part Number Description", "-"),
            "License Type": row.get("License Type", "-"),
            "Deal Registration Name": row.get("Deal Registration Name", "-"),
            "Proficiency Group": row.get("Proficiency Group (** - See Retired Proficiencies Tab)", "-"),
            "DetailFields": [
                {"label": column, "value": row.get(column, "-")}
                for column in DETAIL_COLUMNS
            ],
        }
        for row in results
    ]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/status", methods=["GET"])
def status_api():
    active_file = ACTIVE_FILE or read_active_file()
    return jsonify({"file": file_payload(active_file)})


@app.route("/api/search", methods=["POST"])
def search_api():
    payload = request.get_json(silent=True) or {}
    query = (payload.get("query") or "").strip()
    if not query:
        return jsonify({"results": [], "error": "Debes ingresar un término de búsqueda."}), 400

    try:
        if ACTIVE_FILE is None:
            load_active_data()
    except FileNotFoundError:
        return jsonify({"results": [], "error": "Primero debes cargar un archivo Excel."}), 404
    except Exception as exc:
        return jsonify({"results": [], "error": f"No se pudo cargar el archivo activo: {exc}"}), 500

    queries = [item.strip() for item in query.split(",") if item.strip()]
    results = []
    for item in queries:
        results.extend(search_rows(SW_DF, SW_INDEX, item, "SW"))
        results.extend(search_rows(SAAS_DF, SAAS_INDEX, item, "SaaS"))

    return jsonify({"results": results, "file": file_payload(ACTIVE_FILE)})


@app.route("/api/upload", methods=["POST"])
def upload_api():
    if "file" not in request.files:
        return jsonify({"error": "Debes seleccionar un archivo Excel."}), 400

    uploaded_file = request.files["file"]
    if uploaded_file.filename == "":
        return jsonify({"error": "Debes seleccionar un archivo Excel."}), 400

    try:
        saved_file = save_uploaded_excel(uploaded_file)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"No se pudo guardar el archivo: {exc}"}), 500

    is_valid, message = validate_excel(saved_file)
    if not is_valid:
        saved_file.unlink(missing_ok=True)
        return jsonify({"error": message}), 400

    try:
        write_active_file(saved_file)
        load_active_data()
    except Exception as exc:
        return jsonify({"error": f"No se pudo activar el archivo: {exc}"}), 500

    return jsonify({"message": "Archivo actualizado correctamente.", "file": file_payload(ACTIVE_FILE)})


bootstrap_seed_file()


if __name__ == "__main__":
    app.run(
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", "8000")),
        debug=is_debug_enabled(),
        use_reloader=is_reload_enabled(),
    )
