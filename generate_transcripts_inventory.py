# -*- coding: utf-8 -*-
"""جرد استطلاعي لتفريغات قائمة الـ 33 داعية/شيخ الموجودة على الإنترنت."""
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
        sec.right_margin = Cm(2.4)
        sec.left_margin = Cm(2.4)
        sp = sec._sectPr
        for c in list(sp):
            if c.tag == qn("w:bidi"):
                sp.remove(c)
        b = OxmlElement("w:bidi")
        b.set(qn("w:val"), "1")
        sp.append(b)


setup(doc)


def font(run, size=12, bold=False, color=None):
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


def rtl(p, align="right"):
    pPr = p._p.get_or_add_pPr()
    _bidi(pPr)
    _jc(pPr, align)


def H(text, level=1):
    p = doc.add_paragraph()
    rtl(p, "center" if level == 0 else "right")
    sizes = {0: 20, 1: 16, 2: 13.5}
    colors = {0: RGBColor(0x0B, 0x3D, 0x2E), 1: RGBColor(0x0B, 0x3D, 0x2E), 2: RGBColor(0x1A, 0x5C, 0x45)}
    r = p.add_run(RLM + text)
    font(r, sizes.get(level, 13), True, colors.get(level))
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(5)


def P(text, bold=False, size=12, center=False):
    p = doc.add_paragraph()
    rtl(p, "center" if center else "right")
    r = p.add_run(RLM + text)
    font(r, size, bold)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3


def B(text):
    p = doc.add_paragraph()
    rtl(p)
    r = p.add_run(f"{RLM}• {text}")
    font(r, 11.5)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.right_indent = Cm(0.3)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:fill"), color)
    sh.set(qn("w:val"), "clear")
    tcPr.append(sh)


def cell(c, text, bold=False, size=10, center=False, white=False):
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
        cell(table.rows[0].cells[i], h, True, 10, True, True)
        shade(table.rows[0].cells[i], color)
    for row in rows:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cell(cells[i], v, i == 0, 9.5)
    doc.add_paragraph()


# غلاف
for _ in range(2):
    doc.add_paragraph()
H("جرد استطلاعي لتفريغات قائمة الدعاة", 0)
P("الـ 33 شخصية من دليل مصادر المحتوى الدعوي", bold=True, size=16, center=True)
P("ماذا يوجد على الإنترنت من نصوص/تفريغات؟ وكم تقريباً لكل شخص؟", size=12, center=True)
P("تاريخ المسح: ديسمبر 2026 | ليس حصرًا مطلقًا لكل الإنترنت", size=11, center=True)

doc.add_page_break()

H("١) تنبيه مهم قبل الأرقام", 1)
P(
    "لا يمكن لأي بحث بشري/آلي أن يجزم بأنه «جمع كل تفريغات الإنترنت» بلا استثناء. "
    "هذا الملف = مسح استطلاعي لمصادر معروفة ومرصودة علناً حتى تاريخه.",
    bold=True,
)
B("يفرّق بين: تفريغ بشري مراجع، تفريغ آلي (AI/CAPTIONS)، ومجرد صوت بدون نص.")
B("الأرقام تقديرية أو معلنة من المواقع؛ وقد تزيد/تنقص يومياً.")
B("وجود تفريغ لا يعني تلقائياً حق التدريب أو إعادة النشر — راجع الترخيص.")
B("كثير من منصات مثل Muslim Central / YouTube تقدّم نصوصاً آلية غير مراجعة.")

H("٢) أهم منصات التفريغ المرصودة", 1)
T(
    ["المنصة", "ماذا تقدّم؟", "ملاحظات"],
    [
        ("zakirnaik.com / Al Hidaayah", "تفريغات فيديو رسمية لد. ذاكر نايك", "مصدر منظم للتحميل"),
        ("Internet Archive", "حزم تفريغات ووثائق قديمة", "مفتوح للتحميل غالباً"),
        ("ahmed-deedat.com", "أرشيف ديدات + نصوص آلية لبعض المناظرات", "251 محاضرة/مناظرة مرصودة"),
        ("IlmPro", "آلاف التفريغات العربية (غالباً آلية)", "عثمان الخميس / أحمد السيد / شاهين التاعب..."),
        ("IslamWeb Audio", "محاضرات مفرغة جزئياً", "عثمان الخميس: 107 مواد مذكورة"),
        ("Muslim Central", "صوتيات + AI Transcript واسعة", "نايك ~1696 مقطع صوتي مع نصوص آلية"),
        ("باحث / baheth", "تفريغات PDF لبعض الحلقات", "إياد قنيبي / هيثم طلعت أمثلة"),
        ("islamicrevival.github.io", "ملخصات/تفريغات لندوات Sapience", "محدودة لكن مفيدة"),
        ("Reasonable Faith وغيره", "تفريغات مناظرات شبير علي", "مناظرات أكاديمية"),
    ],
    "1A5C45",
)

