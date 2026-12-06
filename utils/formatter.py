"""Format angka dan nomor WhatsApp."""
import re


def rupiah(n):
    return "Rp" + f"{int(round(n)):,}".replace(",", ".")


def format_nomor_whatsapp(nomor):
    """'0812-3456-789' / '+62 812...' -> '62812...' (format API WhatsApp)."""
    digit = re.sub(r"\D", "", nomor or "")
    if digit.startswith("0"):
        digit = "62" + digit[1:]
    elif digit.startswith("8"):
        digit = "62" + digit
    return digit
