# -*- coding: utf-8 -*-
"""فهرس الـ 33 داعية من دليل المصادر + أسماء بديلة لبحث يوتيوب العميق."""
from __future__ import annotations

from typing import Any

# المصدر: dawah_sources.pdf / خطة جمع أصوات الدعاة (33 شخصية)
SHEIKHS: list[dict[str, Any]] = [
    {
        "id": "ahmed_deedat",
        "ar": "أحمد ديدات",
        "en": "Ahmed Deedat",
        "aliases": ["Ahmad Deedat", "Sheikh Ahmed Deedat", "Deedat"],
        "focus": "مناظرات ومحاضرات المسيحية",
    },
    {
        "id": "zakir_naik",
        "ar": "ذاكر نايك",
        "en": "Zakir Naik",
        "aliases": ["Dr Zakir Naik", "Doctor Zakir Naik", "Zakir Naik Q&A"],
        "focus": "مقارنة الأديان وQ&A",
    },
    {
        "id": "munqith_saqqar",
        "ar": "منقذ السقار",
        "en": "Munqith Al Saqqar",
        "aliases": ["Munqidh Al-Saqqar", "Munqith As-Saqqar", "الشيخ منقذ السقار"],
        "focus": "المسيحية والنبوة",
    },
    {
        "id": "hamza_tzortzis",
        "ar": "حمزة تزورتزس",
        "en": "Hamza Tzortzis",
        "aliases": ["Hamza Andreas Tzortzis", "Tzortzis", "Hamza Tzortzis debate"],
        "focus": "وجود الله والإلحاد",
    },
    {
        "id": "mohammed_hijab",
        "ar": "محمد حجاب",
        "en": "Mohammed Hijab",
        "aliases": ["Mohammad Hijab", "Muhammad Hijab", "Hijab debate"],
        "focus": "الفلسفة والمناظرات",
    },
    {
        "id": "muslim_lantern",
        "ar": "محمد علي",
        "en": "The Muslim Lantern",
        "aliases": ["Muslim Lantern", "Muhammad Ali Muslim Lantern", "Mohammed Ali dawah"],
        "focus": "حوارات غير المسلمين",
    },
    {
        "id": "uthman_ibn_farooq",
        "ar": "عثمان بن فاروق",
        "en": "Uthman Ibn Farooq",
        "aliases": ["Uthman ibn Farooq", "Sheikh Uthman Farooq", "One Message Foundation"],
        "focus": "الدعوة الميدانية",
    },
    {
        "id": "sami_amiri",
        "ar": "سامي عامري",
        "en": "Sami Amiri",
        "aliases": ["Sami Ameri", "الشيخ سامي عامري", "Dr Sami Amiri"],
        "focus": "النبوة والكتب المقدسة",
    },
    {
        "id": "haitham_talaat",
        "ar": "هيثم طلعت",
        "en": "Haitham Talaat",
        "aliases": ["Haitham Tallat", "د هيثم طلعت", "Dr Haitham Talaat"],
        "focus": "الإلحاد والعلم",
    },
    {
        "id": "adnan_rashid",
        "ar": "عدنان رشيد",
        "en": "Adnan Rashid",
        "aliases": ["Adnan Rasheed", "Sheikh Adnan Rashid"],
        "focus": "التاريخ والمسيحية",
    },
    {
        "id": "jamal_badawi",
        "ar": "جمال بدوي",
        "en": "Jamal Badawi",
        "aliases": ["Dr Jamal Badawi", "Jamal A Badawi"],
        "focus": "مقارنة الأديان",
    },
    {
        "id": "subboor_ahmad",
        "ar": "صبور أحمد",
        "en": "Subboor Ahmad",
        "aliases": ["Subboor Ahmed", "Subboor"],
        "focus": "التطور والإلحاد",
    },
    {
        "id": "yusuf_estes",
        "ar": "يوسف إستس",
        "en": "Yusuf Estes",
        "aliases": ["Yusuf Estes", "Sheikh Yusuf Estes", "يوسف استس"],
        "focus": "التعريف بالإسلام",
    },
    {
        "id": "bilal_philips",
        "ar": "بلال فيلبس",
        "en": "Bilal Philips",
        "aliases": ["Dr Bilal Philips", "Abu Ameenah Bilal Philips"],
        "focus": "العقيدة والدعوة",
    },
    {
        "id": "hashim_sc",
        "ar": "هاشم",
        "en": "Hashim Speakers Corner",
        "aliases": ["Hashim dawah", "Hashim debate", "Hashim Speakers' Corner", "هاشم هايد بارك"],
        "focus": "مناظرات Speakers Corner",
    },
    {
        "id": "mansur_sc",
        "ar": "منصور",
        "en": "Mansur Speakers Corner",
        "aliases": ["Mansur dawah", "Mansur debate", "Mansur Speakers' Corner", "منصور هايد بارك"],
        "focus": "مقارنة الأديان ميدانياً",
    },
    {
        "id": "fahad_tasleem",
        "ar": "فهد تسليم",
        "en": "Fahad Tasleem",
        "aliases": ["Fahad Taslim", "Fahad Tasleem Sapience"],
        "focus": "براهين وجود الله",
    },
    {
        "id": "osman_latiff",
        "ar": "عثمان لطيف",
        "en": "Osman Latiff",
        "aliases": ["Dr Osman Latiff", "Uthman Latiff"],
        "focus": "الإسلام والمسيحية",
    },
    {
        "id": "othman_khamis",
        "ar": "عثمان الخميس",
        "en": "Othman Al Khamis",
        "aliases": ["Uthman Al-Khamis", "الشيخ عثمان الخميس", "Osman Al Khamis"],
        "focus": "العقيدة والشبهات",
    },
    {
        "id": "eyad_qunaibi",
        "ar": "إياد القنيبي",
        "en": "Eyad Qunaibi",
        "aliases": ["Iyad Qunaibi", "د إياد قنيبي", "Eyad Quneibi"],
        "focus": "العلم والفكر",
    },
    {
        "id": "ahmad_sayyid",
        "ar": "أحمد السيد",
        "en": "Ahmad Al Sayyid",
        "aliases": ["Ahmed Al Sayed", "أحمد السيد باحث", "Ahmad Alsayyed"],
        "focus": "الشبهات الفكرية",
    },
    {
        "id": "abdullah_ajiri",
        "ar": "عبد الله العجيري",
        "en": "Abdullah Al Ajiri",
        "aliases": ["Abdullah Al-Ujayri", "عبدالله العجيري", "الشيخ عبد الله العجيري"],
        "focus": "الإلحاد والفكر",
    },
    {
        "id": "sultan_umairi",
        "ar": "سلطان العميري",
        "en": "Sultan Al Umairi",
        "aliases": ["Sultan Al-Umayri", "د سلطان العميري"],
        "focus": "العقيدة والاستدلال",
    },
    {
        "id": "dimashqiah",
        "ar": "عبد الرحمن دمشقية",
        "en": "Abdul Rahman Dimashqiah",
        "aliases": ["Abdurrahman Dimashqiah", "عبدالرحمن دمشقية", "Dimashqiah"],
        "focus": "العقيدة والمناظرات",
    },
    {
        "id": "shaheen_altaaeb",
        "ar": "محمد شاهين التاعب",
        "en": "Mohamed Shaheen Altaaeb",
        "aliases": ["محمد شاهين", "شاهين التاعب", "Shaheen Al Taeb"],
        "focus": "النقد النصي",
    },
    {
        "id": "abdur_raheem_green",
        "ar": "عبد الرحيم غرين",
        "en": "Abdur Raheem Green",
        "aliases": ["Abdul Raheem Green", "Abduraheem Green", "AR Green"],
        "focus": "الدعوة الميدانية",
    },
    {
        "id": "kamal_el_mekki",
        "ar": "كمال المكي",
        "en": "Kamal El Mekki",
        "aliases": ["Kamal el-Mekki", "Sheikh Kamal El Mekki"],
        "focus": "تدريب الدعاة",
    },
    {
        "id": "bassam_zawadi",
        "ar": "بسام زوادي",
        "en": "Bassam Zawadi",
        "aliases": ["Bassam Zawady", "Call to Monotheism"],
        "focus": "الشبهات المسيحية",
    },
    {
        "id": "yusuf_ismail",
        "ar": "يوسف إسماعيل",
        "en": "Yusuf Ismail",
        "aliases": ["Yusuf Ismael", "Sheikh Yusuf Ismail"],
        "focus": "المناظرات",
    },
    {
        "id": "yusha_evans",
        "ar": "يوشع إيفانز",
        "en": "Yusha Evans",
        "aliases": ["Joshua Evans Muslim", "Yusha Evans lecture"],
        "focus": "دعوة المسيحيين",
    },
    {
        "id": "shabir_ally",
        "ar": "شبير علي",
        "en": "Shabir Ally",
        "aliases": ["Dr Shabir Ally", "Shabir Ali"],
        "focus": "المناظرات الأكاديمية",
    },
    {
        "id": "jonathan_brown",
        "ar": "جوناثان براون",
        "en": "Jonathan AC Brown",
        "aliases": ["Jonathan A.C. Brown", "Dr Jonathan Brown Islam"],
        "focus": "الحديث والسنة",
    },
    {
        "id": "abdullah_shehri",
        "ar": "عبد الله الشهري",
        "en": "Abdullah Al Shehri",
        "aliases": ["Abdullah Al-Shehri", "عبدالله الشهري", "Abu Mussab Wajdi Akkari"],
        "focus": "براهين وجود الله / الإلحاد",
    },
]

