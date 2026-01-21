import re
import secrets
import pandas as pd
from datetime import date

def normalize_cpf(value: str) -> str:
    digits = re.sub(r"\D", "", str(value or ""))
    if not digits:
        raise ValueError("CPF vazio")
    if len(digits) > 11:
        digits = digits[-11:]
    return digits.zfill(11)

def gen_code(n=16) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(n))

def parse_date(value):
    if isinstance(value, date):
        return value
    if pd.isna(value):
        raise ValueError("data vazia")
    dt = pd.to_datetime(value, errors="raise")
    return dt.date()
