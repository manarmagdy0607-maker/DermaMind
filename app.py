import os
import json
import requests
import streamlit as st

st.set_page_config(
    page_title="DermaMind",
    page_icon="🧬",
    layout="centered",
    initial_sidebar_state="expanded",
)

# --- Session State Initialization ---
if "lang" not in st.session_state:
    st.session_state.lang = "en"  # Default English for competition judges, 1-click switch to Arabic
if "track" not in st.session_state:
    st.session_state.track = "patient"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# --- Bilingual UI Copy ---
UI = {
    "en": {
        "dir": "ltr",
        "align": "left",
        "brand_sub": "Dermatology · Gut–Skin Axis · Nutrigenomics · Cosmetic Science",
        "new_chat": "New chat",
        "lang_label": "Language",
        "track_label": "Mode",
        "track_patient": "Everyday & Skin Guide",
        "track_research": "Research & Evidence",
        "api_label": "Optional API Key (Demo Mode if empty)",
        "api_placeholder": "sk-ant-... or leave blank for Demo Mode",
        "demo_badge": "Interactive Prototype · Demo Mode active (connect an API key anytime for live model responses)",
        "welcome_title": "How can I help with skin, nutrition, or research today?",
        "welcome_sub": "Ask a question, share an image or voice note, or start with one of the prompts below.",
        "chat_placeholder": "Message DermaMind...",
        "attach_popover": "Add photo or voice note",
        "img_label": "Upload photo (e.g., product label or routine context)",
        "audio_label": "Upload or record voice note",
        "audio_record_label": "Record voice note",
        "audio_upload_label": "Or upload an audio file",
        "img_attached_tag": "Photo attached",
        "audio_attached_tag": "Voice note attached",
        "safety_title": "Safety & Care Boundary",
        "safety_body": (
            "I cannot provide a medical diagnosis, prescribe or change medication doses, "
            "or evaluate urgent/severe symptoms on my own. If you or someone nearby is experiencing "
            "sudden severe swelling, trouble breathing, spreading signs of infection, or rapid/severe "
            "worsening, please seek prompt in-person medical care or emergency services. "
            "For ongoing treatment plans or medication changes, please check directly with a qualified clinician."
        ),
        "starter_patient": [
            "Help me build a gentle daily skincare routine and check how gut health affects my skin.",
            "Check these cosmetic ingredients (INCI): Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "Prepare a clear summary of my skin & nutrition questions before a clinic visit.",
        ],
        "starter_research": [
            "Search Europe PMC for recent open-access studies on the gut-skin microbiome axis and atopic dermatitis.",
            "Explore nutrigenomics and skin markers like FLG, VDR, SOD2, and MMP1 in current literature.",
            "Summarize evidence nuances around vitamin D, omega-3s, and barrier repair in skin research.",
        ],
        "pmc_found": "Live Europe PMC literature matches",
        "pmc_none": "No direct Europe PMC articles matched that exact query; try broader scientific terms.",
    },
    "ar": {
        "dir": "rtl",
        "align": "right",
        "brand_sub": "الجلدية · محور الأمعاء والجلد · التغذية الجينية · علوم التجميل",
        "new_chat": "محادثة جديدة",
        "lang_label": "اللغة",
        "track_label": "الوضع",
        "track_patient": "المتابعة اليومية والبشرة",
        "track_research": "البحث والأدلة العلمية",
        "api_label": "مفتاح API اختياري (يعمل بالوضع التجريبي تلقائياً)",
        "api_placeholder": "اتركه فارغاً لتجربة الوضع التجريبي أو أدخل المفتاح",
        "demo_badge": "نموذج أولي تفاعلي · الوضع التجريبي مفعّل (يمكن ربط مفتاح API في أي وقت)",
        "welcome_title": "كيف يمكنني مساعدتك اليوم في البشرة أو التغذية أو البحث؟",
        "welcome_sub": "اكتب سؤالك، أو أرفق صورة أو تسجيلاً صوتياً، أو ابدأ بأحد الاقتراحات التالية.",
        "chat_placeholder": "اكتب رسالتك إلى DermaMind...",
        "attach_popover": "إضافة صورة أو تسجيل صوتي",
        "img_label": "ارفع صورة (مثل عبوة منتج أو سياق روتين)",
        "audio_label": "سجّل أو ارفع تسجيلاً صوتياً",
        "audio_record_label": "تسجيل صوتي",
        "audio_upload_label": "أو ارفع ملفاً صوتياً",
        "img_attached_tag": "صورة مرفقة",
        "audio_attached_tag": "تسجيل صوتي مرفق",
        "safety_title": "حدود الأمان والرعاية",
        "safety_body": (
            "لا يمكنني تقديم تشخيص طبي أو وصف أدوية أو تعديل جرعات علاجية، كما لا يمكنني تقييم "
            "الأعراض الحادة أو الطارئة بمفردي. إذا كان هناك تورم شديد مفاجئ، أو صعوبة في التنفس، "
            "أو علامات عدوى متزايدة، أو تدهور سريع، يُرجى التوجه فوراً للرعاية الطبية أو الطوارئ. "
            "أما قرارات العلاج أو تغيير الجرعات فمرجعها المباشر الطبيب المختص."
        ),
        "starter_patient": [
            "ساعدني في ترتيب روتين عناية لطيف بالبشرة وفهم ارتباط صحة الأمعاء بالجلد.",
            "افحص مكونات المنتج التجميلي (INCI): Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "رتّب لي ملخصاً واضحاً لأسئلتي وملاحظاتي قبل زيارة العيادة.",
        ],
        "starter_research": [
            "ابحث في Europe PMC عن أحدث الأبحاث المفتوحة حول محور ميكروبيوم الأمعاء والجلد والتهاب الجلد التأتبي.",
            "استعرض الأدلة العلمية حول الجينات المرتبطة بالبشرة مثل FLG وVDR وSOD2 وMMP1.",
            "لخّص الفروق البحثية حول فيتامين D وأوميغا-3 وحاجز البشرة.",
        ],
        "pmc_found": "نتائج بحث حية من Europe PMC",
        "pmc_none": "لم تظهر مقالات مطابقة مباشرة في Europe PMC؛ جرّب كلمات علمية أوسع.",
    },
}

