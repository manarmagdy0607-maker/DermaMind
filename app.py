"""
DermaMind — a warm, conversational skin companion (Streamlit).
Run:  streamlit run app.py
Works in Demo Mode with no key; add an Anthropic API key in the sidebar for live AI replies.
"""
import base64
import datetime as dt
import os
import re
from zoneinfo import ZoneInfo

import requests
import streamlit as st

st.set_page_config(page_title="DermaMind", page_icon="🌿", layout="centered",
                   initial_sidebar_state="expanded")

S = st.session_state
try:
    _secret_key = st.secrets.get("ANTHROPIC_API_KEY", "")
except Exception:
    _secret_key = ""
for k, v in dict(messages=[], lang="ar", mode="guide", name="",
                 api_key=_secret_key, pending=None, n=0).items():
    S.setdefault(k, v)


def T(en, ar):
    return ar if S.lang == "ar" else en


# ───────────────────────── Knowledge (demo mode) ─────────────────────────
TOPICS = [
    dict(id="niacinamide", keys=["niacinamide", "نياسيناميد", "نياسينامايد", "فيتامين b3"],
         q="niacinamide AND skin",
         en="Niacinamide (vitamin B3) is a gentle all-rounder. It helps support the skin barrier, calms the look of redness, and can balance oil and even out tone. Most skin types tolerate it well.",
         ar="النياسيناميد (فيتامين B3) مكوّن لطيف ومتعدد الفوائد. بيدعم حاجز البشرة، ويهدّي مظهر الاحمرار، ويساعد في توازن الدهون وتوحيد اللون. أغلب أنواع البشرة بتتحمله كويس.",
         fen="Is your skin more oily, dry, or a bit of both?",
         far="بشرتك أقرب للدهنية ولا الجافة ولا مزيج؟"),
    dict(id="retinol", keys=["retinol", "retinoid", "ريتينول", "ريتينويد"],
         q="retinol AND skin AND topical",
         en="Retinol is a vitamin A ingredient known for supporting smoother texture and fine lines. It works best when introduced slowly: a couple of nights a week, with moisturizer and daily sunscreen.",
         ar="الريتينول مكوّن من فيتامين A معروف بدعمه لنعومة الملمس والخطوط الدقيقة. الأفضل تبدئي بيه بالتدريج: كم ليلة في الأسبوع، مع مرطّب وواقي شمس يوميًا.",
         fen="Have you used it before, or would this be your first time?",
         far="جرّبتيه قبل كده ولا هتكون أول مرة؟"),
    dict(id="vitc", keys=["vitamin c", "ascorbic", "فيتامين c", "فيتامين سي"],
         q="vitamin C AND skin AND topical",
         en="Vitamin C is an antioxidant that helps protect skin from daily environmental stress and supports a brighter, more even look. It pairs nicely with sunscreen in the morning.",
         ar="فيتامين C مضاد أكسدة بيحمي البشرة من الضغوط البيئية اليومية، وبيدعم إشراقة وتوحيد اللون. وبيتماشى كويس مع واقي الشمس الصبح.",
         fen="Is brightness or dark spots what you're hoping to work on?",
         far="هدفك الإشراقة ولا البقع الداكنة؟"),
    dict(id="ha", keys=["hyaluronic", "هيالورونيك", "هيالورونك"],
         q="hyaluronic acid AND skin AND hydration",
         en="Hyaluronic acid is a water-loving ingredient that helps skin hold moisture, giving a plumper, more comfortable feel. It works best on slightly damp skin, followed by a moisturizer.",
         ar="حمض الهيالورونيك بيجذب الماء ويساعد البشرة تحتفظ بالترطيب. أفضل نتيجة لما يتحط على بشرة رطبة شوية وبعده مرطّب.",
         fen="Does your skin feel tight or dehydrated during the day?",
         far="بشرتك بتحس بشدّ أو جفاف خلال اليوم؟"),
    dict(id="spf", keys=["sunscreen", "spf", "sun protection", "واقي الشمس", "صن بلوك", "حماية من الشمس", "☀"],
         q="sunscreen AND skin AND photoprotection",
         en="Sunscreen is the most important daily step for long-term skin health. Broad-spectrum SPF 30+, applied generously each morning and re-applied if you're outdoors, protects against dark spots and early ageing.",
         ar="واقي الشمس أهم خطوة يومية لصحة البشرة على المدى الطويل. اختاري واسع الطيف SPF 30 أو أكتر، وحطيه بكمية كافية كل صباح وجدديه لو هتكوني برّه.",
         fen="Do you wear it daily, or mostly on sunny days?",
         far="بتستخدميه كل يوم ولا في الأيام المشمسة بس؟"),
    dict(id="acne", keys=["acne", "pimple", "breakout", "حبوب", "حب الشباب"],
         q="acne AND skincare AND ingredients",
         en="Breakouts often come from a mix of oil, clogged pores and inflammation, and stress or short sleep can make them flare. Salicylic acid, niacinamide and azelaic acid are well-studied skincare Ingredients people often look at.",
         ar="الحبوب غالبًا بتجي من خليط دهون وانسداد مسام والتهاب، والتوتر وقلة النوم ممكن يزودوها. حمض الساليسيليك والنياسيناميد وحمض الأزيليك من المكونات المدروسة اللي ناس كتير بتتعرف عليها.",
         fen="Does it tend to flare up when you're stressed or sleeping less?",
         far="بتزيد معاكي وقت التوتر أو قلة النوم؟"),
    dict(id="genes", keys=["flg", "vdr", "sod2", "mmp1", "gene", "genetic", "nutrigenomic", "جين", "جينات", "وراث"],
         q="nutrigenomics AND skin AND (FLG OR VDR OR SOD2 OR MMP1)",
         en="Skin nutrigenomics looks at how your genes and food habits talk to each other. FLG relates to the skin barrier (filaggrin), VDR to how you respond to vitamin D, SOD2 to your antioxidant defense, and MMP1 to collagen breakdown. These are tendencies, not destiny, so daily habits still matter a lot.",
         ar="علم التغذية الجينية للبشرة بيدرس إزاي جيناتك وعاداتك الغذائية بيأثروا على بعض. جين FLG مرتبط بحاجز البشرة (الفيلاجرين)، وVDR باستجابتك لفيتامين D، وSOD2 بدفاعك المضاد للأكسدة، وMMP1 بتكسّر الكولاجين. دي ميول مش قدر، والعادات اليومية لسه ليها دور كبير.",
         fen="Do you have genetic results you'd like to talk through, or are you curious which food habits support the barrier and antioxidant defense?",
         far="عندك نتائج جينية عايزة نفهمها سوا، ولا فضولك عن العادات الغذائية اللي بتدعم الحاجز والدفاع المضاد للأكسدة؟"),
    dict(id="nutrition", keys=["nutrition", "diet", "food", "omega", "vitamin d", "تغذية", "أكل", "اكل", "غذاء", "نظام غذائي", "أوميغا"],
         q="nutrition AND skin health AND diet",
         en="Food can quietly support your skin: omega-3 rich foods (fish, walnuts), colorful fruits and vegetables for antioxidants, enough protein for collagen building, and good hydration. Very high-sugar eating patterns may add to inflammation for some people.",
         ar="الأكل ممكن يدعم بشرتك بهدوء: أوميغا 3 (سمك، جوز)، فواكه وخضار ملونة لمضادات الأكسدة، بروتين كفاية لبناء الكولاجين، وشرب مية كويس. والإكثار الشديد من السكريات ممكن يزوّد الالتهاب عند البعض.",
         fen="What does a typical day of eating look like for you?",
         far="يومك الغذائي العادي بيبقى عامل إزاي؟"),
    dict(id="sleep", keys=["sleep", "insomnia", "tired", "نوم", "أرق", "ارق", "سهر", "😴"],
         q="sleep AND skin AND barrier",
         en="Skin does a lot of repair work while you sleep. Short or broken sleep is linked to a duller look, puffiness, a weaker barrier and slower recovery. A simple wind-down routine and a gentle night skincare step can help.",
         ar="البشرة بتعمل شغل ترميم كبير وإنتي نايمة. قلة النوم أو تقطّعه مرتبطين بمظهر باهت وانتفاخ وحاجز أضعف وتعافي أبطأ. روتين هادي قبل النوم وخطوة عناية بسيطة بالليل بيفرقوا.",
         fen="How many hours do you usually sleep, and does your skin show it the next morning?",
         far="بتنامي كام ساعة تقريبًا؟ وبتلاحظي ده على بشرتك تاني يوم؟"),
    dict(id="stress", keys=["stress", "anxiety", "mood", "emotion", "depress", "توتر", "قلق", "مزاج", "نفسي", "ضغط", "حزن", "😔", "😟"],
         q="psychodermatology AND stress AND skin",
         en="Stress and skin are closely connected. This is called psychodermatology. Stress hormones like cortisol can weaken the skin barrier and make breakouts, dryness or itching flare, and the other way around: how skin looks can affect mood.",
         ar="التوتر والبشرة مرتبطين جدًا، وده اسمه الطب النفسي الجلدي (Psychodermatology). هرمونات التوتر زي الكورتيزول ممكن تضعّف حاجز البشرة وتزوّد الحبوب أو الجفاف أو الحكة، والعكس كمان: شكل البشرة بيأثر على المزاج.",
         fen="Have you noticed your skin changing during stressful weeks?",
         far="لاحظتي إن بشرتك بتتغير في الأسابيع المليانة ضغط؟"),
    dict(id="barrier", keys=["dry", "barrier", "flaky", "itch", "sensitive", "جاف", "جفاف", "حساسة", "حساسية", "تقشر", "حكة", "💧"],
         q="skin barrier AND moisturizer AND ceramide",
         en="Dry or sensitive skin usually means the barrier needs support. Ceramides, glycerin, panthenol and hyaluronic acid help hold water in, and gentle cleansing with lukewarm water helps too.",
         ar="البشرة الجافة أو الحساسة غالبًا محتاجة دعم للحاجز. السيراميد والجلسرين والبانثينول وحمض الهيالورونيك بيساعدوا في حبس الرطوبة، والغسيل اللطيف بمية فاترة بيفرق كمان.",
         fen="Does it feel tight after washing, or itchy at certain times?",
         far="بتحسي بشدّ بعد الغسيل، ولا بحكة في أوقات معينة؟"),
    dict(id="ingredients", keys=["ingredient", "product", "serum", "cream", "مكونات", "المكونات", "منتج", "سيروم", "كريم"],
         q="skincare AND cosmetic ingredients AND efficacy",
         en="Great place to start! Ingredients are what really do the work in a product. A few friendly all-rounders: hyaluronic acid for hydration, niacinamide for balance, vitamin C for glow, retinol for texture (introduced slowly), and sunscreen as the daily essential.",
         ar="بداية حلوة! المكونات هي اللي بتعمل الشغل الحقيقي في أي منتج. كام مكوّن لطيف ومتعدد الفوائد: هيالورونيك للترطيب، نياسيناميد للتوازن، فيتامين C للإشراقة، ريتينول للملمس (بالتدريج)، وواقي الشمس كأساس يومي.",
         fen="Is there a product or ingredient you're curious about, or something your skin is struggling with?",
         far="في منتج أو مكوّن نفسك تعرفي عنه، ولا في حاجة بتتعب فيها بشرتك؟"),
]
DEFAULT = dict(
    q="skin care AND psychodermatology",
    en="Thanks for sharing that 🌿 I'd love to understand a little more so I can really help.",
    ar="شكرًا إنك شاركتيني 🌿 نفسي أفهم أكتر عشان أقدر أساعدك بجد.",
    fen="What's your skin like these days, and is anything on your mind, like stress or sleep, that feels connected to it?",
    far="بشرتك عاملة إيه الفترة دي؟ وفي حاجة شاغلاكي، زي التوتر أو النوم، حاسّة إنها مرتبطة بيها؟")

