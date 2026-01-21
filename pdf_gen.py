from dataclasses import dataclass
from datetime import date
from io import BytesIO

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader


@dataclass
class CertData:
    student_name: str
    course_name: str
    conclusion_date: date
    total_hours: int
    certificate_code: str
    modality: str = "Presencial"
    issuer_city: str = "Goiânia/GO"


def _fmt_date(d: date) -> str:
    return d.strftime("%d/%m/%Y")


# Ajuste fino (x, y). Se ficar fora do lugar, ajuste aqui.
COORDS = {
    "title": (70, 750),

    "body_x": 70,
    "body_y": 645,

    "issue_date": (70, 150),
    "code": (380, 150),
}


def _draw_wrapped_text(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, line_height: float,
                       font_name: str, font_size: int) -> float:
    c.setFont(font_name, font_size)
    words = text.split()
    line = ""

    for w in words:
        test = (line + " " + w).strip()
        if c.stringWidth(test, font_name, font_size) <= max_width:
            line = test
        else:
            c.drawString(x, y, line)
            y -= line_height
            line = w

    if line:
        c.drawString(x, y, line)
        y -= line_height

    return y


def generate_pdf_bytes(bg_png_path: str, data: CertData) -> bytes:
    packet = BytesIO()
    c = canvas.Canvas(packet, pagesize=A4)

    # Fundo A4
    bg = ImageReader(bg_png_path)
    c.drawImage(bg, 0, 0, width=A4[0], height=A4[1])

    # Título
    c.setFont("Helvetica-Bold", 22)
    c.drawString(*COORDS["title"], "CERTIFICADO")

    # Texto revisado
    body = (
        "A Secretaria de Estado de Ciência, Tecnologia e Inovação (SECTI-GO), em parceria com o PRONATEC, "
        f"certifica que {data.student_name} concluiu, com êxito, o curso “{data.course_name}”, "
        f"na modalidade {data.modality}, com carga horária total de {data.total_hours} horas, "
        f"concluído em {_fmt_date(data.conclusion_date)}."
    )

    _draw_wrapped_text(
        c=c,
        text=body,
        x=COORDS["body_x"],
        y=COORDS["body_y"],
        max_width=470,
        line_height=16,
        font_name="Helvetica",
        font_size=12,
    )

    # Rodapé
    c.setFont("Helvetica", 9)
    c.drawString(*COORDS["issue_date"], f"Emissão: {data.issuer_city}, {_fmt_date(date.today())}")
    c.drawString(*COORDS["code"], f"Código: {data.certificate_code}")

    c.showPage()
    c.save()
    packet.seek(0)
    return packet.getvalue()