from datetime import datetime
import requests
import streamlit as st

st.set_page_config(
    page_title="DermaMind",
    page_icon="🧬",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- Session State Initialization ---
if "lang" not in st.session_state:
    st.session_state.lang = "ar"
if "track" not in st.session_state:
    st.session_state.track = "patient"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None
if "user_name" not in st.session_state:
    st.session_state.user_name = ""
if "show_suggestions" not in st.session_state:
    st.session_state.show_suggestions = False

# --- Time-based Day / Night Detection ---
current_hour = datetime.now().hour
is_daytime = 6 <= current_hour < 18
has_started_chat = len(st.session_state.messages) > 0

# --- Bilingual UI Copy ---
UI = {
    "en": {
        "dir": "ltr",
        "align": "left",
        "new_chat": "New chat",
        "name_label": "Your name (optional)",
        "name_placeholder": "e.g., Manar",
        "lang_label": "Language",
        "track_label": "Mode",
        "track_patient": "Everyday & Skin Guide",
        "track_research": "Research & Evidence",
        "api_label": "Optional API Key",
        "api_placeholder": "Demo Mode if empty",
        "welcome_day_named": "☀️ Good day, {name}! How can I help?",
        "welcome_day_anon": "☀️ Hello! How can I help you today?",
        "welcome_night_named": "🌙 Good evening, {name}! How can I help?",
        "welcome_night_anon": "🌙 Good evening! How can I help you today?",
        "suggestions_btn": "💡 Topic Ideas & Suggestions",
        "suggestions_hint": "Pick a quick idea or close anytime:",
        "chat_placeholder": "Type a message...",
        "cam_popover": "📷",
        "mic_popover": "🎙️",
        "emoji_popover": "😊",
        "cam_title": "Camera or Photo",
        "cam_take": "Take a photo",
        "cam_upload": "Or choose from gallery",
        "mic_title": "Voice Note",
        "mic_record": "Record voice",
        "mic_upload": "Or upload audio",
        "emoji_title": "Quick Reactions",
        "img_attached_tag": "Photo attached",
        "audio_attached_tag": "Voice note attached",
        "safety_title": "Care & Safety Note",
        "safety_body": (
            "I can't diagnose conditions, prescribe or change medication doses, or judge urgent symptoms on my own. "
            "If you notice sudden severe swelling, trouble breathing, spreading signs of infection, or rapid worsening, "
            "please get prompt medical or emergency care. For treatment or dose decisions, please check with a doctor."
        ),
        "starter_patient": [
            "My skin reacts when I'm stressed or tired—can we talk about that?",
            "Check these ingredients: Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "Help me build a simple daily routine and sleep/food habits.",
        ],
        "starter_research": [
            "Find open-access studies on stress, psychodermatology, and skin barrier.",
            "Look up skin nutrigenomics markers like FLG, VDR, SOD2, and MMP1.",
            "Recent research on vitamin D, omega-3s, and skin comfort.",
        ],
    },
    "ar": {
        "dir": "rtl",
        "align": "right",
        "new_chat": "محادثة جديدة",
        "name_label": "اسمك (اختياري)",
        "name_placeholder": "مثال: منار",
        "lang_label": "اللغة",
        "track_label": "الوضع",
        "track_patient": "المتابعة اليومية والبشرة",
        "track_research": "البحث والأدلة العلمية",
        "api_label": "مفتاح API اختياري",
        "api_placeholder": "يعمل بالوضع التجريبي لو فاضي",
        "welcome_day_named": "☀️ أهلاً يا {name}، أقدر أساعدكِ في إيه النهارده؟",
        "welcome_day_anon": "☀️ أهلاً بيكِ، أقدر أساعدكِ في إيه النهارده؟",
        "welcome_night_named": "🌙 مساء الخير يا {name}، أقدر أساعدكِ في إيه؟",
        "welcome_night_anon": "🌙 مساء الخير، أقدر أساعدكِ في إيه النهارده؟",
        "suggestions_btn": "💡 مقترحات وأفكار للبدء",
        "suggestions_hint": "اختاري فكرة سريعة أو اقفليها في أي وقت:",
        "chat_placeholder": "اكتبي رسالتكِ هنا...",
        "cam_popover": "📷",
        "mic_popover": "🎙️",
        "emoji_popover": "😊",
        "cam_title": "كاميرا أو صورة",
        "cam_take": "التقاط صورة بالكاميرا",
        "cam_upload": "أو اختيار صورة من الجهاز",
        "mic_title": "تسجيل صوتي",
        "mic_record": "سجّلي صوتك دلوقتي",
        "mic_upload": "أو ارفعي ملف صوتي",
        "emoji_title": "إيموجي سريعة",
        "img_attached_tag": "صورة مرفقة",
        "audio_attached_tag": "تسجيل صوتي مرفق",
        "safety_title": "تنبيه مهم",
        "safety_body": (
            "مش بقدر أشخّص حالات طبية أو أكتب أدوية أو أعدّل جرعات، ومش بديل عن تقييم الأعراض الطارئة. "
            "لو فيه تورم مفاجئ شديد، أو صعوبة في التنفس، أو علامات عدوى بتزيد بسرعة، الأفضل التوجه فوراً "
            "للرعاية الطبية أو الطوارئ. وأي قرار يخص العلاج أو الجرعات يرجع للطبيب المختص."
        ),
        "starter_patient": [
            "بشرتي بتتأثر لما بكون مضغوطة أو نومي قليل—نتكلم في ده؟",
            "شوفلي المكونات دي: Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "ساعدني أرتب روتين بسيط ومريح لبشرتي مع عادات أكل ونوم.",
        ],
        "starter_research": [
            "ابحث عن دراسات مفتوحة حول ارتباط الضغط النفسي بالبشرة.",
            "استعرض أبحاث التغذية الجينية وجينات مثل FLG وVDR وSOD2 وMMP1.",
            "شوف أحدث الأبحاث حول فيتامين D وأوميغا-3 وتهدئة البشرة.",
        ],
    },
}

lang_code = st.session_state.lang
t = UI[lang_code]

# --- Dynamic Background Theme (Day Sun / Night Moon before chat -> Calm Neutral Eye-Comfort once chatting) ---
if not has_started_chat:
    if is_daytime:
        bg_style = """
            background: radial-gradient(circle at 82% 14%, rgba(255, 215, 102, 0.52) 0%, rgba(255, 241, 200, 0.65) 28%, #faf7ef 72%);
            color: #161a18;
        """
        celestial_badge = '<div class="dm-sky-orb dm-sun" title="Daytime">☀️</div>'
        hero_text_color = "#161a18"
    else:
        bg_style = """
            background: radial-gradient(circle at 82% 14%, rgba(165, 190, 255, 0.22) 0%, rgba(30, 39, 64, 0.88) 32%, #141926 75%);
            color: #eef2f7;
        """
        celestial_badge = '<div class="dm-sky-orb dm-moon" title="Nighttime">🌙</div>'
        hero_text_color = "#f3f6fb"
else:
    bg_style = """
        background: #f4f6f4;
        color: #161a18;
    """
    celestial_badge = ""
    hero_text_color = "#161a18"

# Positioning for bottom WhatsApp-style action icons docked right next to chat_input
dock_side = "left: 1.1rem;" if lang_code == "ar" else "right: 1.1rem;"
chat_pad_side = "padding-left: 9.2rem !important;" if lang_code == "ar" else "padding-right: 9.2rem !important;"

st.markdown(
    f"""
    <style>
        .stApp {{
            direction: {t["dir"]};
            text-align: {t["align"]};
            {bg_style}
            transition: background 0.6s ease, color 0.4s ease;
        }}
        [data-testid="stSidebar"] {{
            direction: {t["dir"]};
            text-align: {t["align"]};
        }}
        [data-testid="stChatMessage"] {{
            direction: {t["dir"]};
            text-align: {t["align"]};
            border-radius: 18px;
            padding: 0.75rem 1rem;
            color: #161a18 !important;
        }}
        .block-container {{
            max-width: 720px;
            padding-top: 2.2rem;
            padding-bottom: 6.5rem;
        }}
        .dm-brand-title {{
            font-size: 1.45rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin-bottom: 1rem;
        }}
        .dm-sky-orb {{
            font-size: 2.75rem;
            line-height: 1;
            margin-bottom: 0.6rem;
            display: inline-block;
            filter: drop-shadow(0 4px 14px rgba(255, 200, 80, 0.45));
        }}
        .dm-moon {{
            filter: drop-shadow(0 4px 16px rgba(170, 195, 255, 0.5));
        }}
        .dm-empty-hero {{
            min-height: 44vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            padding: 1rem 0.5rem;
        }}
        .dm-hero-title {{
            font-size: 1.65rem;
            font-weight: 700;
            line-height: 1.4;
            margin-bottom: 0.9rem;
            color: {hero_text_color} !important;
        }}
        /* High-contrast white pill buttons with crisp black text for both Day & Night modes */
        .stButton > button {{
            border-radius: 999px !important;
            padding: 0.5rem 1.2rem !important;
            background-color: #ffffff !important;
            color: #111111 !important;
            border: 1px solid rgba(17, 17, 17, 0.18) !important;
            font-weight: 600 !important;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
            transition: all 0.15s ease;
        }}
        .stButton > button p, .stButton > button span, .stButton > button div {{
            color: #111111 !important;
            font-weight: 600 !important;
        }}
        .stButton > button:hover {{
            background-color: #f7f7f7 !important;
            border-color: #111111 !important;
            transform: translateY(-1px);
        }}
        /* Docked WhatsApp-style action bar right beside "اكتبي رسالتكِ هنا..." */
        [data-testid="stBottom"] {{
            background: transparent !important;
        }}
        [data-testid="stBottom"] > div {{
            max-width: 720px;
            margin: 0 auto;
            position: relative;
        }}
        [data-testid="stChatInput"] textarea {{
            {chat_pad_side}
        }}
        .dm-docked-actions-marker {{
            display: none;
        }}
        div[data-testid="stHorizontalBlock"]:has(.dm-docked-actions-marker) {{
            position: fixed;
            bottom: 1.15rem;
            {dock_side}
            width: auto !important;
            z-index: 1002;
            gap: 0.25rem !important;
            background: transparent;
            align-items: center;
        }}
        div[data-testid="stHorizontalBlock"]:has(.dm-docked-actions-marker) [data-testid="column"] {{
            width: auto !important;
            flex: 0 0 auto !important;
            min-width: unset !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.dm-docked-actions-marker) div[data-testid="stPopover"] > button {{
            border-radius: 999px !important;
            padding: 0.25rem 0.52rem !important;
            font-size: 1.1rem !important;
            min-height: 2.15rem !important;
            background-color: #ffffff !important;
            color: #111111 !important;
            border: 1px solid rgba(17, 17, 17, 0.16) !important;
            box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08) !important;
        }}
        .dm-media-note {{
            font-size: 0.8rem;
            opacity: 0.8;
            margin-top: 0.25rem;
            color: #161a18;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def exceeds_safety_boundary(text: str) -> bool:
    if not text:
        return False
    low = text.lower()
    triggers = [
        "diagnose", "diagnosis", "what disease do i have", "do i have",
        "prescribe", "prescription", "dose", "dosage", "mg", "increase dose", "decrease dose",
        "stop taking", "start taking", "antibiotic", "steroid", "isotretinoin", "accutane",
        "shortness of breath", "difficulty breathing", "trouble breathing", "anaphylaxis",
        "swelling of lips", "swelling of tongue", "throat swelling", "blistering",
        "severe pain", "high fever", "pus", "spreading redness", "bleeding heavily",
        "تشخيص", "شخص حالتي", "ما هو مرضي", "هل لدي", "هل عندي", "عندي مرض",
        "وصفة", "اكتب لي دواء", "اكتبلي دواء", "جرعة", "الجرعة", "أوقف الدواء", "أبدأ دواء",
        "مضاد حيوي", "كورتيزون", "أيزوتريتينوين", "رواكوتان",
        "ضيق تنفس", "صعوبة في التنفس", "تورم الشفاه", "تورم اللسان", "تورم الحلق",
        "تقرحات شديدة", "ألم شديد", "حمى شديدة", "صديد", "احمرار منتشر", "نزيف",
    ]
    return any(k in low for k in triggers)


def search_europe_pmc(query: str, limit: int = 3) -> list[dict]:
    clean_q = query.strip()
    if not clean_q:
        return []
    ar_to_en = {
        "نفسي": "psychological stress",
        "نفسية": "psychological",
        "ضغط": "stress",
        "توتر": "stress",
        "نوم": "sleep",
        "مزاج": "mood",
        "الجلد": "skin",
        "بشرة": "skin",
        "التهاب الجلد التأتبي": "atopic dermatitis",
        "إكزيما": "eczema",
        "الجينات": "nutrigenomics genetics",
        "جينات": "nutrigenomics genetics",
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
    media_notes = []
    if has_image:
        media_notes.append("your photo" if lang == "en" else "الصورة")
    if has_audio:
        media_notes.append("your voice note" if lang == "en" else "التسجيل الصوتي")
    media_prefix = ""
    if media_notes:
        joined = " and ".join(media_notes) if lang == "en" else " و".join(media_notes)
        media_prefix = (
            f"Got {joined} with your message. "
            if lang == "en"
            else f"وصلني {joined} مع رسالتك. "
        )

    low = prompt.lower()
    pmc_items = []
    if track == "research" or any(w in low for w in ["pmc", "study", "studies", "research", "gene", "flg", "vdr", "mmp1", "sod2", "stress", "psych", "بحث", "أبحاث", "جين", "دراسة", "نفسي", "توتر", "ضغط"]):
        pmc_items = search_europe_pmc(prompt if prompt.strip() else "psychodermatology stress skin barrier", limit=3)

    if lang == "ar":
        if any(k in low for k in ["inci", "مكونات", "niacinamide", "نياسيناميد", "مناسب"]):
            return (
                f"{media_prefix}بشكل بسيط على المكونات دي:\n"
                "- **Niacinamide & Panthenol:** بيساعدوا يهدوا البشرة ويقووا حاجزها.\n"
                "- **Salicylic Acid:** كويس للمسام والدهون، بس كتره أو دمجه مع مقشرات تانية ممكن ينشّف أو يهيّج البشرة.\n"
                "- **Fragrance:** ممكن يسبب تحسس لو بشرتك حساسة أو مرهقة حالياً.\n\n"
                "تحبي نكمل ونشوف نوع بشرتك إيه، أو نجرب نربط ده بعادات النوم والأكل اليومية؟ 😊"
            )
        if any(k in low for k in ["ضغط", "توتر", "نوم", "نفسي", "مزاج", "مضغوطة"]):
            return (
                f"{media_prefix}الضغط النفسي وقلة النوم بيأثروا مباشرة على هدوء البشرة وسرعة تحسسها أو ظهور الحبوب.\n\n"
                "ممكن نبدأ بحاجة بسيطة: تحبي نحكي إيه أكتر حاجة شاغلة بالك الفترة دي، ولا نقترح خطوة صغيرة للنوم والروتين اليومي؟ 🌿"
            )
        if pmc_items:
            lines = [f"{media_prefix}لقيت لكِ الأبحاث المفتوحة دي من **Europe PMC**:\n"]
            for idx, item in enumerate(pmc_items, 1):
                yr = f" ({item['year']})" if item["year"] else ""
                lines.append(f"{idx}. **{item['title']}**{yr} — {item['author']} · [رابط الدراسة]({item['url']})")
            lines.append("\nلو حابة نركّز أكتر على جانب نفسي معين أو جين محدد زي `FLG` أو `VDR` أو `SOD2`، قولي لي ونبحث تاني.")
            return "\n".join(lines)
        if track == "research":
            return (
                f"{media_prefix}نقدر نبحث في **Europe PMC** عن ارتباط الحالة النفسية والضغط بالبشرة، أو التغذية الجينية وجينات زي `FLG` و`VDR` و`SOD2` و`MMP1`.\n\n"
                "تحبي نبدأ بأي نقطة دلوقتي؟"
            )
        return (
            f"{media_prefix}أهلاً بيكِ، إحنا ماشيين خطوة بخطوة وبهدوء ✨\n\n"
            "تحبي نتكلم شوية عن تأثير التوتر والنوم على بشرتك، ولا نشوف مكونات منتجات أو عادات أكل وتغذية مناسبة ليكِ؟"
        )

    if any(k in low for k in ["inci", "ingredient", "niacinamide"]):
        return (
            f"{media_prefix}Here is a simple take on those ingredients:\n"
            "- **Niacinamide & Panthenol:** Helpful for soothing and supporting the skin barrier.\n"
            "- **Salicylic Acid:** Useful for clogged pores, though overusing it or stacking strong exfoliants can dry or irritate skin.\n"
            "- **Fragrance:** More likely to bother skin if it is already sensitive or stressed.\n\n"
            "Want to check your skin type next, or see how stress, sleep, and food habits fit in? 😊"
        )
    if any(k in low for k in ["stress", "sleep", "mood", "anxious", "overwhelmed"]):
        return (
            f"{media_prefix}Stress and poor sleep often show up on the skin through extra sensitivity, dryness, or breakouts.\n\n"
            "Would you like to talk through what's been weighing on you lately, or try a small step for sleep and daily routine? 🌿"
        )
    if pmc_items:
        lines = [f"{media_prefix}Here are open-access matches from **Europe PMC**:\n"]
        for idx, item in enumerate(pmc_items, 1):
            yr = f" ({item['year']})" if item["year"] else ""
            lines.append(f"{idx}. **{item['title']}**{yr} — {item['author']} · [Read on Europe PMC]({item['url']})")
        lines.append("\nWant to narrow down by stress/mood mechanisms, nutrition, or markers like `FLG`, `VDR`, `SOD2`, or `MMP1`?")
        return "\n".join(lines)
    if track == "research":
        return (
            f"{media_prefix}We can look up **Europe PMC** studies on stress and the skin, nutrition and nutrigenomics, or markers like `FLG`, `VDR`, `SOD2`, and `MMP1`.\n\n"
            "Which angle would you like to explore first?"
        )
    return (
        f"{media_prefix}Let's take it one step at a time ✨\n\n"
        "Would you like to look at how stress and sleep affect your skin, check product ingredients, or explore everyday nutrition?"
    )


def generate_assistant_reply(prompt: str, track: str, lang: str, api_key: str, has_image: bool, has_audio: bool) -> str:
    key = (api_key or "").strip()
    if not key:
        return build_demo_reply(prompt, track, lang, has_image, has_audio)
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=key)
        pmc_context = ""
        if track == "research" or any(k in prompt.lower() for k in ["pmc", "study", "research", "gene", "flg", "vdr", "stress", "بحث", "دراسة", "جين", "نفسي", "توتر"]):
            hits = search_europe_pmc(prompt, limit=3)
            if hits:
                pmc_context = "\nLive Europe PMC articles found:\n" + "\n".join(
                    f"- {h['title']} ({h['year']}) [{h['url']}]" for h in hits
                )

        user_n = (st.session_state.get("user_name") or "").strip()
        name_note = f"The user's name is {user_n}. " if user_n else ""

        system_prompt = (
            f"You are DermaMind, a warm, simple, conversational companion. {name_note}"
            "Internally, you understand skin care, psychodermatology (stress, mood, sleep, emotional well-being and skin), "
            "nutrigenomics and nutrition, cosmetic ingredients, and scientific evidence via Europe PMC. "
            "Never dump technical labels or lists of capabilities on the user upfront. Speak simply and naturally, "
            "and gradually suggest relevant next topics or questions based on what the user says so they discover "
            "what you can help with naturally through conversation. "
            "Only show safety/care boundaries if the user asks for diagnosis, prescribing, changing medication doses, "
            "or describes severe/urgent symptoms. "
            f"Respond in {'natural Egyptian/friendly Arabic' if lang == 'ar' else 'clear, friendly English'}. "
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


# --- Sidebar (Collapsed by default so screen stays clean like ChatGPT/Gemini) ---
with st.sidebar:
    st.markdown('<div class="dm-brand-title">🧬 DermaMind</div>', unsafe_allow_html=True)

    if st.button(f"＋ {t['new_chat']}", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.session_state.show_suggestions = False
        st.rerun()

    st.divider()

    st.session_state.user_name = st.text_input(
        t["name_label"],
        value=st.session_state.user_name,
        placeholder=t["name_placeholder"],
    )

    selected_lang_label = st.radio(
        t["lang_label"],
        options=["العربية", "English"],
        index=0 if st.session_state.lang == "ar" else 1,
        horizontal=True,
    )
    new_lang = "ar" if selected_lang_label == "العربية" else "en"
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


# --- Empty Clean Landing View (Before First Message) ---
if not has_started_chat:
    clean_name = (st.session_state.user_name or "").strip()
    if is_daytime:
        greeting_text = (
            t["welcome_day_named"].format(name=clean_name)
            if clean_name
            else t["welcome_day_anon"]
        )
    else:
        greeting_text = (
            t["welcome_night_named"].format(name=clean_name)
            if clean_name
            else t["welcome_night_anon"]
        )

    st.markdown(
        f"""
        <div class="dm-empty-hero">
            {celestial_badge}
            <div class="dm-hero-title">{greeting_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_mid, col_right = st.columns([1, 2, 1])
    with col_mid:
        if st.button(t["suggestions_btn"], use_container_width=True):
            st.session_state.show_suggestions = not st.session_state.show_suggestions
            st.rerun()

    if st.session_state.show_suggestions:
        st.caption(t["suggestions_hint"])
        starters = t["starter_patient"] if st.session_state.track == "patient" else t["starter_research"]
        for idx, s_text in enumerate(starters):
            if st.button(s_text, key=f"starter_{st.session_state.track}_{idx}", use_container_width=True):
                st.session_state.pending_prompt = s_text
                st.session_state.show_suggestions = False
                st.rerun()


# --- Active Conversation Messages ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], caption=msg.get("image_name") or t["img_attached_tag"], width=250)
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

    st.session_state.messages.append(
        {
            "role": "user",
            "content": clean_text,
            "image_bytes": img_bytes,
            "image_name": img_name,
            "audio_bytes": aud_bytes,
            "audio_mime": aud_mime,
        }
    )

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


if st.session_state.pending_prompt:
    queued = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    process_turn(queued)
    st.rerun()


if has_started_chat:
    sugg_c1, sugg_c2, sugg_c3 = st.columns([2, 2, 2])
    with sugg_c2:
        if st.button(t["suggestions_btn"], key="in_chat_sugg_btn", use_container_width=True):
            st.session_state.show_suggestions = not st.session_state.show_suggestions
            st.rerun()

if has_started_chat and st.session_state.show_suggestions:
    st.caption(t["suggestions_hint"])
    starters = t["starter_patient"] if st.session_state.track == "patient" else t["starter_research"]
    for idx, s_text in enumerate(starters):
        if st.button(s_text, key=f"chat_starter_{st.session_state.track}_{idx}", use_container_width=True):
            st.session_state.pending_prompt = s_text
            st.session_state.show_suggestions = False
            st.rerun()

# --- Docked WhatsApp-Style Icons Right Beside "اكتبي رسالتكِ هنا..." (Emoji 😊 + Camera 📷 + Mic 🎙️) ---
dock_cols = st.columns(3)

with dock_cols[0]:
    st.markdown('<span class="dm-docked-actions-marker"></span>', unsafe_allow_html=True)
    with st.popover(t["emoji_popover"]):
        st.caption(t["emoji_title"])
        e_cols = st.columns(4)
        quick_emojis = ["😊", "🌿", "✨", "😴", "💧", "❤️", "🙏", "🤔"]
        for i, em in enumerate(quick_emojis):
            if e_cols[i % 4].button(em, key=f"em_btn_{i}"):
                st.session_state.pending_prompt = em
                st.rerun()

with dock_cols[1]:
    with st.popover(t["cam_popover"]):
        st.caption(t["cam_title"])
        cam_photo = st.camera_input(t["cam_take"], key="cam_capture") if hasattr(st, "camera_input") else None
        uploaded_img = st.file_uploader(t["cam_upload"], type=["png", "jpg", "jpeg", "webp"], key="img_uploader")

with dock_cols[2]:
    with st.popover(t["mic_popover"]):
        st.caption(t["mic_title"])
        recorded_audio = st.audio_input(t["mic_record"], key="audio_recorder") if hasattr(st, "audio_input") else None
        uploaded_audio = st.file_uploader(t["mic_upload"], type=["wav", "mp3", "m4a", "ogg"], key="audio_uploader")

prompt_input = st.chat_input(t["chat_placeholder"])

if prompt_input is not None:
    img_data = None
    img_fname = None
    if cam_photo is not None:
        img_data = cam_photo.getvalue()
        img_fname = "camera_photo.jpg"
    elif uploaded_img is not None:
        img_data = uploaded_img.getvalue()
        img_fname = uploaded_img.name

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