EVIDENCE_WORDS = ["study", "studies", "evidence", "research", "paper", "pubmed", "europe pmc",
                  "دراسة", "دراسات", "أدلة", "ادلة", "بحث", "أبحاث", "ابحاث"]

DIAG = r"(diagnos|do i have|am i suffering|is this (cancer|eczema|psoriasis|melanoma)|تشخيص|هل عندي|هل أنا مصاب|شخّص|شخص لي)"
MEDS = r"(\bdose\b|dosage|\bmg\b|prescri|isotretinoin|accutane|antibiotic|steroid|stop taking|increase my|جرعة|جرعات|اوقف الدواء|أوقف الدواء|روشتة|وصفة طبية|مضاد حيوي|كورتيزون)"
URGENT = r"(severe|emergency|bleeding|\bpus\b|spreading fast|difficulty breathing|can't breathe|swollen (face|lips|tongue)|high fever|anaphyla|شديد|طوارئ|نزيف|صديد|ضيق في التنفس|تورم|حرارة عالية)"


def needs_care_note(text):
    t = text.lower()
    return any(re.search(p, t) for p in (DIAG, MEDS, URGENT))


def find_topic(text):
    t = text.lower()
    for tp in TOPICS:
        if any(k in t for k in tp["keys"]):
            return tp
    return None


