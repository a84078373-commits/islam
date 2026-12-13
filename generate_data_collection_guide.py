# -*- coding: utf-8 -*-
"""دليل جمع البيانات لمنصة التعريف بالإسلام."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()
RLM = "\u200F"
FONT = "Traditional Arabic"


def _jc(pPr, v):
    for c in list(pPr):
        if c.tag == qn("w:jc"):
            pPr.remove(c)
    e = OxmlElement("w:jc")
    e.set(qn("w:val"), v)
    pPr.append(e)


def _bidi(pPr):
    for c in list(pPr):
        if c.tag == qn("w:bidi"):
            pPr.remove(c)
    e = OxmlElement("w:bidi")
    e.set(qn("w:val"), "1")
    pPr.append(e)


def setup(document):
    s = document.settings.element
    for c in list(s):
        if c.tag == qn("w:themeFontLang"):
            s.remove(c)
    t = OxmlElement("w:themeFontLang")
    t.set(qn("w:val"), "ar-SA")
    t.set(qn("w:eastAsia"), "ar-SA")
    t.set(qn("w:bidi"), "ar-SA")
    s.append(t)
    n = document.styles["Normal"]
    n.font.name = FONT
    n.font.size = Pt(12)
    rPr = n._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    pPr = n._element.get_or_add_pPr()
    _bidi(pPr)
    _jc(pPr, "right")
    for sec in document.sections:
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)
        sec.right_margin = Cm(2.5)
        sec.left_margin = Cm(2.5)
        sp = sec._sectPr
        for c in list(sp):
            if c.tag == qn("w:bidi"):
                sp.remove(c)
        b = OxmlElement("w:bidi")
        b.set(qn("w:val"), "1")
        sp.append(b)


setup(doc)


def font(run, size=14, bold=False, color=None):
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    run.font.name = FONT
    for c in list(rPr):
        if c.tag == qn("w:rtl"):
            rPr.remove(c)
    rtl = OxmlElement("w:rtl")
    rtl.set(qn("w:val"), "1")
    rPr.append(rtl)
    for c in list(rPr):
        if c.tag == qn("w:lang"):
            rPr.remove(c)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "ar-SA")
    lang.set(qn("w:bidi"), "ar-SA")
    rPr.append(lang)


def rtl(p, align="right"):
    pPr = p._p.get_or_add_pPr()
    _bidi(pPr)
    _jc(pPr, align)


def H(text, level=1):
    p = doc.add_paragraph()
    rtl(p, "center" if level == 0 else "right")
    sizes = {0: 22, 1: 17, 2: 14, 3: 12.5}
    colors = {
        0: RGBColor(0x0B, 0x3D, 0x2E),
        1: RGBColor(0x0B, 0x3D, 0x2E),
        2: RGBColor(0x1A, 0x5C, 0x45),
        3: RGBColor(0x2E, 0x6B, 0x54),
    }
    r = p.add_run(RLM + text)
    font(r, sizes.get(level, 13), True, colors.get(level))
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)


def P(text, bold=False, size=12.5, center=False):
    p = doc.add_paragraph()
    rtl(p, "center" if center else "right")
    r = p.add_run(RLM + text)
    font(r, size, bold)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.3


def B(text):
    p = doc.add_paragraph()
    rtl(p)
    r = p.add_run(f"{RLM}• {text}")
    font(r, 12)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.right_indent = Cm(0.35)


def N(text, n):
    p = doc.add_paragraph()
    rtl(p)
    ar = str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    r = p.add_run(f"{RLM}{ar}. {text}")
    font(r, 12)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.right_indent = Cm(0.35)


def HR():
    p = doc.add_paragraph()
    rtl(p)
    pPr = p._p.get_or_add_pPr()
    bd = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), "10")
    b.set(qn("w:space"), "1")
    b.set(qn("w:color"), "0B3D2E")
    bd.append(b)
    pPr.append(bd)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:fill"), color)
    sh.set(qn("w:val"), "clear")
    tcPr.append(sh)


def cell(c, text, bold=False, size=10.5, center=False, white=False):
    c.text = ""
    p = c.paragraphs[0]
    rtl(p, "center" if center else "right")
    r = p.add_run(RLM + text)
    font(r, size, bold, RGBColor(255, 255, 255) if white else None)


def T(headers, rows, color="0B3D2E"):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    tblPr = table._tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        table._tbl.insert(0, tblPr)
    for c in list(tblPr):
        if c.tag == qn("w:bidiVisual"):
            tblPr.remove(c)
    bv = OxmlElement("w:bidiVisual")
    bv.set(qn("w:val"), "1")
    tblPr.append(bv)
    for i, h in enumerate(headers):
        cell(table.rows[0].cells[i], h, True, 10.5, True, True)
        shade(table.rows[0].cells[i], color)
    for row in rows:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cell(cells[i], v, i == 0, 10.5)
    doc.add_paragraph()


# غلاف
for _ in range(2):
    doc.add_paragraph()
H("دليل جمع البيانات", 0)
P("كيف نجمع بيانات منصة التعريف بالإسلام؟", bold=True, size=18, center=True)
P("شرح عملي مبسّط: ماذا نجمع؟ من أين؟ وكيف خطوة بخطوة؟", size=12, center=True)
HR()
P("للتدريب الداخلي وفريق المحتوى — الإصدار 1.0", bold=True, size=13, center=True)

doc.add_page_break()

H("المحتويات", 1)
for t in [
    "1) الفكرة أولاً: لماذا نجمع البيانات؟",
    "2) ماذا نجمع؟ وماذا نتجاهل؟",
    "3) أنواع البيانات الأربعة",
    "4) من أين نجيب البيانات؟",
    "5) خطوات الجمع العملية (Workflow)",
    "6) كيف نجمع الفيديوهات والمناظرات؟",
    "7) كيف نحوّل الفيديو إلى بيانات تدريب؟",
    "8) كيف نبني بنك الأسئلة والأجوبة؟",
    "9) جدول تسجيل كل مصدر (Template)",
    "10) خطة جمع لأول 30 يوماً",
    "11) أخطاء شائعة تجنّبها",
]:
    P(t)

doc.add_page_break()

H("1) الفكرة أولاً: لماذا نجمع البيانات؟", 1)
P(
    "النموذج الذكي لا «يفهم الإسلام» من فراغ. نحتاج بيانات حتى:",
    bold=True,
)
B("يعرف كيف يعرّف بالإسلام بأسلوب هادئ.")
B("يرد على الشبهات العامة الشائعة.")
B("يشرح الأساسيات بوضوح.")
B("يعرف متى يقول: خارج السياق، ويفتح تذكرة لداعية.")

P(
    "مهم: الكمية الكبيرة بلا فلترة تضرّنا. نريد بيانات داخل نطاق المنتج فقط "
    "(تعريف + إقناع + أساسيات) — لا موسوعة فقهية خلافية."
)

H("2) ماذا نجمع؟ وماذا نتجاهل؟", 1)
T(
    ["نجمع", "لا نجمع / نؤجّل"],
    [
        ("تعريف بالإسلام لغير المسلمين", "خلافات مذهبية تفصيلية"),
        ("شبهات عامة شائعة وردودها المبسّطة", "فتاوى شخصية ونوازل معقدة"),
        ("أساسيات: أركان، طهارة مبسطة، صلاة أولية", "جدل طائفي أو سياسي"),
        ("حوارات وأسئلة/أجوبة مع غير مسلمين", "مقاطع أسلوبها عدائي أو غير مناسب للشات"),
        ("أمثلة «خارج السياق» و«افتح تذكرة»", "مصادر بلا حق استخدام واضح"),
    ],
)

H("3) أنواع البيانات الأربعة", 1)
T(
    ["النوع", "شكله", "فائدته"],
    [
        ("1) معرفة للبحث RAG", "مقاطع نصية مفهرسة من دروس/كتب مبسّطة", "يرجع لها الشات وقت الإجابة"),
        ("2) أمثلة تدريب SFT", "سؤال → جواب مثالي داخل النطاق", "يعلّم الأسلوب والحدود"),
        ("3) أمثلة خارج النطاق", "سؤال فقهي عميق → رد تحويل", "يمنع الفتوى الآلية"),
        ("4) بيانات تقييم", "أسئلة اختبار بجواب مرجعي", "نقيس الجودة قبل الإطلاق"),
    ],
    "1A5C45",
)

P(
    "قاعدة سهلة: ابدأ بالنوع 2 و 3 و 4 ولو بأعداد صغيرة، "
    "بالتوازي مع جمع فيديوهات للنوع 1."
)

H("4) من أين نجيب البيانات؟", 1)
N("دليل الشخصيات عندكم (33 داعية) في ملف dawah_sources.pdf — نقطة البداية.", 1)
N("قنوات يوتيوب الرسمية / المعتمدة بعد التأكد من الحقوق.", 2)
N("مكتبات مثل مواد Sapience أو أرشيفات مرئية — بعد الاتفاق.", 3)
N("إنتاج داخلي: فريق المحتوى يكتب أجوبة تعريف وشبهات وأساسيات.", 4)
N("كتب ومقدمات ميسّرة مرخّصة (ليست متوناً خلافية ثقيلة).", 5)
N("لاحقاً: محادثات حقيقية بعد الإطلاق (بموافقة وسياسة خصوصية) لتحسين الجودة.", 6)

H("5) خطوات الجمع العملية (Workflow)", 1)
P("اشتغلوا بهذا الترتيب دائماً:", bold=True)
N("اختيار المصدر: هل يخدم التعريف/الشبهة/الأساسيات؟", 1)
N("فحص الحقوق: هل يجوز الحفظ؟ التفريغ؟ التدريب؟", 2)
N("التسجيل في الجدول: عنوان، رابط، شخصية، لغة، مدة، حالة.", 3)
N("التصنيف المبدئي: تعريف / شبهة / أساسيات / غير مناسب.", 4)
N("التحميل أو الأرشفة في مخزن آمن إن كان مرخّصاً.", 5)
N("التفريغ (إن فيديو) ثم تصحيح النص.", 6)
N("الفلترة النهائية: داخل النطاق أم يُستبعد من إجابات الشات؟", 7)
N("الاعتماد من مراجع محتوى.", 8)
N("الدخول لقاعدة المعرفة أو بنك أمثلة التدريب.", 9)

doc.add_page_break()

H("6) كيف نجمع الفيديوهات والمناظرات؟", 1)
P("حسب دليل المصادر عندكم: ابدأ بالمناظرات الكاملة، ثم الأسئلة والأجوبة، ثم المحاضرات.", bold=True)

H("6.1 لكل شخصية (مثال: أحمد ديدات / ذاكر نايك)", 2)
N("ابحث عن القناة الرسمية أو الأرشيف الموثوق.", 1)
N("اجمع قائمة تسجيلات مرشّحة (لا تفرّغ كل شيء فوراً).", 2)
N("سجّل لكل فيديو: العنوان، الرابط، التاريخ، المدة، اللغة.", 3)
N("إن كان فيه أسئلة: سجّل توقيت السؤال والجواب إن أمكن.", 4)
N("احذف التكرار ونسخ الجودة الرديئة.", 5)
N("حدّد أولوية: الأفضل للشات هو Q&A الهادئ ثم محاضرة تعريفية، والمناظرة الحادة بحذر.", 6)

H("6.2 أولوية الجمع المقترحة (حتى لا تتوه)", 2)
T(
    ["الأولوية", "المحتوى", "لماذا؟"],
    [
        ("أ", "أسئلة وأجوبة مع غير مسلمين", "أقرب لشكل الشات"),
        ("ب", "محاضرات تعريفية قصيرة/واضحة", "أساسيات وتعريف"),
        ("ج", "ردود شبهات عامة بهدوء", "بنك الشبهات"),
        ("د", "مناظرات كاملة", "مفيدة لكن تحتاج فلترة أسلوبية قوية"),
    ],
    "1A5C45",
)

H("6.3 تنبيه الحقوق", 2)
P(
    "قبل النسخ أو التفريغ الجماعي: راجع الحقوق أو خذ موافقة. "
    "الروابط المكتشفة في البحث قد تكون استكشافية وليست ترخيصاً."
)

H("7) كيف نحوّل الفيديو إلى بيانات تدريب؟", 1)
T(
    ["الخطوة", "ماذا تفعل؟", "المخرج"],
    [
        ("1", "حفظ الفيديو المرخّص", "ملف في المخزن"),
        ("2", "استخراج الصوت", "ملف صوت"),
        ("3", "تفريغ ASR (مثل Whisper)", "نص + زمن"),
        ("4", "تصحيح الأسماء والمصطلحات", "نص نظيف"),
        ("5", "تقطيع إلى مقاطع قصيرة فكرتها واحدة", "Chunks"),
        ("6", "وسم المقطع: تعريف/شبهة/أساسيات/استبعاد", "Metadata"),
        ("7أ", "إن مناسب للإجابة: فهرسة RAG", "معرفة قابلة للاسترجاع"),
        ("7ب", "صياغة سؤال وجواب من المقطع", "مثال SFT"),
    ],
)

P(
    "الفيديو لا يُرمى داخل النموذج كما هو. يتحول إلى نص مفهرس + أمثلة سؤال/جواب.",
    bold=True,
)

H("8) كيف نبني بنك الأسئلة والأجوبة؟", 1)
P("هذا أهم نوع بيانات للبداية، ويمكن بناؤه حتى قبل تفريغ مئات الساعات.")

H("8.1 شكل المثال الواحد", 2)
P("سؤال المستخدم: Why do Muslims pray 5 times a day?")
P("نوع السؤال: أساسيات")
P("الجواب المختصر المهذب: ...")
P("هل يحتاج مصدر؟ نعم/لا")
P("هل خارج النطاق؟ لا")
P("هل نقترح تذكرة؟ لا")

H("8.2 كم نحتاج في البداية؟", 2)
T(
    ["البنك", "العدد المبدئي", "من يعدّه؟"],
    [
        ("تعريف وإقناع", "100–200", "فريق محتوى"),
        ("شبهات عامة", "100–200", "محتوى + مراجعة"),
        ("أساسيات", "100–200", "محتوى"),
        ("خارج السياق", "100+", "محتوى + منتج"),
        ("افتح تذكرة", "50+", "منتج + دعاة"),
        ("اختبار تقييم", "100–200", "جودة"),
    ],
    "1A5C45",
)

H("8.3 طريقة سريعة للإنتاج", 2)
N("خذ سؤالاً حقيقياً شائعاً من غير مسلمين.", 1)
N("اكتب جواباً قصيراً (5–10 أسطر).", 2)
N("راجعه شخص ثانٍ: هل لطيفاً؟ هل داخل النطاق؟ هل واضح؟", 3)
N("أضفه للجدول المعتمد.", 4)

doc.add_page_break()

H("9) جدول تسجيل كل مصدر (Template)", 1)
P("انسخوا هذه الأعمدة في Excel / Google Sheet:")
T(
    ["الحقل", "مثال"],
    [
        ("رقم المصدر", "VID-001"),
        ("الشخصية", "Zakir Naik"),
        ("العنوان", "Q&A on concept of God"),
        ("الرابط", "https://..."),
        ("اللغة", "English"),
        ("المدة", "42:10"),
        ("النوع", "Q&A"),
        ("الأولوية", "أ"),
        ("حالة الحقوق", "قيد المراجعة / مسموح / مرفوض"),
        ("حالة الجمع", "مرصود / محمّل / مفرّغ / مصحح / معتمد"),
        ("تصنيف النطاق", "تعريف / شبهة / أساسيات / استبعاد"),
        ("ملاحظات", "أسلوب هادئ ومناسب للشات"),
        ("المسؤول", "اسم الموظف"),
    ],
)

H("10) خطة جمع لأول 30 يوماً", 1)
T(
    ["الأسبوع", "ماذا تعملون؟"],
    [
        ("1", "تثبيت سياسة النطاق + إنشاء شيت المصادر + اختيار 5 شخصيات أولوية من الـ 33"),
        ("2", "رصد 50–100 فيديو مرشّح + بدء كتابة 50 سؤال/جواب يدوياً"),
        ("3", "تفريغ وتصحيح 10–20 ساعة من أفضل Q&A + رفع بنك الأسئلة إلى 150"),
        ("4", "فهرسة المقاطع المعتمدة + تجهيز 50 مثال خارج السياق + تقرير الجودة الأول"),
    ],
    "1A5C45",
)

P("شخصيات مقترحة للبداية (مثال عملي):", bold=True)
B("ذات انتشار حواري مع غير المسلمين بالإنجليزية أولاً.")
B("ثم مواد عربية تعريفية مبسّطة إن لزم للإدارة/المراجعة.")
B("لا تبدأوا بالـ 33 دفعة واحدة — ابدأوا بـ 5 ثم توسّعوا.")

H("11) أخطاء شائعة تجنّبها", 1)
B("جمع كل شيء بلا فلترة نطاق.")
B("تفريغ قبل التأكد من الحقوق.")
B("الاعتماد على المناظرات الحادة كأسلوب افتراضي للشات.")
B("إدخال فقه خلافي عميق «لأن المصدر قوي».")
B("إهمال بنك خارج السياق — بدونه الشات يتمدّد ويصير مفتياً.")
B("انتظار آلاف الساعات قبل كتابة أول 100 سؤال وجواب.")

HR()
H("خلاصة سريعة تذكّرها", 1)
P(
    "اجمع قليلًا لكن نظيفاً وداخل النطاق. "
    "ابدأ ببنك أسئلة وأجوبة يدوي + أفضل جلسات Q&A. "
    "حوّل الفيديو إلى نص مصحح وموسوم. "
    "كل مصدر بلا حقوق أو خارج الهدف = لا يدخل إجابات الشات.",
    bold=True,
)

P("— نهاية دليل جمع البيانات —", center=True, bold=True)

out = r"C:\Users\Administrator\Desktop\islam\دليل_جمع_البيانات_للمنصة_v1.docx"
doc.save(out)
print("SAVED", out)
