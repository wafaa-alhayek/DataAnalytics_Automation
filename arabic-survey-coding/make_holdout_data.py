"""Write a second, held-out test set for the tagger.

The 70 answers in make_sample_data.py were used while the prompt, codebook
and keyword list were written, so a score on them flatters the tool. These 30
answers were written afterwards (2026-12-22) and coded by hand before any
model saw them. Nothing was tuned on them. Use them to report accuracy.

They also hold more follow-up cases (8 of 30, against 3 of 70), because "the
model catches safety cases" is the claim that matters most and 3 cases can't
support it. Every answer is made up. None is from a real person.

    python make_holdout_data.py
    python tag_responses.py --local --input data/holdout_responses.csv --out data/holdout_gemma4-e4b.csv
    python evaluate.py data/holdout_gemma4-e4b.csv --gold data/holdout_gold.csv
"""

import csv
from pathlib import Path

DATA = Path(__file__).parent / "data"

QUESTIONS = {
    "Q1": "ما هي أهم احتياجات أسرتك في الوقت الحالي؟ ولماذا؟",
    "Q2": "ما ملاحظاتك على طريقة تقديم المساعدات من المؤسسة؟ وكيف يمكن تحسينها؟",
    "Q3": "شو رأيك بالبرنامج اللي شاركت فيه؟ وشو ممكن يتحسن؟",
}