def wants_evidence(text):
    t = text.lower()
    return any(w in t for w in EVIDENCE_WORDS)


def fallback_query(text):
    if text.isascii():
        words = re.findall(r"[A-Za-z0-9]{3,}", text)[:6]
        if words:
            return " ".join(words) + " AND skin"
    return DEFAULT["q"]


# ───────────────────────── Europe PMC ─────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def europe_pmc(query):
    try:
        r = requests.get(
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
            params=dict(query=f"({query}) AND OPEN_ACCESS:y", format="json",
                        pageSize=3, resultType="lite"),
            timeout=8)
        r.raise_for_status()
        out = []
        for p in r.json().get("resultList", {}).get("result", []):
            out.append(dict(
                title=re.sub(r"<[^>]+>", "", p.get("title", "")).strip().rstrip("."),
                journal=p.get("journalTitle", ""), year=p.get("pubYear", ""),
                url=f"https://europepmc.org/article/{p.get('source','MED')}/{p.get('id','')}"))
        return out
    except Exception:
        return None


def format_papers(papers):
    head = T("**🔬 Open-access evidence · Europe PMC**", "**🔬 أدلة علمية مفتوحة · Europe PMC**")
    if papers is None:
        return head + "\n\n" + T("I couldn't reach Europe PMC just now. Please try again in a moment.",
                                 "ماقدرتش أوصل لـ Europe PMC دلوقتي. جرّبي تاني بعد لحظات.")
    if not papers:
        return head + "\n\n" + T("I didn't find open-access papers for that exact topic. Want to try different words?",
                                 "ملقيتش أبحاث مفتوحة للموضوع ده بالظبط. تحبي نجرب كلمات تانية؟")
    lines = [f"- [{p['title']}]({p['url']}) — {p['journal']}, {p['year']}" for p in papers]
    return head + "\n\n" + "\n".join(lines)


