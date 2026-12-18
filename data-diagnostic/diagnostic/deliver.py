"""Everything one paid Data Diagnostic hands over, from one command.

  python -m diagnostic deliver export.xlsx --config configs/client.yaml \
      --engagement engagements/client.yaml --out deliveries/client

On top of the three findings files (findings.html, findings.md,
issues-log.xlsx) it writes:

  automation-plan.md  what to automate next, built from the findings, with the
                      system offer and the 30-day fee credit
  cover-email.md      the email that goes with the files, in the client's
                      language (en or ar), ready to paste into a Gmail draft
  invoice.html        the invoice for the diagnostic (print it to PDF)
  findings.pdf        and invoice.pdf, when Playwright and Chromium are installed
  <client>-data-diagnostic.zip   everything above in one file to send

Nothing is sent anywhere: the files land in --out for a person to check first.
"""
from __future__ import annotations

import html
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import yaml

from .checks import Result
from .report import SEVERITY_LABEL, _top_actions, summary_numbers, write_all


@dataclass
class Engagement:
    client: str
    contact_name: str = ""
    contact_email: str = ""
    language: str = "en"                 # en | ar: the cover email's language
    fee: float = 0
    currency: str = "USD"
    invoice_number: str = ""
    invoice_date: str = ""               # empty = today
    due_days: int = 7
    payment_instructions: str = ""
    system_credit_days: int = 30         # the fee comes off the system if they go ahead within this
    call_link: str = ""
    sender_name: str = "Wafaa Alhayek"
    sender_email: str = "wafa@describe.team"
    notes: list[str] = field(default_factory=list)


def load_engagement(path: str | Path) -> Engagement:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    known = set(Engagement.__dataclass_fields__)
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"Unknown engagement keys: {', '.join(sorted(unknown))}")
    if not data.get("client"):
        raise ValueError("The engagement file needs a client name (client: ...)")
    for key in ("invoice_date", "invoice_number"):
        if data.get(key) is not None:
            data[key] = str(data[key])      # YAML reads 2026-12-18 as a date
    e = Engagement(**data)
    if e.language not in ("en", "ar"):
        raise ValueError("language must be en or ar")
    return e


# ---------------------------------------------------------------- automation plan
# What each kind of finding means for the system we'd build. One line each, in
# the order a team would tackle them.
AUTOMATE = {
    "duplicates": ("Stop duplicates at the door",
                   "A unique ID rule in the form, plus a nightly check that flags any ID used twice before it reaches a report."),
    "codes": ("One spelling per answer",
              "Turn free-text answers into choice lists in Kobo, and map the old spellings to the agreed codes automatically."),
    "numbers": ("Numbers that add up",
                "Convert Arabic-Indic digits and strip units like 'NIS' on import, so every total in Excel or the dashboard counts every record."),
    "ranges": ("Catch impossible values while the interview is on",
               "Constraints in the form (age 18 to 100, household size 1 to 30) so a typing slip is fixed at the door, not at report time."),
    "outliers": ("Review extreme values weekly",
                 "A short weekly list of extreme values for the field coordinator to confirm or correct."),
    "dates": ("Right period, every record",
              "Block future dates in the form and drop test submissions from outside fieldwork automatically."),
    "duration": ("Spot rushed interviews the same day",
                 "A daily list of interviews under the minimum length, by data collector, for back-checks by phone."),
    "enumerators": ("A data-collector quality view",
                    "A per-collector table of blanks, speed and flags, refreshed daily during fieldwork."),
    "missing": ("Required means required",
                "Mark the fields every indicator needs as required in the form, and track blanks per question."),
    "rules": ("Contradictions flagged automatically",
              "Your consistency rules run on every new submission, with the record sent back to the team to correct."),
    "coverage": ("Indicators with their real base",
                 "Each indicator reported with the number of records it can count, overall and by group, so donors see the true n."),
    "structure": ("A tidy export",
                  "Remove empty and constant columns from the export, and fix the skip rules that leave them empty."),
}