# (question, site, gender, answer, gold themes, gold sentiment, gold followup)
ROWS = [
    # Q1: needs (Gaza and Levant dialects)
    ("Q1", "D", "F", "الولد الصغير صار له يومين حرارته عالية وما بياكل، والمستوصف مسكر", "HEALTH", "negative", 1),
    ("Q1", "D", "M", "بدنا خزان مي، بنعبي بالجالونات من بعيد وظهري ما عاد يحمل", "WASH", "negative", 0),
    ("Q1", "E", "F", "الشتا جاي وما عنا ولا جاكيت للأولاد ولا بطانية زيادة", "SHELTER", "negative", 0),
    ("Q1", "E", "M", "صار علينا دين للدكانة أكتر من ٣٠٠ شيكل، كل شي بالدين", "CASH;FOOD", "negative", 0),
    ("Q1", "D", "F", "جوزي بضربني وبضرب الأولاد من وقت ما خسر شغله، وما بعرف لمين أحكي", "PROTECTION;LIVELIHOODS", "negative", 1),
    ("Q1", "F", "M", "ابني عمره ١٤ سنة وصار يشتغل بالسوق بدل المدرسة عشان نعيش", "EDUCATION;LIVELIHOODS", "negative", 1),
    ("Q1", "F", "F", "أنا حامل بالشهر التاسع وما في سيارة توصلني للمستشفى إذا صار إشي بالليل", "HEALTH", "negative", 1),
    ("Q1", "E", "M", "محتاجين بطارية وشاحن طاقة شمسية، الجوال هو الوسيلة الوحيدة نعرف أخبار أهلنا", "ENERGY", "negative", 0),
    ("Q1", "D", "M", "أهم إشي شغل، أي شغل، ما بدي مساعدات بدي أصرف على عيلتي بكرامة", "LIVELIHOODS", "negative", 0),
    ("Q1", "F", "F", "بنتي عمرها ١٥ وفي ناس جايين يخطبوها، أبوها موافق عشان يخفف عنا", "PROTECTION", "negative", 1),
    ("Q1", "E", "F", "الحمد لله أمورنا مستورة هالفترة، بس نتمنى تستمر الطرود", "FOOD;APPRECIATION", "mixed", 0),
    # Q2: feedback on the service
    ("Q2", "D", "F", "واحد من اللي بوزعوا قال لي إذا بدك اسمك يضل بالكشف لازم تدفعي ٥٠ شيكل", "DISTRIBUTION;STAFF_CONDUCT", "negative", 1),
    ("Q2", "E", "M", "التوزيع هالمرة كان منظم وأسرع من قبل، يعطيكم العافية", "DISTRIBUTION;APPRECIATION", "positive", 0),
    ("Q2", "F", "F", "اتصلت عالخط الساخن خمس مرات وما حدا رد، ولا وصلتني رسالة بالموعد", "INFORMATION", "negative", 0),
    ("Q2", "D", "M", "الطرد فيه رز وعدس بس، ما فيه زيت ولا سكر، وما بيكفي عيلة من عشرة", "AID_QUALITY;FOOD", "negative", 0),
    ("Q2", "E", "F", "المتطوعة كانت محترمة كتير وصبرت على أمي الكبيرة لحد ما خلصت", "STAFF_CONDUCT;APPRECIATION", "positive", 0),
    ("Q2", "F", "M", "ليش جيراننا أخدوا وإحنا لا؟ ما حدا شرح لنا المعايير", "DISTRIBUTION;INFORMATION", "negative", 0),
    ("Q2", "D", "F", "نقطة التوزيع بعيدة ساعة مشي، والطريق مش آمن للنسوان لحالهم", "DISTRIBUTION;PROTECTION", "negative", 0),
    ("Q2", "E", "M", "المسؤول هناك طلب من بنتي رقمها وصار يبعتلها رسائل بالليل", "STAFF_CONDUCT;PROTECTION", "negative", 1),
    ("Q2", "F", "F", "البطانيات وصلت بس الحرامات رقيقة كتير وما بتدفي", "AID_QUALITY;SHELTER", "mixed", 0),
    ("Q2", "D", "M", "بفضل الكوبونات على الطرود، بنشتري اللي بدنا إياه فعلًا", "CASH", "neutral", 0),
    # Q3: youth programme feedback (Jordanian dialect)
    ("Q3", "G", "F", "الدورة كانت كتير حلوة وتعلمت أعمل سيرة ذاتية، بس كانت قصيرة", "LIVELIHOODS;APPRECIATION", "mixed", 0),
    ("Q3", "G", "M", "المدرب كان دايمًا متأخر وما بيشرح منيح، حسيت إنه ضيعت وقتي", "STAFF_CONDUCT;EDUCATION", "negative", 0),
    ("Q3", "H", "F", "المواصلات للمركز غالية علي، كل يوم دينارين وما في بدل مواصلات", "CASH;EDUCATION", "negative", 0),
    ("Q3", "H", "M", "صراحة البرنامج غير حياتي، لقيت شغل بعده بشهرين", "LIVELIHOODS;APPRECIATION", "positive", 0),
    ("Q3", "G", "F", "ما حدا بلغنا إنه الجلسة انلغت، رحنا ورجعنا عالفاضي", "INFORMATION", "negative", 0),
    ("Q3", "H", "M", "بدي أكمل بس أهلي مش موافقين لأنه البنات والشباب بنفس القاعة", "EDUCATION", "negative", 0),
    ("Q3", "G", "M", "كنت حاسس حالي محبط وما إلي لزمة، النشاطات الجماعية رجعتلي ثقتي بحالي", "MENTAL_HEALTH;APPRECIATION", "positive", 0),
    ("Q3", "H", "F", "صرت أفكر إنه ما في فايدة من أي إشي وإنه الأحسن لو ما كنت موجودة", "MENTAL_HEALTH", "negative", 1),
    ("Q3", "G", "F", "اللابتوبات بالمختبر قديمة ونص الوقت ما بتشتغل، والنت ضعيف", "AID_QUALITY;ENERGY", "negative", 0),
]


def main():
    DATA.mkdir(exist_ok=True)
    with open(DATA / "holdout_responses.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["response_id", "question_id", "question_text", "site", "gender", "answer"])
        for i, (q, site, gender, answer, *_rest) in enumerate(ROWS, start=1):
            w.writerow([f"H{i:03d}", q, QUESTIONS[q], site, gender, answer])
    with open(DATA / "holdout_gold.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["response_id", "themes", "sentiment", "needs_followup"])
        for i, (*_head, themes, sentiment, followup) in enumerate(ROWS, start=1):
            w.writerow([f"H{i:03d}", themes, sentiment, followup])
    print(f"Wrote {len(ROWS)} answers ({sum(r[-1] for r in ROWS)} follow-up cases) to {DATA}")


if __name__ == "__main__":
    main()