# ───────────────────────── Answer engines ─────────────────────────
CARE_NOTE_EN = ("💛 **A gentle care note:** I can't diagnose conditions or advise on medication doses. "
                "For that, or if symptoms are severe, sudden or getting worse, please see a doctor or dermatologist. "
                "If you have trouble breathing or fast-spreading swelling, seek urgent care right away.")
CARE_NOTE_AR = ("💛 **ملحوظة رعاية:** مش بقدر أشخّص حالات ولا أنصح بجرعات أدوية. "
                "لو ده المطلوب، أو لو الأعراض شديدة أو مفاجئة أو بتزيد، من فضلك اتواصلي مع طبيب أو أخصائي جلدية. "
                "ولو في صعوبة في التنفس أو تورم سريع الانتشار، اطلبي رعاية طارئة فورًا.")


def demo_answer(text, image, audio, topic):
    if not text and audio:
        return T("Got your voice note 🎤 I can't transcribe audio in this version yet. Could you type the main points for me?",
                 "وصلتني رسالتك الصوتية 🎤 لسه ماقدرش أحوّل الصوت لنص في النسخة دي. ممكن تكتبي لي النقاط الأساسية؟")
    if image and not text:
        return T("Thanks for sharing the photo 🌿 In Demo Mode I can't look at images, but I'd love to hear how your skin feels and what you've been using. Is it dryness, breakouts, or something else?",
                 "شكرًا إنك شاركتي الصورة 🌿 في الوضع التجريبي ماقدرش أحلل الصور، بس نفسي أسمع بشرتك حاسّة بإيه وبتستخدمي إيه. جفاف ولا حبوب ولا حاجة تانية؟")
    tp = topic or DEFAULT
    return f"{T(tp['en'], tp['ar'])}\n\n{T(tp['fen'], tp['far'])}"


