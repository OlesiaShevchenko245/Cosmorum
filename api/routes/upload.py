from fastapi import APIRouter, UploadFile, File
from fastapi.responses import JSONResponse
from api.astrometry_client import AstrometryClient
import tempfile
import shutil
import os
from uuid import uuid4
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

API_KEY = os.getenv("ASTROMETRY_API_KEY")
if not API_KEY:
    raise ValueError("ASTROMETRY_API_KEY is not set in environment variables")

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "static/images")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")

os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/")
async def upload_image(file: UploadFile = File(...)):
    try:
        client = AstrometryClient(API_KEY)

        filename = file.filename or ""
        _, ext = os.path.splitext(filename)
        suffix = ext.lower() if ext else ".jpg"

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name

        subid = client.upload_image(tmp_path)
        job_id = client.wait_for_submission(subid)
        client.wait_for_calibration(job_id)

        calibration = client.get_calibration(job_id)
        objects = client.get_objects_in_field(job_id)

        final_name = f"{uuid4().hex}{suffix}"
        final_path = os.path.join(UPLOAD_DIR, final_name)
        shutil.move(tmp_path, final_path)

        image_url = f"{PUBLIC_BASE_URL}/images/{final_name}"

        return {
            "status": "success",
            "image_url": image_url,
            "calibration": calibration,
            "objects_in_field": objects,
        }

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "detail": str(e)},
        )