# --- Custom Styling (Calm Chat-First Gemini/ChatGPT Look + RTL/LTR) ---
lang_code = st.session_state.lang
t = UI[lang_code]
is_rtl = lang_code == "ar"

st.markdown(
    f"""
    <style>
        .stApp {{
            direction: {t["dir"]};
            text-align: {t["align"]};
        }}
        [data-testid="stSidebar"] {{
            direction: {t["dir"]};
            text-align: {t["align"]};
        }}
        [data-testid="stChatMessage"] {{
            direction: {t["dir"]};
            text-align: {t["align"]};
        }}
        .block-container {{
            max-width: 780px;
            padding-top: 2rem;
            padding-bottom: 6.5rem;
        }}
        .dm-brand-title {{
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin-bottom: 0.15rem;
        }}
        .dm-brand-sub {{
            font-size: 0.85rem;
            opacity: 0.72;
            margin-bottom: 1.1rem;
        }}
        .dm-welcome-box {{
            padding: 1.4rem 0 1rem 0;
        }}
        .dm-welcome-title {{
            font-size: 1.45rem;
            font-weight: 600;
            line-height: 1.35;
            margin-bottom: 0.35rem;
        }}
        .dm-welcome-sub {{
            font-size: 0.95rem;
            opacity: 0.78;
            line-height: 1.5;
        }}
        .dm-demo-pill {{
            display: inline-block;
            font-size: 0.78rem;
            opacity: 0.75;
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            border: 1px solid rgba(128, 128, 128, 0.25);
            margin-bottom: 0.8rem;
        }}
        .dm-media-note {{
            font-size: 0.8rem;
            opacity: 0.8;
            margin-top: 0.25rem;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def exceeds_safety_boundary(text: str) -> bool:
    """Detect only when the user asks for diagnosis, medication/dose changes, or acute red flags."""
    if not text:
        return False
    low = text.lower()
    triggers = [
        # Diagnosis / prescription / dosage requests
        "diagnose", "diagnosis", "what disease do i have", "do i have",
        "prescribe", "prescription", "dose", "dosage", "mg", "increase dose", "decrease dose",
        "stop taking", "start taking", "antibiotic", "steroid", "isotretinoin", "accutane",
        # Red-flag / urgent symptoms
        "shortness of breath", "difficulty breathing", "trouble breathing", "anaphylaxis",
        "swelling of lips", "swelling of tongue", "throat swelling", "blistering",
        "severe pain", "high fever", "pus", "spreading redness", "bleeding heavily",
        # Arabic equivalents
        "تشخيص", "شخص حالتي", "ما هو مرضي", "هل لدي", "هل عندي",
        "وصفة", "اكتب لي دواء", "جرعة", "الجرعة", "أوقف الدواء", "أبدأ دواء",
        "مضاد حيوي", "كورتيزون", "أيزوتريتينوين", "رواكوتان",
        "ضيق تنفس", "صعوبة في التنفس", "تورم الشفاه", "تورم اللسان", "تورم الحلق",
        "تقرحات شديدة", "ألم شديد", "حمى شديدة", "صديد", "احمرار منتشر", "نزيف",
    ]
    return any(k in low for k in triggers)


def search_europe_pmc(query: str, limit: int = 3) -> list[dict]:
    """Query Europe PMC REST API for real open-access citations."""
    clean_q = query.strip()
    if not clean_q:
        return []
    ar_to_en = {
        "ميكروبيوم": "microbiome",
        "الأمعاء": "gut",
        "الجلد": "skin",
        "التهاب الجلد التأتبي": "atopic dermatitis",
        "إكزيما": "eczema",
        "الجينات": "genetics",
        "تغذية": "nutrition",
        "فيتامين": "vitamin",
        "أوميغا": "omega-3",
        "حاجز البشرة": "skin barrier",
    }
    search_terms = clean_q
    for ar_k, en_v in ar_to_en.items():
        if ar_k in search_terms:
            search_terms = search_terms.replace(ar_k, f" {en_v} ")

    params = {
        "query": f"({search_terms}) AND OPEN_ACCESS:y",
        "resultType": "lite",
        "pageSize": limit,
        "format": "json",
    }
    try:
        resp = requests.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params=params, timeout=6)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("resultList", {}).get("result", [])
        out = []
        for item in results[:limit]:
            pmid = item.get("pmid") or item.get("id") or ""
            pmcid = item.get("pmcid") or ""
            title = item.get("title") or "Untitled article"
            author = item.get("authorString") or "Authors listed on Europe PMC"
            year = item.get("pubYear") or ""
            url = f"https://europepmc.org/article/PMC/{pmcid}" if pmcid else (
                f"https://europepmc.org/article/MED/{pmid}" if pmid else "https://europepmc.org/"
            )
            out.append({"title": title, "author": author, "year": year, "url": url})
        return out
    except Exception:
        return []


def build_demo_reply(prompt: str, track: str, lang: str, has_image: bool, has_audio: bool) -> str:
    """Generate a helpful, calm response in Demo Mode without upfront disclaimers."""
    media_notes = []
    if has_image:
        media_notes.append("your attached photo" if lang == "en" else "الصورة المرفقة")
    if has_audio:
        media_notes.append("your voice note" if lang == "en" else "التسجيل الصوتي المرفق")
    media_prefix = ""
    if media_notes:
        joined = " and ".join(media_notes) if lang == "en" else " و".join(media_notes)
        media_prefix = (
            f"I received {joined} alongside your message. "
            if lang == "en"
            else f"تم استلام {joined} مع رسالتك. "
        )

    low = prompt.lower()
    pmc_items = []
    if track == "research" or any(w in low for w in ["pmc", "study", "studies", "research", "gene", "flg", "vdr", "mmp1", "sod2", "microbiome", "بحث", "أبحاث", "جين", "دراسة", "ميكروبيوم"]):
        pmc_items = search_europe_pmc(prompt if prompt.strip() else "gut skin axis microbiome dermatology", limit=3)

    if lang == "ar":
        if "inci" in low or "مكونات" in low or "niacinamide" in low or "نياسيناميد" in low:
            body = (
                f"{media_prefix}في قراءة سريعة لمكونات **INCI** الشائعة:\n"
                "- **Niacinamide & Panthenol:** يدعمان تهدئة البشرة وتقوية حاجزها المائي والدهني.\n"
                "- **Salicylic Acid:** مقشّر بيتا هيدروكسي (BHA) يذيب الدهون داخل المسام، لكن الإفراط فيه أو دمجه مع مقشّرات قوية قد يسبب جفافاً أو تحسساً.\n"
                "- **Fragrance (العطر):** قد يثير الحساسية لدى البشرة الحساسة أو المتهيجة.\n\n"
                "إذا أحببت، شارك نوع بشرتك أو ما إذا كان المنتج يُشطف أم يبقى على البشرة لنرتب طريقة تجربته بأمان."
            )
        elif "ملخص" in low or "زيارة" in low or "summary" in low or "visit" in low:
            body = (
                f"{media_prefix}إليك صياغة مرتبة لملخص ما قبل الزيارة:\n"
                "1. **الملاحظة الأساسية:** متى بدأت وكيف تتغير خلال اليوم أو الأسبوع؟\n"
                "2. **السياق اليومي والغذائي:** الروتين الحالي، النوم، التوتر، وأي أطعمة أو مكملات مرتبطة بالملاحظة.\n"
                "3. **الأسئلة للطبيب أو المختص:** ما الذي تود توضيحه أو التحقق منه في الموعد؟\n\n"
                "اكتب تفاصيلك أو ملاحظاتك هنا وسأرتبها لك في نقاط جاهزة للطباعة أو النسخ."
            )
        elif pmc_items:
            lines = [f"{media_prefix}إليك أبرز النتائج الحية المسترجعة من **Europe PMC**:\n"]
            for idx, item in enumerate(pmc_items, 1):
                yr = f" ({item['year']})" if item["year"] else ""
                lines.append(f"{idx}. **{item['title']}**{yr} — {item['author']} · [رابط المقال]({item['url']})")
            lines.append("\nإذا أردت تضييق البحث على جين معين (مثل `FLG` أو `VDR`) أو محور غذائي محدد، اكتب الكلمات المفتاحية وسأبحث لك مجدداً.")
            body = "\n".join(lines)
        else:
            if track == "research":
                body = (
                    f"{media_prefix}في مسار **البحث والأدلة العلمية**، يمكننا ربط صحة الجلد بمحور الأمعاء والميكروبيوم، والتغذية الجينية (`Nutrigenomics`)، ومؤشرات مثل `FLG` و`VDR` و`SOD2` و`MMP1`، والتمييز بين الأدلة التأسيسية والسريرية.\n\n"
                    "ما الفرضية أو المحور العلمي الذي تود أن نبحث عنه في **Europe PMC** الآن؟"
                )
            else:
                body = (
                    f"{media_prefix}صحة البشرة تتأثر بعوامل مترابطة تشمل قوة الحاجز الواقي، وتوازن الروتين اليومي، وصحة الجهاز الهضمي والتغذية.\n\n"
                    "أخبرني بما يهمك الآن—سواء ترتيب روتين بسيط، أو فهم ارتباط الأمعاء بالبشرة، أو قراءة مكونات منتج—وسنسير فيه خطوة بخطوة."
                )
        return body

    # English responses
    if "inci" in low or "ingredient" in low or "niacinamide" in low:
        body = (
            f"{media_prefix}Here is a quick look at those **INCI** ingredients:\n"
            "- **Niacinamide & Panthenol:** Support skin comfort, hydration, and barrier resilience.\n"
            "- **Salicylic Acid:** An oil-soluble BHA helpful for pore congestion, though frequent use or layering strong actives can cause dryness or irritation.\n"
            "- **Fragrance:** A common potential sensitizer if your skin is reactive or compromised.\n\n"
            "If you share your skin type or whether it is a wash-off or leave-on product, we can tailor how to approach it."
        )
    elif "summary" in low or "visit" in low:
        body = (
            f"{media_prefix}Here is a clean pre-visit note structure:\n"
            "1. **Main Observation:** When it started and how it fluctuates over time.\n"
            "2. **Daily & Nutrition Context:** Current routine, sleep, stress, diet, or supplements.\n"
            "3. **Questions for Your Clinician:** What you want clarified at your appointment.\n\n"
            "Paste your notes or answers here and I can organize them into a concise summary."
        )
    elif pmc_items:
        lines = [f"{media_prefix}Here are live open-access matches from **Europe PMC**:\n"]
        for idx, item in enumerate(pmc_items, 1):
            yr = f" ({item['year']})" if item["year"] else ""
            lines.append(f"{idx}. **{item['title']}**{yr} — {item['author']} · [View on Europe PMC]({item['url']})")
        lines.append("\nWant to narrow down by a specific marker (such as `FLG`, `VDR`, `SOD2`, or `MMP1`) or topic? Just share the terms.")
        body = "\n".join(lines)
    else:
        if track == "research":
            body = (
                f"{media_prefix}In **Research & Evidence** mode, we can explore the gut–skin axis, nutrigenomics, skin markers (`FLG`, `VDR`, `SOD2`, `MMP1`), and live open-access literature via **Europe PMC**.\n\n"
                "What research question or marker would you like to examine first?"
            )
        else:
            body = (
                f"{media_prefix}Skin comfort and clarity often reflect a balance of gentle daily care, barrier support, nutrition, and the gut–skin connection.\n\n"
                "Tell me what you'd like to focus on—building a simple routine, checking ingredients, or exploring gut–skin nutrition—and we can take it step by step."
            )
    return body


def generate_assistant_reply(prompt: str, track: str, lang: str, api_key: str, has_image: bool, has_audio: bool) -> str:
    """Use Anthropic API if key is provided, otherwise fall back cleanly to Demo Mode."""
    key = (api_key or "").strip()
    if not key:
        return build_demo_reply(prompt, track, lang, has_image, has_audio)

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=key)
        pmc_context = ""
        if track == "research" or any(k in prompt.lower() for k in ["pmc", "study", "research", "gene", "flg", "vdr", "microbiome", "بحث", "دراسة", "جين"]):
            hits = search_europe_pmc(prompt, limit=3)
            if hits:
                pmc_context = "\nLive Europe PMC articles found:\n" + "\n".join(
                    f"- {h['title']} ({h['year']}) [{h['url']}]" for h in hits
                )

        system_prompt = (
            "You are DermaMind, a calm, friendly AI assistant focused on dermatology education, "
            "the gut-skin axis, nutrigenomics, and cosmetic science. "
            "Do NOT start normal responses with disclaimers. Only address safety boundaries if the user "
            "asks for diagnosis, prescribing, changing medication doses, or reports severe/urgent symptoms. "
            f"Respond in {'Arabic' if lang == 'ar' else 'English'}. "
            f"Active mode: {track}.{pmc_context}"
        )

        history_payload = []
        for m in st.session_state.messages[-8:]:
            if m["role"] in ("user", "assistant"):
                history_payload.append({"role": m["role"], "content": m["content"]})
        if not history_payload or history_payload[-1]["content"] != prompt:
            history_payload.append({"role": "user", "content": prompt})

        msg = client.messages.create(
            model="claude-3-5-sonnet-latest",
            max_tokens=800,
            system=system_prompt,
            messages=history_payload,
        )
        return msg.content[0].text
    except Exception:
        return build_demo_reply(prompt, track, lang, has_image, has_audio)


# --- Sidebar (Minimal & Friendly) ---
with st.sidebar:
    st.markdown('<div class="dm-brand-title">🧬 DermaMind</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="dm-brand-sub">{t["brand_sub"]}</div>', unsafe_allow_html=True)

    if st.button(f"＋ {t['new_chat']}", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

    st.divider()

    selected_lang_label = st.radio(
        t["lang_label"],
        options=["English", "العربية"],
        index=0 if st.session_state.lang == "en" else 1,
        horizontal=True,
    )
    new_lang = "en" if selected_lang_label == "English" else "ar"
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.rerun()

    track_options = [t["track_patient"], t["track_research"]]
    current_track_idx = 0 if st.session_state.track == "patient" else 1
    chosen_track = st.radio(t["track_label"], options=track_options, index=current_track_idx)
    st.session_state.track = "patient" if chosen_track == track_options[0] else "research"

    api_key_input = st.text_input(
        t["api_label"],
        value=st.session_state.get("api_key", ""),
        placeholder=t["api_placeholder"],
        type="password",
    )
    st.session_state.api_key = api_key_input


# --- Main Chat Canvas ---
if not (st.session_state.get("api_key") or "").strip():
    st.markdown(f'<div class="dm-demo-pill">{t["demo_badge"]}</div>', unsafe_allow_html=True)

if not st.session_state.messages:
    st.markdown(
        f"""
        <div class="dm-welcome-box">
            <div class="dm-welcome-title">{t["welcome_title"]}</div>
            <div class="dm-welcome-sub">{t["welcome_sub"]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    starters = t["starter_patient"] if st.session_state.track == "patient" else t["starter_research"]
    for idx, s_text in enumerate(starters):
        if st.button(s_text, key=f"starter_{st.session_state.track}_{idx}", use_container_width=True):
            st.session_state.pending_prompt = s_text
            st.rerun()

# Render conversation history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], caption=msg.get("image_name") or t["img_attached_tag"], width=260)
        if msg.get("audio_bytes"):
            st.audio(msg["audio_bytes"], format=msg.get("audio_mime") or "audio/wav")
            st.markdown(f'<div class="dm-media-note">🎙️ {t["audio_attached_tag"]}</div>', unsafe_allow_html=True)
        if msg.get("content"):
            st.markdown(msg["content"])
        if msg.get("safety_triggered"):
            with st.expander(f"⚠️ {t['safety_title']}", expanded=True):
                st.write(t["safety_body"])


def process_turn(user_text: str, img_bytes=None, img_name=None, aud_bytes=None, aud_mime=None):
    clean_text = (user_text or "").strip()
    if not clean_text and img_bytes is not None:
        clean_text = t["img_attached_tag"]
    elif not clean_text and aud_bytes is not None:
        clean_text = t["audio_attached_tag"]

    if not clean_text and img_bytes is None and aud_bytes is None:
        return

    triggered = exceeds_safety_boundary(clean_text)

    user_msg = {
        "role": "user",
        "content": clean_text,
        "image_bytes": img_bytes,
        "image_name": img_name,
        "audio_bytes": aud_bytes,
        "audio_mime": aud_mime,
    }
    st.session_state.messages.append(user_msg)

    reply_text = generate_assistant_reply(
        prompt=clean_text,
        track=st.session_state.track,
        lang=st.session_state.lang,
        api_key=st.session_state.get("api_key", ""),
        has_image=img_bytes is not None,
        has_audio=aud_bytes is not None,
    )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": reply_text,
            "safety_triggered": triggered,
        }
    )