def system_prompt(papers):
    mode = ("Research & Evidence: be a bit more precise and reference the papers provided when relevant."
            if S.mode == "research" else
            "Everyday guide: keep it simple, practical and jargon-light.")
    ev = ""
    if papers:
        ev = "\nOpen-access papers found on Europe PMC (mention naturally if useful, do not invent others):\n" + \
             "\n".join(f"- {p['title']} ({p['journal']}, {p['year']})" for p in papers)
    return (
        "You are DermaMind, a warm, simple, conversational companion about: skin care and cosmetic Ingredients, "
        "psychodermatology (stress, mood, sleep and skin), and nutrition and skin nutrigenomics "
        "(FLG, VDR, SOD2, MMP1 when relevant), backed by open-access evidence from Europe PMC.\n"
        f"Reply in {'Arabic (simple, friendly)' if S.lang == 'ar' else 'English'}. Mode: {mode}\n"
        "Rules: short, friendly replies in plain language; end with ONE gentle follow-up question that helps the person "
        "explore further. Always call cosmetic actives 'Ingredients'. Stay strictly within the topics listed above. "
        "Do not diagnose, prescribe, or give medication doses. Do not add disclaimers on your own; the app shows a care "
        "note when needed. If a photo is shared, describe general observations only and ask about how the skin feels."
        + ev)


def live_answer(text, image, mime, papers):
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=S.api_key.strip())
        msgs = []
        for m in S.messages[-12:]:
            c = m["content"] or ("[voice note]" if m.get("audio") else "[photo]")
            msgs.append(dict(role=m["role"], content=c))
        while msgs and msgs[0]["role"] != "user":
            msgs.pop(0)
        if image:
            msgs[-1]["content"] = [
                dict(type="image", source=dict(type="base64", media_type=mime or "image/jpeg",
                                               data=base64.b64encode(image).decode())),
                dict(type="text", text=text or "Here is a photo."),
            ]
        r = client.messages.create(model=os.getenv("DERMAMIND_MODEL", "claude-sonnet-5-5"),
                                   max_tokens=700, system=system_prompt(papers), messages=msgs)
        return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip() or None
    except Exception:
        st.toast(T("Live AI is unavailable, showing Demo Mode instead.",
                   "الذكاء الاصطناعي المباشر غير متاح، هعرض الوضع التجريبي."), icon="ℹ️")
        return None


def handle(p):
    text, image, audio = p.get("text", ""), p.get("image"), p.get("audio")
    S.messages.append(dict(role="user", content=text, image=image, audio=audio))
    topic = find_topic(text)
    papers = None
    if S.mode == "research" or wants_evidence(text):
        papers = europe_pmc((topic or DEFAULT)["q"] if topic else fallback_query(text))
    body = None
    if S.api_key.strip() and not (audio and not text):
        body = live_answer(text, image, p.get("mime"), papers or [])
    if body is None:
        body = demo_answer(text, image, audio, topic)
    parts = [body]
    if S.mode == "research" or wants_evidence(text):
        parts.append(format_papers(papers))
    if needs_care_note(text):
        parts.append(T(CARE_NOTE_EN, CARE_NOTE_AR))
    S.messages.append(dict(role="assistant", content="\n\n".join(parts)))


# ───────────────────────── State helpers ─────────────────────────
def queue(p):
    S.pending = p
    S.n += 1


def new_chat():
    S.messages, S.pending = [], None
    S.n += 1


# ───────────────────────── Sidebar ─────────────────────────
with st.sidebar:
    st.markdown("### 🌿 DermaMind")
    st.button(T("＋ New chat", "＋ محادثة جديدة"), on_click=new_chat, use_container_width=True)
    st.radio("Language / اللغة", ["ar", "en"], key="lang", horizontal=True,
             format_func=lambda x: "العربية" if x == "ar" else "English")
    st.radio("Mode / الوضع", ["guide", "research"], key="mode",
             format_func=lambda x: "Everyday skin guide · دليل البشرة اليومي" if x == "guide"
             else "Research & Evidence · البحث والأدلة")
    st.text_input(T("Your name (optional)", "اسمك (اختياري)"), key="name")
    st.text_input("API Key (optional)", key="api_key", type="password", placeholder="sk-ant-…",
                  help=T("Leave empty to use Demo Mode.", "سيبيه فاضي لاستخدام الوضع التجريبي."))
    st.caption(T("● Live AI" if S.api_key.strip() else "○ Demo Mode",
                 "● ذكاء اصطناعي مباشر" if S.api_key.strip() else "○ الوضع التجريبي"))

# ───────────────────────── Handle queued input ─────────────────────────
if S.pending:
    p, S.pending = S.pending, None
    with st.spinner(T("Thinking…", "بفكّر…")):
        handle(p)

# ───────────────────────── Theme / CSS ─────────────────────────
hour = dt.datetime.now(ZoneInfo("Asia/Dubai")).hour
is_day = 6 <= hour < 18
landing = not S.messages
rtl = S.lang == "ar"

