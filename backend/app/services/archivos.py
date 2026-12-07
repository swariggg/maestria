"""Revisión del contenido de los archivos que suben los usuarios (no basta con mirar la extensión)."""
import zipfile
from io import BytesIO

from fastapi import HTTPException

# Tipo que se declara al descargar: el que corresponde a la extensión, nunca el que dice el navegador del usuario
MIME_POR_EXTENSION = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "ppt": "application/vnd.ms-powerpoint",
    "zip": "application/zip",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
    "txt": "text/plain",
    "csv": "text/csv",
}

# Extensiones que un navegador podría ejecutar o interpretar como página: nunca se aceptan
PELIGROSAS = {"html", "htm", "xhtml", "svg", "js", "mjs", "exe", "bat", "cmd", "com", "msi", "scr", "ps1", "sh", "php", "jar", "vbs", "dll"}

_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # doc, xls, ppt antiguos


def mime_seguro(ext: str) -> str:
    return MIME_POR_EXTENSION.get((ext or "").lower(), "application/octet-stream")


def _es_office_zip(contenido: bytes, carpeta: str) -> bool:
    try:
        with zipfile.ZipFile(BytesIO(contenido)) as z:
            nombres = z.namelist()
            return "[Content_Types].xml" in nombres and any(n.startswith(carpeta) for n in nombres)
    except zipfile.BadZipFile:
        return False


def verificar_contenido(ext: str, contenido: bytes) -> None:
    """Rechaza el archivo si su contenido no corresponde a la extensión declarada."""
    ext = (ext or "").lower()
    if ext in PELIGROSAS:
        raise HTTPException(status_code=400, detail=f"Los archivos .{ext} no se permiten por seguridad.")
    cabeza = contenido[:16]
    ok = True
    if ext == "pdf":
        ok = contenido[:1024].lstrip().startswith(b"%PDF-")
    elif ext == "png":
        ok = cabeza.startswith(b"\x89PNG\r\n\x1a\n")
    elif ext in ("jpg", "jpeg"):
        ok = cabeza.startswith(b"\xff\xd8\xff")
    elif ext == "gif":
        ok = cabeza.startswith((b"GIF87a", b"GIF89a"))
    elif ext == "webp":
        ok = cabeza.startswith(b"RIFF") and cabeza[8:12] == b"WEBP"
    elif ext == "zip":
        ok = cabeza.startswith(b"PK")
    elif ext == "docx":
        ok = _es_office_zip(contenido, "word/")
    elif ext == "xlsx":
        ok = _es_office_zip(contenido, "xl/")
    elif ext == "pptx":
        ok = _es_office_zip(contenido, "ppt/")
    elif ext in ("doc", "xls", "ppt"):
        ok = cabeza.startswith(_OLE)
    elif ext in ("txt", "csv"):
        ok = b"\x00" not in contenido[:4096]
    if not ok:
        raise HTTPException(status_code=400, detail=f"El contenido del archivo no corresponde a un .{ext} válido.")