# قوالب البحث لبناء داتا سيت كبيرة
QUERY_TEMPLATES = [
    "{name} lecture",
    "{name} lectures",
    "{name} debate",
    "{name} debates",
    "{name} محاضرة",
    "{name} محاضرات",
    "{name} مناظرة",
    "{name} مناظرات",
    "{name} Q&A",
    "{name} full lecture",
]


def list_sheikhs() -> list[dict[str, Any]]:
    return [
        {
            "id": s["id"],
            "ar": s["ar"],
            "en": s["en"],
            "aliases": list(s.get("aliases") or []),
            "focus": s.get("focus") or "",
            "label": f"{s['ar']} / {s['en']}",
        }
        for s in SHEIKHS
    ]


def get_sheikh(sheikh_id: str | None = None, name: str | None = None) -> dict[str, Any] | None:
    if sheikh_id:
        for s in SHEIKHS:
            if s["id"] == sheikh_id:
                return s
    needle = (name or "").strip().lower()
    if not needle:
        return None
    for s in SHEIKHS:
        pool = [s["ar"], s["en"], *(s.get("aliases") or [])]
        if any(needle == p.lower() or needle in p.lower() or p.lower() in needle for p in pool):
            return s
    return None


def name_variants(sheikh: dict[str, Any]) -> list[str]:
    names = [sheikh["ar"], sheikh["en"], *(sheikh.get("aliases") or [])]
    out: list[str] = []
    seen: set[str] = set()
    for n in names:
        n = (n or "").strip()
        if not n:
            continue
        key = n.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(n)
    return out


def build_search_queries(sheikh: dict[str, Any], extra_query: str = "", deep: bool = True) -> list[str]:
    """يبني استعلامات متعددة: محاضرات + مناظرات + كل الأسماء."""
    queries: list[str] = []
    seen: set[str] = set()
    extra = (extra_query or "").strip()
    variants = name_variants(sheikh)

    def add(q: str) -> None:
        q = " ".join(q.split()).strip()
        if not q:
            return
        key = q.lower()
        if key in seen:
            return
        seen.add(key)
        queries.append(q)

    primary = sheikh["en"] or sheikh["ar"]
    if not deep:
        add(f"{primary} {extra}".strip() if extra else primary)
        add(f"{sheikh['ar']} محاضرات")
        add(f"{primary} debate")
        return queries

    for name in variants:
        for tmpl in QUERY_TEMPLATES:
            add(tmpl.format(name=name))
        if extra:
            add(f"{name} {extra}")

    # استعلامات تركيزية إضافية
    add(f"{primary} vs")
    add(f"{primary} with Christians")
    add(f"{sheikh['ar']} رد على")
    return queries


def sheikh_count() -> int:
    return len(SHEIKHS)
