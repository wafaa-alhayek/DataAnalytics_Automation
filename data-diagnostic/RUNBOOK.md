# Running a paid Data Diagnostic, start to finish

From "yes" on the free call to the fee credited against the system. Claude can
do every step marked **(Claude)** from the cloud; steps marked **(you)** need
a person.

## 1. Intake, day 0

1. **(Claude)** Copy `engagements/example.yaml` to `engagements/<client>.yaml`
   and fill in client, contact, language, fee and invoice number.
2. **(Claude)** Draft the intake email in Gmail (text below), in the client's
   language. **(you)** Send it.
3. **(you)** Hold the 30-minute kick-off call. Note the indicators they report,
   the breakdowns donors ask for (sex, governorate, age group) and the next
   report date.

**Intake email (English)**

> Thank you for choosing the Data Diagnostic. To start, please send:
> 1. The survey export: in KoboToolbox, Data > Downloads, format XLS, "XML values and headers", with "Include groups in headers" ticked. Google Forms: Responses > Download (.csv). Excel: the file as you use it.
> 2. The questionnaire (the XLSForm or a PDF), and the list of indicators in your next donor report.
> 3. Fieldwork start and end dates.
>
> If the file has names, phone numbers or ID numbers, you can delete those columns first. We only need the beneficiary or household code. Everything is deleted after delivery.

**رسالة البدء (بالعربية)**

> شكراً لاختياركم فحص البيانات. للبدء نرجو إرسال:
> ١. ملف البيانات: من KoboToolbox عبر Data > Downloads بصيغة XLS مع "XML values and headers" وتفعيل "Include groups in headers". من Google Forms: الردود > تنزيل (.csv). أو ملف Excel كما تستخدمونه.
> ٢. الاستبيان (ملف XLSForm أو PDF) وقائمة المؤشرات في تقرير المانح القادم.
> ٣. تاريخ بداية ونهاية جمع البيانات.
>
> إذا احتوى الملف على أسماء أو أرقام هواتف أو أرقام هويات، يمكنكم حذف هذه الأعمدة قبل الإرسال، فنحتاج فقط رمز المستفيد أو الأسرة. نحذف كل البيانات بعد التسليم.

## 2. Settings, day 1

**(Claude)** Copy `configs/example-kobo-household.yaml` to
`configs/<client>.yaml`. Fill in the agreed answer options (`codes`) from the
questionnaire, number `ranges`, fieldwork `dates`, the `indicators` and their
`disaggregate_by`, and any contradiction `rules`. Every key is optional, so a
first pass with no settings already works:

```bash
python -m diagnostic run export.xlsx --out reports/<client>-first-look
```

## 3. Checks and delivery, days 2 to 4

```bash
python -m diagnostic deliver export.xlsx \
  --config configs/<client>.yaml \
  --engagement engagements/<client>.yaml \
  --out deliveries/<client>
```

This writes the findings report (HTML and PDF), the issues log, the automation
plan, the cover email, the invoice (HTML and PDF) and one zip for the client.
The PDFs need Playwright and Chromium (`pip install playwright && python -m
playwright install chromium`). Without them, open the HTML and print to PDF.

**(Claude)** Read the findings against the questionnaire before anything goes
out. A blank that follows a skip rule, or a "duplicate" that is really a
repeat visit, gets a settings fix and a re-run, not a finding.

## 4. Hand-over, day 5

1. **(Claude)** Create a Gmail draft from wafa@describe.team: the text of
   `cover-email.md` as the body, with the zip and `invoice.pdf` attached.
2. **(you)** Check it and send it. Hold the results call.
3. **(Claude)** Add the client to the pipeline as "Diagnostic delivered" with
   the credit deadline from `automation-plan.md`, and set a reminder a week
   before it.

## 5. Afterwards

- **Paid:** mark the invoice paid in the pipeline.
- **System:** if they go ahead before the credit deadline, take the fee off
  the system price.
- **Delete the data:** remove the export and `deliveries/<client>/` from every
  machine and Drive folder, and tell the client it's done.
- **Ask:** for a one-line quote for the website, with their permission and
  without any of their data.