H("٣) جدول الـ 33 شخصية — العدد التقريبي والمصادر", 1)
P(
    "عمود «تفريغات مرصودة»: ما وُجد بوضوح كنص/تفريغ. "
    "عمود «محتوى صوتي/مرئي كبير»: يدل على إمكانية التفريغ لاحقاً حتى لو النص غير منشور كاملاً.",
)

rows = [
    (
        "1 أحمد ديدات",
        "عشرات النصوص/التفريغات الآلية + بعض المناظرات مكتوبة",
        "الأرشيف الرسمي: 251 محاضرة/مناظرة + 17 مناظرة كبرى؛ Internet Archive: 150+ صوت؛ نص مكتوب شهير لمناظرة Josh McDowell؛ صفحات الأرشيف تعرض Auto transcript",
        "https://ahmed-deedat.com",
    ),
    (
        "2 ذاكر نايك",
        "عشرات التفريغات الرسمية + حزم أرشيف (≥15–40 ملفاً معروفة) + نصوص آلية كثيرة",
        "zakirnaik.com (Video Transcripts) + Al Hidaayah؛ Archive.org: Dr Zakir Naik lecture transcripts؛ Muslim Central: ~1696 حلقة صوتية مع AI Transcript",
        "https://zakirnaik.com / https://archive.org/details/DrZakirNaikLectureTranscripts",
    ),
    (
        "3 منقذ السقار",
        "قليلة كتفريغات مستقلة منشورة بشكل مجمع",
        "يغلب الصوت/المرئي؛ يُنصح بالجمع عبر التفريغ الذاتي من المحاضرات/المناظرات",
        "بحث يوتيوب + مواقع دعوية",
    ),
    (
        "4 حمزة تزورتزس",
        "عدة تفريغات/ملخصات ندوات (آحاد إلى عشرات)",
        "islamicrevival + Muslim Central + ندوات Sapience؛ لا يوجد أرشيف تفريغ رسمي ضخم معلن",
        "https://islamicrevival.github.io/sapience/",
    ),
    (
        "5 محمد حجاب",
        "عدة إلى عشرات (نصوص آلية + ملخصات)",
        "Sapience / Muslim Central / YouTube captions؛ سلسلة Sapient Thoughts فيها نصوص ظاهرة على بعض الصفحات",
        "قنوات Sapience + Muslim Central",
    ),
    (
        "6 محمد علي (Muslim Lantern)",
        "قليلة كأرشيف تفريغ مجمّع",
        "محتوى حواري كبير مرئياً؛ التفريغات الجاهزة المجمعّة نادرة → أولوية تفريغ ذاتي",
        "يوتيوب",
    ),
    (
        "7 عثمان بن فاروق",
        "قليلة مجمّعة",
        "دعوة ميدانية كثيرة بالصوت/الفيديو؛ التفريغات النصية المنشورة محدودة نسبياً",
        "يوتيوب",
    ),
    (
        "8 سامي عامري",
        "بعض التفريغات/الكتب أقرب من تفريغات صوتية مجمعة",
        "مواد مكتوبة أقوى حضوراً من أرشيف تفريغ محاضرات مفتوح ضخم",
        "مواقع المؤلف + يوتيوب",
    ),
    (
        "9 هيثم طلعت",
        "عدة تفريغات منشورة (باحث وغيرها) + محتمل أكثر",
        "مثال: لقاءات مفرغة على baheth؛ لا يظهر أرشيف IlmPro ضخم باسمه في المسح الحالي",
        "https://baheth.ieasybooks.com",
    ),
    (
        "10 عدنان رشيد",
        "عدة إلى عشرات (آلية غالباً)",
        "ندوات Sapience ومقاطع مناظرات بنصوص آلية على المنصات",
        "Sapience / YouTube / Muslim Central",
    ),
    (
        "11 جمال بدوي",
        "بعض المحاضرات المفرغة/الملخصة",
        "أرشيفات دعوية قديمة ومواقع محاضرات؛ ليس أرشيف تفريغ ضخم موحد",
        "مواقع إسلامية أرشيفية",
    ),
    (
        "12 صبور أحمد",
        "عدة تفريغات/ملخصات",
        "Sapience + Muslim Central؛ مثل نقاشات Free Will مع نصوص ظاهرة",
        "muslimcentral.com",
    ),
    (
        "13 يوسف إستس",
        "عشرات محتملة عبر AI Transcripts",
        "Muslim Central فيه حلقات بنصوص آلية؛ Al Hidaayah يذكره ضمن المتحدثين",
        "muslimcentral.com/audio/",
    ),
    (
        "14 بلال فيلبس",
        "عدة إلى عشرات (نصوص محاضرات/ملفات)",
        "islamiclectures.us أرشيف صوتي كبير؛ بعض نصوص/PDF لمحاضرات مثل Why were we created",
        "https://www.islamiclectures.us/BP.html",
    ),
    (
        "15 هاشم (Speakers Corner)",
        "قليلة مجمّعة كنص",
        "مناظرات كثيرة مرئياً؛ التفريغ النصي المجمع نادر → تفريغ ذاتي",
        "يوتيوب",
    ),
    (
        "16 منصور (Speakers Corner)",
        "قليلة مجمّعة كنص",
        "مثل هاشم: محتوى مرئي ضخم ونص مجمّع محدود",
        "يوتيوب",
    ),
    (
        "17 فهد تسليم",
        "عدة",
        "مواد Sapience (مثل براهين وجود الله)؛ التفريغات الجاهزة محدودة نسبياً",
        "Sapience Institute",
    ),
    (
        "18 عثمان لطيف",
        "عدة",
        "ندوات مشتركة Sapience؛ لا أرشيف تفريغ ضخم مستقل ظاهر",
        "Sapience Institute",
    ),
    (
        "19 عثمان الخميس",
        "~880 تفريغ درس على IlmPro + مواد مفرغة على إسلام ويب",
        "IlmPro يعلن ~880 درساً؛ IslamWeb يذكر 107 مواد في صفحته (منها مفرغة)",
        "https://www.ilmpro.com/transcripts/speaker/عثمان-الخميس/",
    ),
    (
        "20 إياد القنيبي",
        "عشرات حلقات مفرغة (رحلة اليقين وغيرها)",
        "Archive.org: تفريغ سلسلة رحلة اليقين (كثير من الحلقات؛ بعضها غير مفرغ)؛ baheth PDF لبعض الحلقات",
        "https://archive.org/details/omma2why_yqeen",
    ),
    (
        "21 أحمد السيد",
        "~579 درساً مفرغاً على IlmPro",
        "ظاهر في قائمة متحدثي IlmPro: 579 · 511h",
        "https://ilmpro.com/transcripts/speakers/",
    ),
    (
        "22 عبدالله العجيري",
        "غير ظاهر كأرشيف تفريغ ضخم في المسح الحالي",
        "محتوى مرئي/كتابي موجود؛ التفريغات الصوتية المجمّعة تحتاج تتبعاً إضافياً/تفريغاً ذاتياً",
        "قنوات رسمية + يوتيوب",
    ),
    (
        "23 سلطان العميري",
        "غير ظاهر كأرشيف تفريغ ضخم في المسح الحالي",
        "مواد علمية/مرئية؛ يُنصح بالتفريغ الذاتي للمقاطع الدعوية المناسبة للنطاق",
        "يوتيوب + مواقع المؤلف",
    ),
    (
        "24 عبدالرحمن دمشقية",
        "بعض التفريغات/المواد النصية",
        "مناظرات ومحاضرات؛ أرشيف نصي موحّد محدود في المسح",
        "يوتيوب + مواقع دعوية",
    ),
    (
        "25 محمد شاهين التاعب",
        "~2164 درساً مفرغاً على IlmPro",
        "من أعلى الأرقام في قائمتنا داخل IlmPro (2164 · 1138h) — غالباً آلي ويحتاج مراجعة",
        "https://ilmpro.com/transcripts/speakers/",
    ),
    (
        "26 عبدالرحيم غرين",
        "عشرات محتملة (AI)",
        "مذكور في Al Hidaayah؛ Muslim Central/يوتيوب يوفران نصوصاً آلية لعدد كبير من المقاطع",
        "muslimcentral.com + Al Hidaayah",
    ),
    (
        "27 كمال المكي",
        "بعض التفريغات/الملخصات",
        "مواد تدريب دعاة؛ الأرشيف النصي المفتوح غير ضخم في المسح",
        "يوتيوب",
    ),
    (
        "28 بسام زوادي",
        "بعض المقالات/الردود أقرب من تفريغات صوتية مجمعة",
        "معروف بمحتوى شبهات مسيحية نصي؛ التفريغات الصوتية المجمّعة محدودة",
        "مواقع/مدونات + يوتيوب",
    ),
    (
        "29 يوسف إسماعيل",
        "قليلة مجمّعة",
        "مناظرات جنوب أفريقيا؛ التفريغات المنشورة محدودة نسبياً",
        "يوتيوب",
    ),
    (
        "30 يوشع إيفانز",
        "عشرات عبر AI Transcript",
        "Muslim Central يوفر صفحات بنص آلي لمحاضرات طويلة (مثل How the Bible Led Me to Islam)",
        "https://muslimcentral.com/",
    ),
    (
        "31 شبير علي",
        "عدة إلى عشرات تفريغات مناظرات مكتوبة",
        "مثال: مناظرة Concept of God مع Craig على Reasonable Faith كنص كامل؛ ومناظرات أخرى متفرقة",
        "https://www.reasonablefaith.org/media/debates/the-concept-of-god-in-islam-and-christianity",
    ),
    (
        "32 جوناثان براون",
        "محاضرات أكاديمية/نصوص محدودة كمادة دعوية مفرغة",
        "مواد جامعية وكتب أقوى من أرشيف تفريغ دعوي مفتوح؛ للاستخدام بحذر ضمن نطاق التعريف فقط",
        "يوتيوب أكاديمي + مقالات",
    ),
    (
        "33 عبدالله الشهري",
        "بعض التفريغات/الحلقات",
        "مواد براهين وجود الله/إلحاد؛ الأرشيف المفتوح غير ضخم مقارنة بالخميس/التاعب",
        "يوتيوب + مواقع",
    ),
]

