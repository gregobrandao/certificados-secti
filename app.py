import os
from pathlib import Path
import tempfile

import pandas as pd
from dotenv import load_dotenv
from flask import Flask, render_template, request

from db import get_conn, fetch_one, fetch_all, execute
from util import normalize_cpf, gen_code, parse_date
from mailer import send_email_with_attachments
from pdf_gen import CertData, generate_pdf_bytes

load_dotenv()

APP_ROOT = Path(__file__).resolve().parent
MASK_PNG_PATH = str((APP_ROOT / "assets" / "mask.png").resolve())
STORAGE_DIR = APP_ROOT / "storage" / "certificates"
os.makedirs(STORAGE_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "troque-isto")


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/solicitar")
def solicitar():
    cpf_raw = request.form.get("cpf", "")
    email = (request.form.get("email") or "").strip()

    if not email:
        return render_template("resultado.html", mensagem="Informe um e-mail válido.")

    try:
        cpf = normalize_cpf(cpf_raw)
    except Exception:
        return render_template("resultado.html", mensagem="CPF inválido. Verifique e tente novamente.")

    with get_conn() as conn:
        student = fetch_one(conn, "SELECT * FROM students WHERE cpf=%s", (cpf,))
        if not student:
            return render_template("resultado.html", mensagem="CPF não encontrado na base.")

        completions = fetch_all(conn, """
            SELECT
              sc.id AS completion_id,
              sc.conclusion_date,
              c.name AS course_name,
              c.total_hours,
              c.modality
            FROM student_course_completions sc
            JOIN courses c ON c.id = sc.course_id
            WHERE sc.student_id=%s AND sc.approved=1
            ORDER BY sc.conclusion_date DESC, c.name ASC
        """, (student["id"],))

        if not completions:
            return render_template("resultado.html", mensagem="Nenhum curso concluído encontrado para este CPF.")

        attachments = []
        lines = []

        for row in completions:
            completion_id = int(row["completion_id"])
            course_name = row["course_name"]
            conclusion_date = row["conclusion_date"]
            total_hours = int(row.get("total_hours") or 0)
            modality = row.get("modality") or "Presencial"

            cert = fetch_one(conn, "SELECT * FROM certificates WHERE completion_id=%s", (completion_id,))
            if not cert:
                code = gen_code(16)
                execute(conn, """
                    INSERT INTO certificates (completion_id, certificate_code, issued_at)
                    VALUES (%s, %s, NOW())
                """, (completion_id, code))
                cert = fetch_one(conn, "SELECT * FROM certificates WHERE completion_id=%s", (completion_id,))
            code = cert["certificate_code"]

            pdf_path = cert.get("pdf_path") or str((STORAGE_DIR / f"{code}.pdf").resolve())

            # gera PDF se não existir
            if not os.path.exists(pdf_path):
                pdf_bytes = generate_pdf_bytes(
                    bg_png_path=MASK_PNG_PATH,
                    data=CertData(
                        student_name=student["full_name"],
                        course_name=course_name,
                        conclusion_date=conclusion_date,
                        total_hours=total_hours,
                        certificate_code=code,
                        modality=modality,
                        issuer_city="Goiânia/GO",
                    )
                )
                with open(pdf_path, "wb") as f:
                    f.write(pdf_bytes)

                execute(conn, "UPDATE certificates SET pdf_path=%s WHERE completion_id=%s", (pdf_path, completion_id))

            # anexo
            with open(pdf_path, "rb") as f:
                attachments.append((f"Certificado - {course_name}.pdf", f.read()))
            lines.append(f"- {course_name} (concluído em {conclusion_date.strftime('%d/%m/%Y')})")

        conn.commit()

    subject = "Seus certificados — SECTI-GO | PRONATEC"
    body = "Segue em anexo seus certificados:\n\n" + "\n".join(lines)

    try:
        send_email_with_attachments(email, subject, body, attachments)
    except Exception as e:
        # Mesmo se falhar e-mail, PDFs já foram gerados e salvos
        return render_template("resultado.html", mensagem=f"Falha ao enviar e-mail: ({e})")

    return render_template("resultado.html", mensagem=f"Certificados enviados para {email}.")


@app.post("/admin/import")
def admin_import():
    admin_token = os.getenv("ADMIN_TOKEN", "")
    token = request.headers.get("X-Admin-Token", "") or request.args.get("token", "")
    if not admin_token or token != admin_token:
        return render_template("resultado.html", mensagem="Acesso negado (token inválido).")

    if "file" not in request.files:
        return render_template("resultado.html", mensagem="Envie um arquivo .xlsx ou .csv no campo 'file'.")

    file = request.files["file"]
    suffix = Path(file.filename).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        if suffix in (".xlsx", ".xls", ".xlsm"):
            df = pd.read_excel(tmp_path)
        elif suffix == ".csv":
            try:
                df = pd.read_csv(tmp_path, sep=";")
            except Exception:
                df = pd.read_csv(tmp_path, sep=",")
        else:
            return render_template("resultado.html", mensagem="Formato não suportado. Use .xlsx ou .csv.")

        df.columns = [str(c).strip().lower() for c in df.columns]
        required = {"cpf", "nome_aluno", "curso", "data_conclusao"}
        missing = required - set(df.columns)
        if missing:
            return render_template("resultado.html", mensagem=f"Planilha sem colunas obrigatórias: {sorted(missing)}")

        hours_col = "carga_horaria" if "carga_horaria" in df.columns else None
        modality_col = "modalidade" if "modalidade" in df.columns else None

        total = ok = errors = 0

        with get_conn() as conn:
            for _, row in df.iterrows():
                total += 1
                try:
                    cpf = normalize_cpf(row["cpf"])
                    nome = str(row["nome_aluno"]).strip()
                    curso = str(row["curso"]).strip()
                    concl = parse_date(row["data_conclusao"])

                    total_hours = int(row[hours_col]) if hours_col and pd.notna(row[hours_col]) else 0
                    modality = str(row[modality_col]).strip() if modality_col and pd.notna(row[modality_col]) else "Presencial"

                    if not nome or not curso:
                        raise ValueError("nome/curso vazio")

                    execute(conn, """
                        INSERT INTO students (full_name, cpf)
                        VALUES (%s, %s)
                        ON DUPLICATE KEY UPDATE full_name=VALUES(full_name)
                    """, (nome, cpf))

                    student = fetch_one(conn, "SELECT id FROM students WHERE cpf=%s", (cpf,))

                    execute(conn, """
                        INSERT INTO courses (name, total_hours, modality)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                          modality = VALUES(modality),
                          total_hours = IF(VALUES(total_hours)=0, total_hours, VALUES(total_hours))
                    """, (curso, total_hours, modality))

                    course = fetch_one(conn, "SELECT id FROM courses WHERE name=%s", (curso,))

                    execute(conn, """
                        INSERT INTO student_course_completions (student_id, course_id, conclusion_date, approved)
                        VALUES (%s, %s, %s, 1)
                        ON DUPLICATE KEY UPDATE approved=1
                    """, (student["id"], course["id"], concl))

                    ok += 1
                except Exception:
                    errors += 1

            conn.commit()

        return render_template("resultado.html", mensagem=f"Importação: total={total}, ok={ok}, erros={errors}")

    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