# Handle starter button click
if st.session_state.pending_prompt:
    queued = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    process_turn(queued)
    st.rerun()

# Attachment popover (Image + Voice Note) kept clean right above the chat bar
with st.popover(f"📎 {t['attach_popover']}"):
    uploaded_img = st.file_uploader(t["img_label"], type=["png", "jpg", "jpeg", "webp"], key="img_uploader")
    recorded_audio = None
    if hasattr(st, "audio_input"):
        recorded_audio = st.audio_input(t["audio_record_label"], key="audio_recorder")
    uploaded_audio = st.file_uploader(t["audio_upload_label"], type=["wav", "mp3", "m4a", "ogg"], key="audio_uploader")

prompt_input = st.chat_input(t["chat_placeholder"])

if prompt_input is not None:
    img_data = uploaded_img.getvalue() if uploaded_img is not None else None
    img_fname = uploaded_img.name if uploaded_img is not None else None

    aud_data = None
    aud_type = None
    if recorded_audio is not None:
        aud_data = recorded_audio.getvalue()
        aud_type = getattr(recorded_audio, "type", None) or "audio/wav"
    elif uploaded_audio is not None:
        aud_data = uploaded_audio.getvalue()
        aud_type = getattr(uploaded_audio, "type", None) or "audio/mpeg"

    process_turn(
        user_text=prompt_input,
        img_bytes=img_data,
        img_name=img_fname,
        aud_bytes=aud_data,
        aud_mime=aud_type,
    )
    st.rerun()
