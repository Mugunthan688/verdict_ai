from fastapi import APIRouter, UploadFile, File, HTTPException
from services.document_parser import parse_document

upload_router = APIRouter()


@upload_router.post("/upload_document")
async def upload_document(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{file.content_type}'. Only PDF files are accepted.",
        )

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    parsed_data = parse_document(file_bytes, filename=file.filename)

    return {
        "status": "success",
        "filename": file.filename,
        "data": parsed_data,
    }