import io

import pikepdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

app = FastAPI(title="Vessell PDFU")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/unlock")
async def unlock(file: UploadFile = File(...), password: str = Form("")):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "O arquivo deve ser um PDF.")

    data = await file.read()

    try:
        pdf = pikepdf.open(io.BytesIO(data), password=password)
    except pikepdf.PasswordError:
        if password:
            raise HTTPException(401, "Senha incorreta.")
        raise HTTPException(423, "Este PDF está protegido por senha.")
    except pikepdf.PdfError as exc:
        raise HTTPException(400, f"Não foi possível ler o PDF: {exc}") from exc

    out = io.BytesIO()
    pdf.save(out)
    pdf.close()

    out_name = f"{file.filename.rsplit('.', 1)[0]}-unlocked.pdf"
    return Response(
        content=out.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{out_name}"'},
    )


@app.post("/lock")
async def lock(file: UploadFile = File(...), password: str = Form(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "O arquivo deve ser um PDF.")
    if not password:
        raise HTTPException(400, "Informe uma senha.")

    data = await file.read()

    try:
        pdf = pikepdf.open(io.BytesIO(data))
    except pikepdf.PasswordError:
        raise HTTPException(400, "Este PDF já está protegido por senha.")
    except pikepdf.PdfError as exc:
        raise HTTPException(400, f"Não foi possível ler o PDF: {exc}") from exc

    out = io.BytesIO()
    pdf.save(out, encryption=pikepdf.Encryption(user=password, owner=password))
    pdf.close()

    out_name = f"{file.filename.rsplit('.', 1)[0]}-protegido.pdf"
    return Response(
        content=out.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{out_name}"'},
    )
