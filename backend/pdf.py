from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

def make_pdf(r):
    s, out = getSampleStyleSheet(), BytesIO()
    lines = [("Title", "MicroSleuth AI incident report (DEMO DATA)"),
             ("Normal", f"ID {r['id']} | {r['service']} | {r['status']} | confidence {r['confidence']}%"),
             ("Normal", f"Created {r.get('created', 'timestamp unavailable')}"),
             ("Heading2", r["root_cause"] or "No root cause named"), ("Normal", r["explanation"])]
    for h in r["hypotheses"]:
        lines.append(("Heading3", f"{h['name']}: {h['verdict']} ({h['score']})"))
        lines += [("Normal", f"{k}: [{e['source']}] {e['detail']} | {e.get('timestamp', 'timestamp unavailable')}") for k in ("supporting", "contradicting") for e in h[k]]
    if r.get("timeline"):
        lines.append(("Heading3", "Investigation timeline"))
        lines += [("Normal", f"{item['stage']}: {item['result']}") for item in r["timeline"]]
    lines += [("Heading3", "Next steps")] + [("Normal", x) for x in r["next_steps"]]
    SimpleDocTemplate(out).build([Paragraph(escape(t), s[k]) for k, t in lines])
    return out.getvalue()
