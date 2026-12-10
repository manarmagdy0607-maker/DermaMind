"""DermaMind — Dermatology / Clinical Nutrition / Skin-Genetics AI agent prototype.

Two tracks with strict safety boundaries:
  * Patient track  : warm, proactive, non-diagnostic companion.
  * Expert track   : evidence-graded mechanistic analysis + live Europe PMC fetcher.
Graceful Demo Mode runs automatically when no API key is provided.
"""
from __future__ import annotations

import datetime as dt
from typing import Optional

import requests
import streamlit as st

st.set_page_config(page_title="DermaMind", page_icon="🧬", layout="wide")
st.markdown(
    "<style>.stApp,.stMarkdown,.stTextArea,.stTextInput{direction:rtl;text-align:right}"
    "code,pre{direction:ltr;text-align:left}</style>",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------- constants
EMERGENCY_TERMS = [
    "ضيق في التنفس", "صعوبة في التنفس", "تورم الوجه", "تورم الشفة", "تورم اللسان",
    "إغماء", "حمى شديدة", "نزيف", "انتشار سريع", "بثور مؤلمة في الفم",
    "طفح مع حمى", "ألم في الصدر", "صدمة تحسسية", "anaphylaxis", "shortness of breath",
]
EMERGENCY_MSG = (
    "🚨 **تنبيه عاجل:** ما ذكرته قد يدل على حالة تستدعي تقييماً طبياً فورياً. "
    "يرجى التوجه لأقرب طوارئ أو الاتصال بالإسعاف الآن، وعدم الانتظار."
)
DISCLAIMER_PATIENT = (
    "ℹ️ DermaMind رفيق تثقيفي: لا يشخّص ولا يصف أدوية ولا يعدّلها. "
    "استشر طبيبك أو الصيدلاني أو أخصائي التغذية."
)
DISCLAIMER_EXPERT = (
    "⚠️ أداة لدعم البحث والتفكير السريري فقط، وليست تشخيصاً مستقلاً "
    "ولا وصفة تركيب جاهزة للاستخدام البشري."
)
EV_A, EV_B, EV_C = (
    "🟢 إجماع علمي راسخ",
    "🟡 ارتباط بحثي / GWAS",
    "🔴 أبحاث أولية مخبرية",
)

INGREDIENTS: dict[str, dict[str, str]] = {
    "glycerin": {"fn": "مرطّب جاذب للماء (Humectant)", "note": "جيد التحمل عادة."},
    "niacinamide": {"fn": "فيتامين B3: يدعم الحاجز الجلدي ويقلل التصبغ", "note": "قد يسبب احمراراً عند تركيزات عالية."},
    "ceramide": {"fn": "دهون الحاجز الجلدي", "note": "نادراً ما تسبب تهيجاً."},
    "parfum": {"fn": "عطر", "note": "من أشهر مسببات التحسس التماسي."},
    "fragrance": {"fn": "عطر", "note": "من أشهر مسببات التحسس التماسي."},
    "alcohol denat": {"fn": "مذيب/قابض", "note": "قد يجفف ويهيج البشرة الحساسة."},
    "retinol": {"fn": "مشتق فيتامين A لتجديد الخلايا", "note": "قد يسبب جفافاً وتقشراً؛ يُستشار الطبيب في الحمل."},
    "glycolic acid": {"fn": "مقشر AHA", "note": "مقشر قوي؛ يزيد الحساسية للشمس ويتطلب واقي شمس."},
    "salicylic acid": {"fn": "مقشر BHA يذيب الدهون", "note": "قد يجفف؛ ابدأ تدريجياً."},
    "sodium lauryl sulfate": {"fn": "منظّف قوي", "note": "قد يضعف الحاجز ويهيج."},
    "zinc oxide": {"fn": "واقي شمس معدني", "note": "عادة لطيف."},
    "hyaluronic acid": {"fn": "مرطّب يربط الماء", "note": "جيد التحمل عادة."},
}
NUTRIENT_HINTS = {
    "omega-3": "أحماض دهنية قد تدعم توازن الالتهاب؛ الأدلة متفاوتة.",
    "زنك": "يشارك في ترميم الجلد؛ الجرعات الزائدة قد تضر، استشر المختص.",
    "فيتامين د": "يرتبط بوظائف مناعة الجلد؛ الجرعة تحدد بتحليل ومختص.",
    "بروبيوتيك": "يدرس لدوره في محور الأمعاء-الجلد؛ الدليل يختلف بحسب السلالة.",
}
DEMO_CASES = {
    "حالة 1: التهاب جلد تأتبي + FLG": (
        "مريضة 24 سنة، جفاف مزمن وحكة في ثنايا المرفقين منذ الطفولة، تاريخ ربو في العائلة. "
        "السياق الجيني: متغير فقدان وظيفة في FLG. التغذية: قلة أسماك، استهلاك ألبان مرتفع."
    ),
    "حالة 2: صدفية + HLA-C*06:02 ومحور الأمعاء": (
        "رجل 38 سنة، صدفية لويحية متوسطة، حامل HLA-C*06:02، أعراض هضمية متقطعة، "
        "نظام غني بالسكريات المكررة ونوم متقطع."
    ),
}
GENE_KB = {
    "FLG": ("بروتين فيلاجرين: مركزي في تكوين الحاجز الجلدي وعامل الترطيب الطبيعي.", EV_A),
    "VDR": ("مستقبل فيتامين د: يعدّل تمايز الخلايا القرنية والمناعة.", EV_B),
    "HLA-C*06:02": ("أقوى ارتباط وراثي معروف مع الصدفية (محور IL-23/IL-17).", EV_A),
    "SOD2": ("إنزيم مضاد للأكسدة في الميتوكوندريا؛ ارتباط بالإجهاد التأكسدي.", EV_B),
    "GPX1": ("غلوتاثيون بيروكسيداز؛ يتأثر بحالة السيلينيوم.", EV_B),
    "MMP1": ("كولاجيناز مرتبط بتفكك الكولاجين وتقدم الجلد الضوئي.", EV_B),
    "MTHFR": ("أيض الفولات؛ الربط بصحة الجلد أولي ومتنازع عليه.", EV_C),
    "MCM6": ("منطقة منظِّمة لجين اللاكتاز (تحمل اللاكتوز)؛ سياق غذائي.", EV_B),
}


# ------------------------------------------------------------------- helpers
def init_state() -> None:
    """Initialise session state keys once."""
    defaults = {
        "chat": [], "checkins": [], "notes": "", "goals": [],
        "case_text": "", "report": "", "pending_q": None,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def has_emergency(text: str) -> bool:
    """Return True if text mentions a red-flag symptom."""
    t = text.lower()
    return any(term.lower() in t for term in EMERGENCY_TERMS)


def call_llm(system: str, prompt: str, api_key: str) -> Optional[str]:
    """Call Anthropic API; return None on any failure so demo mode can take over."""
    if not api_key:
        return None
    try:
        import anthropic  # lazy import
        client = anthropic.Anthropic(api_key=api_key)
        msg = client.messages.create(
            model="claude-sonnet-4-6", max_tokens=1200, system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if getattr(b, "text", None))
    except Exception as exc:  # noqa: BLE001
        st.warning(f"تعذّر الاتصال بالنموذج، تم التحويل للوضع التجريبي ({type(exc).__name__}).")
        return None


PATIENT_SYS = (
    "أنت DermaMind، رفيق عربي دافئ ومشجع لصحة البشرة والتغذية. لا تشخّص، لا تصف أو تعدّل أدوية، "
    "ولا تتناول علاجاً نفسياً. عند أي عرض خطير وجّه للطوارئ. بادر بسؤال لطيف واحد في نهاية ردك."
)
EXPERT_SYS = (
    "أنت مساعد بحثي لأطباء الجلدية والصيادلة وأخصائيي التغذية وباحثي الجينات. حلّل الآليات الحيوية. "
    "صنّف كل ادعاء: إجماع راسخ / ارتباط بحثي أو GWAS / أبحاث أولية مخبرية. ممنوع اختلاق أي ورقة أو "
    "مؤلف أو DOI أو رابط؛ إن لم تكن متأكداً قل ذلك. أنت أداة دعم تفكير لا تشخيص."
)


# --------------------------------------------------------------- patient track
def demo_chat_reply(q: str) -> str:
    """Rule-based warm reply used in demo mode."""
    if has_emergency(q):
        return EMERGENCY_MSG
    ql = q.lower()
    if "جاف" in ql or "حاجز" in ql:
        body = "الجفاف غالباً مرتبط بضعف الحاجز؛ الترطيب بعد الاستحمام وتخفيف المنظفات القوية خطوة بسيطة ومفيدة."
    elif "نوم" in ql or "توتر" in ql:
        body = "النوم الجيد يدعم تجدد البشرة كسياق داعم عام، ولا أستطيع تقييم الجوانب النفسية؛ روتين مسائي هادئ قد يساعد."
    elif "أكل" in ql or "تغذ" in ql or "وجبة" in ql:
        body = "العلاقة بين الأمعاء والجلد قيد الدراسة؛ تدوين الوجبات ومراقبة الأعراض يساعد المختص أكثر من الحمية العشوائية."
    else:
        body = "شكراً لمشاركتي. كلما وصفت لي روتينك ومنتجاتك أكثر، ساعدتك بمعلومات تثقيفية أدق."
    return f"{body}\n\n🌱 سؤال لطيف: ما أكثر منتج تستخدمه يومياً هذه الأيام؟\n\n{DISCLAIMER_PATIENT}"


def analyze_ingredients(text: str) -> str:
    """Educational ingredient/nutrient explanation from the local knowledge base."""
    low = text.lower()
    lines = [f"- **{k}**: {v['fn']} — {v['note']}" for k, v in INGREDIENTS.items() if k in low]
    lines += [f"- **{k}**: {v}" for k, v in NUTRIENT_HINTS.items() if k in low]
    if not lines:
        return "لم أتعرف على مكونات شائعة في النص. جرّب كتابة قائمة INCI كما هي على العبوة."
    return (
        "\n".join(lines)
        + "\n\n🧪 جرّب المنتج على منطقة صغيرة (Patch Test) قبل الاستخدام الكامل، "
        "واستشر الطبيب أو الصيدلاني أو أخصائي التغذية عند أي تهيج."
    )


def build_visit_summary(routine: str, diet: str, products: str, checkins: list[dict]) -> str:
    """Compose downloadable pre-visit summary text."""
    log = "\n".join(f"- {c['date']}: {c['status']}" for c in checkins) or "- لا توجد تسجيلات"
    return (
        f"ملخص ما قبل الزيارة — DermaMind ({dt.date.today()})\n{'=' * 40}\n"
        f"الروتين:\n{routine or '-'}\n\nالتغذية:\n{diet or '-'}\n\nالمنتجات:\n{products or '-'}\n\n"
        f"سجل المتابعة:\n{log}\n\n{DISCLAIMER_PATIENT}\n"
    )


def patient_track(api_key: str) -> None:
    """Render the patient/beneficiary experience."""
    st.subheader("🌿 رفيقك اليومي للعناية بالبشرة")
    st.info(DISCLAIMER_PATIENT)

    # 1) Daily check-in
    with st.container(border=True):
        st.markdown("#### ☀️ بطاقة اليوم")
        st.write("صباح الخير! 💚 تذكير لطيف: غسول لطيف ← مرطب ← واقي شمس. كيف كان يومك؟")
        options = {
            "✅ التزمت بالروتين": "رائع! استمرارك هو سر النتائج. حافظ على نفس الخطوات غداً 🌟",
            "😅 يوم مزدحم": "لا بأس! اختصر الروتين اليوم إلى مرطب + واقي شمس فقط، وهذا يكفي.",
            "🔴 تهيج بسيط بعد منتج/وجبة": (
                "شكراً لإخبارك. جرّب إيقاف المنتج الجديد مؤقتاً مع ترطيب لطيف، وسجّل ما استخدمته "
                "لتعرضه على المختص. إن اشتد التهيج فراجع طبيبك."
            ),
        }
        cols = st.columns(3)
        for col, (label, reply) in zip(cols, options.items()):
            if col.button(label, use_container_width=True):
                st.session_state.checkins.append({"date": str(dt.date.today()), "status": label})
                st.success(reply)

    # 2) Chat
    st.markdown("#### 💬 محادثة")
    quick = ["لماذا بشرتي جافة؟", "هل للنوم علاقة ببشرتي؟", "كيف أدوّن وجباتي؟"]
    qcols = st.columns(len(quick))
    for col, q in zip(qcols, quick):
        if col.button(q, key=f"q_{q}"):
            st.session_state.pending_q = q  # saved until consumed below
    for m in st.session_state.chat:
        st.chat_message(m["role"]).write(m["content"])
    typed_q = st.chat_input("اكتب سؤالك هنا...")
    user_q = typed_q or st.session_state.get("pending_q")
    if user_q:
        st.session_state.pending_q = None  # reset before appending / rerun
        st.session_state.chat.append({"role": "user", "content": user_q})
        if has_emergency(user_q):
            reply = EMERGENCY_MSG
        else:
            reply = call_llm(PATIENT_SYS, user_q, api_key) or demo_chat_reply(user_q)
        st.session_state.chat.append({"role": "assistant", "content": reply})
        st.rerun()

    # 3) Ingredient checker
    with st.expander("🧴 فاحص المكونات والروتين", expanded=False):
        inci = st.text_area("ألصق قائمة INCI أو العناصر الغذائية", key="inci",
                            placeholder="Aqua, Glycerin, Parfum, Niacinamide ...")
        if st.button("افحص") and inci.strip():
            st.markdown(analyze_ingredients(inci))

    # 4) Visit summary
    with st.expander("📝 مولّد ملخص الزيارة"):
        routine = st.text_area("روتيني", key="v_routine")
        diet = st.text_area("تغذيتي", key="v_diet")
        prods = st.text_area("منتجاتي", key="v_prods")
        text = build_visit_summary(routine, diet, prods, st.session_state.checkins)
        st.download_button("⬇️ تحميل الملخص (.txt)", text, "visit_summary.txt")


# -------------------------------------------------------------- expert track
def fetch_europe_pmc(query: str, n: int = 5) -> list[dict[str, str]]:
    """Fetch latest open-access papers from Europe PMC. Raises on network error."""
    resp = requests.get(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
        params={"query": f"({query}) AND OPEN_ACCESS:y", "format": "json",
                "resultType": "lite", "pageSize": n, "sort": "P_PDATE_D desc"},
        timeout=15,
    )
    resp.raise_for_status()
    out = []
    for r in resp.json().get("resultList", {}).get("result", []):
        link = (f"https://doi.org/{r['doi']}" if r.get("doi")
                else f"https://europepmc.org/article/{r.get('source')}/{r.get('id')}")
        out.append({"title": r.get("title", "—"), "year": str(r.get("pubYear", "—")),
                    "journal": r.get("journalTitle", "—"), "url": link})
    return out


def demo_expert_analysis(case: str) -> str:
    """Structured evidence-graded analysis; only genes mentioned are discussed."""
    found = [g for g in GENE_KB if g.lower() in case.lower()]
    genes = "\n".join(f"- **{g}**: {GENE_KB[g][0]} — {GENE_KB[g][1]}" for g in found) \
        or "- لم تُذكر جينات من القائمة المدعومة."
    return (
        f"### 1) ملخص الحالة\n{case}\n\n### 2) المسارات الجينية والآليات\n{genes}\n\n"
        f"### 3) الأبعاد التغذوية ومحور الأمعاء-الجلد\n- ارتباط الميكروبيوم بالالتهاب الجلدي: {EV_B}\n"
        f"- تدخلات غذائية محددة: {EV_C} إلى {EV_B} بحسب التدخل.\n\n"
        "### 4) السمات البصرية (سياق غير تشخيصي)\nالصورة المرفوعة، إن وُجدت، تُستخدم كسياق فقط تمهيداً لنماذج الرؤية الحاسوبية.\n\n"
        "### 5) زوايا بحثية مقترحة\n- مراجعة الأدبيات المفتوحة عبر تبويب البحث.\n- دراسة تفاعل الجين-الغذاء في هذه الفئة.\n\n"
        "### 6) حدود المرجع\nلا تُذكر أوراق محددة هنا لتفادي الاختلاق؛ استخدم الباحث المباشر للمصادر الحقيقية.\n\n"
        f"{DISCLAIMER_EXPERT}"
    )


def expert_track(api_key: str) -> None:
    """Render the researcher/clinician experience."""
    st.subheader("🔬 مسار المختصين والباحثين")
    st.warning(DISCLAIMER_EXPERT)
    t1, t2, t3 = st.tabs(["🎯 الأهداف", "🧬 محلل الحالات", "📚 الأدبيات المباشرة"])

    with t1:
        goal = st.text_input("حدّد هدفك البحثي/السريري")
        if st.button("أضف الهدف") and goal.strip():
            st.session_state.goals.append(goal.strip())
        for g in st.session_state.goals:
            st.markdown(f"- 🎯 {g}")
        if st.session_state.goals:
            st.markdown("**خطوات مقترحة:** تحديد الأسئلة القابلة للقياس ← مراجعة الأدبيات المفتوحة ← "
                        "تصنيف مستوى الدليل ← صياغة فرضية قابلة للاختبار.")

    with t2:
        c1, c2 = st.columns(2)
        for col, name in zip((c1, c2), DEMO_CASES):
            if col.button(name, use_container_width=True):
                st.session_state.case_text = DEMO_CASES[name]
        case = st.text_area("وصف الحالة والسياق الجيني/التغذوي", key="case_text", height=150)
        img = st.file_uploader("صورة اختيارية (سياق بصري غير تشخيصي — تمهيد للرؤية الحاسوبية)",
                               type=["png", "jpg", "jpeg"])
        if img:
            st.image(img, caption="سياق بصري غير تشخيصي", width=240)
        if st.button("حلّل", type="primary") and case.strip():
            with st.spinner("جارٍ التحليل..."):
                st.session_state.report = (
                    call_llm(EXPERT_SYS, case, api_key) or demo_expert_analysis(case)
                )
        if st.session_state.report:
            st.markdown(st.session_state.report)
            st.download_button("⬇️ تحميل التقرير (.txt)", st.session_state.report, "dermamind_report.txt")

    with t3:
        q = st.text_input("موضوع البحث", "filaggrin atopic dermatitis nutrition")
        n = st.slider("عدد الأوراق", 3, 10, 5)
        if st.button("ابحث في Europe PMC"):
            try:
                papers = fetch_europe_pmc(q, n)
                if not papers:
                    st.info("لا نتائج.")
                for p in papers:
                    st.markdown(f"**{p['title']}**  \n{p['journal']} · {p['year']} · [الرابط]({p['url']})")
            except requests.RequestException as exc:
                st.error(f"تعذّر الاتصال بـ Europe PMC: {exc}")


# ---------------------------------------------------------------------- main
def main() -> None:
    """App entry point."""
    init_state()
    st.title("🧬 DermaMind")
    st.caption("وكيل ذكاء اصطناعي: حاجز الجلد · محور الأمعاء-الجلد · الجينات والتغذية")
    with st.sidebar:
        track = st.radio("اختر المسار", ["🌿 المستفيد", "🔬 المختص"])
        key = st.text_input("Anthropic API Key (اختياري)", type="password")
        st.caption("بدون مفتاح: يعمل الوضع التجريبي تلقائياً ✅" if not key else "الوضع الحي مفعّل 🔑")
    (patient_track if track.startswith("🌿") else expert_track)(key)


if __name__ == "__main__":
    main()