if landing and is_day:
    bg, fg = "linear-gradient(180deg,#FFF3E0 0%,#FFE2CF 55%,#FBEFE6 100%)", "#5A3E2B"
elif landing:
    bg, fg = "linear-gradient(180deg,#141A2E 0%,#2A3354 100%)", "#E8EAF6"
else:
    bg, fg = "#F3F1ED", "#2B2B2B"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700&display=swap');
html, body, .stApp, button, input, textarea {{ font-family:'Tajawal','Segoe UI',sans-serif !important; }}
#MainMenu, footer {{ visibility:hidden; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.stApp {{ background:{bg}; transition:background .9s ease; }}
[data-testid="stMain"] h1, [data-testid="stMain"] p, [data-testid="stMain"] li,
[data-testid="stMain"] span, [data-testid="stMain"] label {{ color:{fg}; }}
[data-testid="stMain"] a {{ color:#2F7D6D; }}
[data-testid="stSidebar"] {{ background:#FBF9F6; }}
[data-testid="stSidebar"] * {{ color:#3A3A3A; }}
.block-container {{ padding-bottom:9rem; max-width:760px; }}
.stButton button, [data-testid="stPopover"] button {{
  background:rgba(255,255,255,.8); color:#3B3B3B !important; border:1px solid rgba(0,0,0,.08);
  border-radius:999px; transition:all .2s; }}
.stButton button:hover, [data-testid="stPopover"] button:hover {{ background:#fff; transform:translateY(-1px); }}
[data-testid="stBottom"] > div {{ background:transparent; }}
[data-testid="stChatInput"] {{ border-radius:28px; box-shadow:0 2px 14px rgba(0,0,0,.08); }}
[data-testid="stChatInput"] textarea {{ color:#333 !important; }}
[data-testid="stChatMessage"] {{ background:rgba(255,255,255,.65); border-radius:18px; padding:.8rem 1rem;
  animation:dmfade .5s ease both; }}
[data-testid="stChatMessage"] * {{ color:#2B2B2B; }}
@keyframes dmfade {{ from {{ opacity:0; transform:translateY(8px); }} to {{ opacity:1; transform:none; }} }}
.st-key-toolbar {{ position:sticky; bottom:4.8rem; z-index:50; padding:.3rem 0; }}
.st-key-toolbar [data-testid="stHorizontalBlock"] {{ gap:.4rem; }}
.dm-hero {{ text-align:center; padding:4.5rem 0 1.5rem; animation:dmfade .8s ease both; }}
.dm-hero h1 {{ font-weight:500; font-size:2rem; margin-top:1.6rem; }}
.dm-orb {{ width:78px; height:78px; border-radius:50%; margin:0 auto; }}
.dm-orb.sun {{ background:#FFC857; animation:dmpulse 4s ease-in-out infinite;
  box-shadow:0 0 0 14px rgba(255,200,87,.28),0 0 0 32px rgba(255,200,87,.14); }}
.dm-orb.moon {{ background:transparent; box-shadow:inset -24px -6px 0 0 #F3E9C6, 0 0 38px rgba(243,233,198,.35);
  transform:rotate(-15deg); animation:dmpulse 5s ease-in-out infinite; }}
@keyframes dmpulse {{ 0%,100% {{ filter:brightness(1); }} 50% {{ filter:brightness(1.12); }} }}
{"[data-testid='stMain'], [data-testid='stSidebar'], [data-testid='stChatInput'] textarea {direction:rtl; text-align:right;}" if rtl else ""}
</style>
""", unsafe_allow_html=True)

# ───────────────────────── Landing / Chat ─────────────────────────
name = S.name.strip()
if landing:
    greet = (T(f"Hi {name}, how can I help today?", f"أهلاً {name}، أقدر أساعدكِ في إيه النهارده؟") if name
             else T("How can I help today?", "أقدر أساعدكِ في إيه النهارده؟"))
    st.markdown(f'<div class="dm-hero"><div class="dm-orb {"sun" if is_day else "moon"}"></div>'
                f'<h1>{greet}</h1></div>', unsafe_allow_html=True)

    if S.mode == "guide":
        chips = [
            (T("🧴 Ingredients", "🧴 المكونات"), T("Tell me about skincare Ingredients", "ممكن تحكيلي عن مكونات العناية بالبشرة")),
            (T("💭 Stress & skin", "💭 التوتر والبشرة"), T("How does stress affect my skin?", "التوتر بيأثر على بشرتي إزاي؟")),
            (T("😴 Sleep", "😴 النوم"), T("How does sleep affect my skin?", "النوم بيأثر على بشرتي إزاي؟")),
            (T("🥗 Nutrition", "🥗 التغذية"), T("Which foods support healthy skin?", "إيه الأكل اللي بيدعم صحة البشرة؟")),
        ]
    else:
        chips = [
            (T("🧴 Ingredients", "🧴 المكونات"), T("Evidence on skincare Ingredients", "أدلة علمية عن مكونات العناية بالبشرة")),
            (T("🧬 FLG · VDR · SOD2 · MMP1", "🧬 FLG · VDR · SOD2 · MMP1"), T("Nutrigenomics of skin: FLG, VDR, SOD2, MMP1", "التغذية الجينية للبشرة: FLG وVDR وSOD2 وMMP1")),
            (T("💭 Stress & skin", "💭 التوتر والبشرة"), T("Studies on stress and skin", "دراسات عن التوتر والبشرة")),
            (T("🥗 Nutrition", "🥗 التغذية"), T("Studies on nutrition and skin", "دراسات عن التغذية والبشرة")),
        ]
    cols = st.columns(2)
    for i, (label, prompt) in enumerate(chips):
        with cols[i % 2]:
            st.button(label, key=f"chip{i}", use_container_width=True, on_click=queue, args=(dict(text=prompt),))
else:
    for m in S.messages:
        with st.chat_message(m["role"], avatar="🌿" if m["role"] == "assistant" else None):
            if m.get("image"):
                st.image(m["image"], width=240)
            if m.get("audio"):
                st.audio(m["audio"])
            if m["content"]:
                st.markdown(m["content"])

# ───────────────────────── Toolbar: emoji · photo · voice ─────────────────────────
n = S.n
with st.container(key="toolbar"):
    c1, c2, c3, _ = st.columns([1, 1, 1, 6])

    with c1.popover("😊"):
        emojis = ["😊", "🥰", "😔", "😟", "😴", "🙏", "👍", "✨", "💧", "☀️"]
        for row in (emojis[:5], emojis[5:]):
            cols = st.columns(5)
            for col, e in zip(cols, row):
                col.button(e, key=f"emo_{e}_{n}", on_click=queue, args=(dict(text=e),))

    with c2.popover("📷"):
        tab_up, tab_cam = st.tabs([T("Upload", "رفع صورة"), T("Camera", "الكاميرا")])
        with tab_up:
            up = st.file_uploader(T("Choose a photo", "اختاري صورة"), type=["png", "jpg", "jpeg", "webp"],
                                  key=f"up_{n}", label_visibility="collapsed")
        with tab_cam:
            cam = None
            if st.checkbox(T("Open camera", "افتحي الكاميرا"), key=f"camon_{n}"):
                cam = st.camera_input(T("Take a photo", "التقطي صورة"), key=f"cam_{n}",
                                      label_visibility="collapsed")
        pic = cam or up
        cap = st.text_input(T("Add a note (optional)", "أضيفي ملاحظة (اختياري)"), key=f"cap_{n}")
        st.button(T("Send photo", "إرسال الصورة"), key=f"sendimg_{n}", disabled=pic is None,
                  on_click=queue,
                  args=(dict(text=cap, image=pic.getvalue() if pic else None,
                             mime=getattr(pic, "type", None) if pic else None),))

    with c3.popover("🎤"):
        rec = st.audio_input(T("Record a voice note", "سجّلي رسالة صوتية"), key=f"rec_{n}") \
            if hasattr(st, "audio_input") else None
        aup = st.file_uploader(T("…or upload audio", "…أو ارفعي ملف صوتي"),
                               type=["wav", "mp3", "m4a", "ogg"], key=f"aup_{n}")
        aud = rec or aup
        st.button(T("Send voice note", "إرسال الرسالة الصوتية"), key=f"sendaud_{n}", disabled=aud is None,
                  on_click=queue, args=(dict(text="", audio=aud.getvalue() if aud else None),))

# ───────────────────────── Chat input ─────────────────────────
if txt := st.chat_input(T("Message DermaMind…", "اكتبي رسالتك لـ DermaMind…")):
    S.pending = dict(text=txt)
    st.rerun()
