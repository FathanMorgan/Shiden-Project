"""Parse file .eml: From, Reply-To, Subject, Authentication-Results, isi, dan hash lampiran.

Lampiran hanya di-hash (SHA-256), tidak disimpan dan tidak dibuka. Link di isi email tidak dibuka.
"""

import hashlib
import html
import re
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses

# Hasil SPF/DKIM/DMARC yang dihitung gagal. "none" dan "neutral" berarti tidak dicek, bukan gagal.
FAILED = {"fail", "softfail", "permerror"}


def _auth(headers: list[str]) -> dict[str, str]:
    """'spf=softfail smtp.mailfrom=…; dkim=fail' -> {"spf": "softfail", "dkim": "fail"}. Hasil pertama yang dipakai."""
    found: dict[str, str] = {}
    for h in headers:
        for method, result in re.findall(r"\b(spf|dkim|dmarc)\s*=\s*([a-z]+)", h, re.I):
            found.setdefault(method.lower(), result.lower())
    return found


def _domain(addr: str) -> str:
    return addr.rpartition("@")[2].lower().strip(">")


def _strip_html(body: str) -> str:
    # Link di href ikut ditulis, supaya extractor dan AI melihat tujuan link yang sebenarnya.
    body = re.sub(r"<a\b[^>]*?href\s*=\s*[\"']?([^\"'\s>]+)[^>]*>", r" \1 ", body, flags=re.I)
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.I | re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def parse(raw: bytes) -> dict:
    """Kembalikan metadata email dan "text" (header ringkas + isi) untuk extractor dan AI."""
    msg = BytesParser(policy=policy.default).parsebytes(raw)

    from_ = str(msg.get("From", ""))
    reply_to = str(msg.get("Reply-To", ""))
    from_addr = (getaddresses([from_]) or [("", "")])[0][1]
    reply_addr = (getaddresses([reply_to]) or [("", "")])[0][1] if reply_to else ""
    auth = _auth([str(h) for h in msg.get_all("Authentication-Results", [])])

    body_part = msg.get_body(preferencelist=("plain", "html"))
    body = ""
    if body_part is not None:
        body = body_part.get_content()
        if body_part.get_content_subtype() == "html":
            body = _strip_html(body)

    attachments = []
    for part in msg.walk():
        if part.get_content_disposition() == "attachment" or (part.get_filename() and not part.is_multipart()):
            data = part.get_payload(decode=True) or b""
            attachments.append(
                {"filename": part.get_filename() or "", "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            )

    subject = str(msg.get("Subject", ""))
    head = [f"From: {from_}", f"Reply-To: {reply_to}" if reply_to else "", f"Subject: {subject}"]
    files = [f"Lampiran: {a['filename']}" for a in attachments]
    return {
        "from": from_,
        "reply_to": reply_to,
        "subject": subject,
        "auth": auth,
        "auth_failed": any(v in FAILED for v in auth.values()),
        "reply_to_mismatch": bool(reply_addr and from_addr and _domain(reply_addr) != _domain(from_addr)),
        "attachments": attachments,
        "text": "\n".join(filter(None, head)) + "\n\n" + body.strip() + ("\n\n" + "\n".join(files) if files else ""),
    }