T(
    ["الشخصية", "تفريغات مرصودة (تقريبي)", "التفاصيل", "أبرز الروابط/المصادر"],
    rows,
)

H("٤) ترتيب الأولوية لجلب التفريغات الجاهزة (للمشروع)", 1)
P("إن هدفكم تسريع بناء قاعدة معرفة بلا تفريغ من الصفر:", bold=True)
B("المستوى أ (جاهز غزير): عثمان الخميس، محمد شاهين التاعب، أحمد السيد، ذاكر نايك، أحمد ديدات، إياد القنيبي.")
B("المستوى ب (جاهز متوسط/آلي): يوسف إستس، يوشع إيفانز، عبدالرحيم غرين، شبير علي، حمزة/حجاب/صبور/عدنان (Sapience).")
B("المستوى ج (يحتاج تفريغ ذاتي غالباً): Muslim Lantern، هاشم، منصور، عثمان بن فاروق، معظم Speakers Corner.")

H("٥) خلاصة رقمية تقريبية مما رُصد", 1)
T(
    ["الفئة", "تقدير التفريغات النصية الجاهزة المرصودة"],
    [
        ("أعلى كثافة (IlmPro وغيره)", "الخميس ~880 | التاعب ~2164 | أحمد السيد ~579"),
        ("نايك", "عشرات التفريغات الرسمية/الأرشيفية + آلاف المقاطع بنص آلي على المنصات"),
        ("ديدات", "مئات التسجيلات؛ عشرات النصوص/التفريغات الآلية على الأقل + بعض المناظرات مكتوبة"),
        ("القنيبي", "عشرات حلقات رحلة اليقين مفرغة"),
        ("الباقون", "من «شبه معدوم مجمّع» إلى «عشرات آلية» حسب الشخصية"),
    ],
    "1A5C45",
)

H("٦) توصية تشغيلية للشركة", 1)
B("لا تعتمدوا أرقام IlmPro/Muslim Central كـ«نص بشري مراجع» دون فحص عيّنة.")
B("ابدؤوا بتحميل التفريغات الرسمية (نايك/ديدات) + سلاسل القنيبي المفرغة.")
B("للشخصيات الحوارية الإنجليزية بلا أرشيف نصي: استمروا بخط التفريغ الذاتي (Whisper) كما خططتم.")
B("فلتروا كل مصدر حسب دستور المنتج: تعريف/شبهة/أساسيات فقط.")

P("— نهاية الجرد الاستطلاعي —", center=True, bold=True)

out = r"C:\Users\Administrator\Desktop\islam\جرد_تفريغات_ال33_داعية_على_الانترنت.docx"
doc.save(out)
print("SAVED", out)