def automation_plan(r: Result, e: Engagement) -> str:
    seen, steps = [], []
    for f in r.findings:
        if f.check in AUTOMATE and f.check not in seen:
            seen.append(f.check)
            head, text = AUTOMATE[f.check]
            steps.append(f"- **{head}.** {text} _(From: {f.title}, {SEVERITY_LABEL[f.severity].lower()}.)_")
    credit_until = (_invoice_date(e) + timedelta(days=e.system_credit_days)).strftime("%d %B %Y")
    title = r.config.project or e.client
    lines = [
        f"# What to automate next: {title}",
        "",
        f"Prepared for {e.client} with the Data Diagnostic of {_invoice_date(e):%d %B %Y}.",
        "",
        "## Fixes, in order",
        "",
        *(steps or ["- No automation needed for this file: the checks found nothing to fix."]),
        "",
        "## The system, if you want all of this to run on its own",
        "",
        "Describe builds the Data System for NGOs: your forms, a nightly clean-up with the checks above, "
        "and a live indicator dashboard your team and donors can open at any time. "
        "Every step is written down, and the code is yours.",
        "",
        f"The diagnostic fee ({_money(e)}) comes off the price of the system if you go ahead by **{credit_until}**.",
    ]
    if e.call_link:
        lines += ["", f"Book a call to talk it through: {e.call_link}"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- cover email
def cover_email(r: Result, e: Engagement) -> str:
    s = summary_numbers(r)
    actions = _top_actions(r)
    first = e.contact_name.split()[0] if e.contact_name else ""
    title = r.config.project or e.client
    if e.language == "ar":
        greet = f"مرحباً {first}،" if first else "مرحباً،"
        body = [
            f"**الموضوع:** نتائج فحص البيانات: {title}",
            "",
            greet,
            "",
            f"أرفقت لكم نتائج فحص البيانات. راجعنا {s['records']} سجلاً و{s['questions']} سؤالاً، "
            f"ودرجة جودة البيانات {r.score} من 100.",
            "",
            "أهم ثلاث خطوات قبل التقرير القادم (التفاصيل بالإنجليزية في التقرير المرفق):",
            "",
            *[f"{i}. {a}" for i, a in enumerate(actions, 1)],
            "",
            "المرفقات: تقرير النتائج، وسجل بكل خلية تحتاج مراجعة، وخطة لما يمكن أتمتته.",
            "",
            "لنراجع النتائج معاً في مكالمة قصيرة." + (f" احجزوا الوقت المناسب: {e.call_link}" if e.call_link else ""),
            "",
            "مع التحية،",
            e.sender_name,
        ]
    else:
        greet = f"Hi {first}," if first else "Hello,"
        body = [
            f"**Subject:** Your Data Diagnostic results: {title}",
            "",
            greet,
            "",
            f"Here are the results of your Data Diagnostic. We checked {s['records']} records and "
            f"{s['questions']} questions, and the data health score is {r.score}/100 ({r.verdict.lower()}).",
            "",
            "The three things to fix before your next donor report:",
            "",
            *[f"{i}. {a}" for i, a in enumerate(actions, 1)],
            "",
            "Attached: the findings report, the issues log with every flagged cell, and a plan for what can be automated.",
            "",
            "Let's go through it together on a short call." + (f" Pick a time here: {e.call_link}" if e.call_link else ""),
            "",
            "Best,",
            e.sender_name,
        ]
    to = f"**To:** {e.contact_name} <{e.contact_email}>" if e.contact_email else "**To:** (add the contact's email)"
    return "\n".join([to, *body]) + "\n"


# ---------------------------------------------------------------- invoice
def _invoice_date(e: Engagement) -> date:
    return date.fromisoformat(e.invoice_date) if e.invoice_date else date.today()


def _money(e: Engagement) -> str:
    amount = f"{e.fee:,.0f}" if float(e.fee).is_integer() else f"{e.fee:,.2f}"
    return f"{e.currency} {amount}"


def invoice_html(r: Result, e: Engagement) -> str:
    q = html.escape
    d = _invoice_date(e)
    due = d + timedelta(days=e.due_days)
    number = e.invoice_number or f"DD-{d:%Y%m%d}"
    title = r.config.project or "survey data"
    pay = "".join(f"<p>{q(line)}</p>" for line in (e.payment_instructions or "Payment details follow by email.").splitlines())
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Invoice {q(number)}, {q(e.client)}</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300&family=IBM+Plex+Mono:wght@400&family=Readex+Pro:wght@300;400;500&display=swap" rel="stylesheet">
<style>
:root{{--ink:#092052;--body:#5A6B85;--rule:#D8E1EF;--ground:#F6F8FC;--blue:#0F58E5}}
body{{margin:0;background:#fff;color:var(--ink);font:14px/1.55 'Readex Pro',system-ui,sans-serif}}
main{{max-width:720px;margin:0 auto;padding:48px 32px}}
h1{{font:300 34px/1.1 Fraunces,Georgia,serif;margin:0}}
.mark{{font:500 20px 'Readex Pro';}} .mark b{{color:var(--blue)}}
.top{{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:36px}}
.meta{{color:var(--body);font-size:13px}} .mono{{font-family:'IBM Plex Mono',monospace}}
table{{width:100%;border-collapse:collapse;margin:28px 0}}
th,td{{text-align:left;padding:12px 0;border-bottom:1px solid var(--rule);vertical-align:top}}
th{{font:400 11px 'IBM Plex Mono',monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--body)}}
td.num,th.num{{text-align:right;white-space:nowrap;padding-left:24px}} .total td{{border-bottom:2px solid var(--ink);font-weight:500}}
.box{{background:var(--ground);border-radius:8px;padding:16px 20px;margin-top:24px}}
.box p{{margin:.2em 0}}
@media print{{main{{padding:24px}}}}
</style></head><body><main>
<div class="top"><div><div class="mark">.describe<b>(</b></div><div class="meta">describe.team · {q(e.sender_email)}</div></div>
<div style="text-align:right"><h1>Invoice</h1><div class="meta mono">{q(number)}</div></div></div>
<div class="top"><div><div class="meta">Billed to</div><strong>{q(e.client)}</strong>{f'<br>{q(e.contact_name)}' if e.contact_name else ''}{f'<br>{q(e.contact_email)}' if e.contact_email else ''}</div>
<div style="text-align:right"><div class="meta">Issued <span class="mono">{d:%d %b %Y}</span></div><div class="meta">Due <span class="mono">{due:%d %b %Y}</span></div></div></div>
<table><thead><tr><th>Item</th><th class="num">Amount</th></tr></thead><tbody>
<tr><td><strong>Data Diagnostic, one week</strong><br><span class="meta">{q(title)}: findings report, issues log and automation plan</span></td><td class="num mono">{_money(e)}</td></tr>
<tr class="total"><td>Total</td><td class="num mono">{_money(e)}</td></tr></tbody></table>
<div class="box"><p><strong>How to pay</strong></p>{pay}</div>
<p class="meta" style="margin-top:24px">If you build the Data System with Describe by {(d + timedelta(days=e.system_credit_days)):%d %B %Y}, this amount comes off its price.</p>
</main></body></html>
"""


# ---------------------------------------------------------------- pdf + zip
def _pdf(html_path: Path, pdf_path: Path) -> bool:
    """Print an HTML file to PDF with Playwright, if it is installed. Returns False when it isn't."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.pdf(path=str(pdf_path), format="A4", print_background=True,
                     margin={"top": "12mm", "bottom": "12mm", "left": "10mm", "right": "10mm"})
            b.close()
        return True
    except Exception:  # no browser installed, or offline fonts: the HTML still prints from any browser
        return False


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "client"


def deliver(r: Result, e: Engagement, out_dir: str | Path, pdf: bool = True) -> dict[str, Path]:
    out = Path(out_dir)
    paths = write_all(r, out)
    paths["plan"] = out / "automation-plan.md"
    paths["plan"].write_text(automation_plan(r, e), encoding="utf-8")
    paths["email"] = out / "cover-email.md"
    paths["email"].write_text(cover_email(r, e), encoding="utf-8")
    paths["invoice"] = out / "invoice.html"
    paths["invoice"].write_text(invoice_html(r, e), encoding="utf-8")
    if pdf:
        for key in ("html", "invoice"):
            target = paths[key].with_suffix(".pdf")
            if _pdf(paths[key], target):
                paths[f"{key}_pdf"] = target
    # The zip is what the client receives: not the cover email (it goes in the body) and not the invoice
    # (it goes as its own attachment, so finance can file it).
    client_files = [paths[k] for k in ("html_pdf", "html", "excel", "plan") if k in paths]
    paths["zip"] = out / f"{_slug(e.client)}-data-diagnostic.zip"
    with zipfile.ZipFile(paths["zip"], "w", zipfile.ZIP_DEFLATED) as z:
        for f in client_files:
            z.write(f, f.name)
    return paths
