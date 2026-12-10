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
    st.session_state.lang = "en"
if "track" not in st.session_state:
    st.session_state.track = "patient"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# --- Bilingual UI Copy (Ultra-Clean, Friendly, No Clutter Under Brand Name) ---
UI = {
    "en": {
        "dir": "ltr",
        "align": "left",
        "new_chat": "New chat",
        "lang_label": "Language",
        "track_label": "Mode",
        "track_patient": "Everyday & Skin Guide",
        "track_research": "Research & Evidence",
        "api_label": "Optional API Key",
        "api_placeholder": "Demo Mode active if blank",
        "welcome_title": "How can I help today?",
        "welcome_sub": "Ask about your skin, stress or sleep, nutrition, or research—or attach a photo or voice note.",
        "chat_placeholder": "Message DermaMind...",
        "attach_popover": "Add photo or voice note",
        "img_label": "Upload a photo",
        "audio_record_label": "Record a voice note",
        "audio_upload_label": "Or upload an audio file",
        "img_attached_tag": "Photo attached",
        "audio_attached_tag": "Voice note attached",
        "safety_title": "Care & Safety Note",
        "safety_body": (
            "I can't diagnose conditions, prescribe or change medication doses, or judge urgent symptoms on my own. "
            "If you notice sudden severe swelling, trouble breathing, spreading signs of infection, or rapid worsening, "
            "please get prompt medical or emergency care. For treatment or dose decisions, please check with a doctor."
        ),
        "starter_patient": [
            "My skin flares up when I'm stressed or not sleeping well—can we talk through that?",
            "Check these ingredients for me: Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "Help me put together a simple, calm routine and nutrition habits for my skin.",
        ],
        "starter_research": [
            "Find open-access studies on stress, psychodermatology, and skin barrier function.",
            "Look up skin nutrigenomics and markers like FLG, VDR, SOD2, and MMP1.",
            "Check recent literature on vitamin D, omega-3s, and skin inflammation.",
        ],
    },
    "ar": {
        "dir": "rtl",
        "align": "right",
        "new_chat": "محادثة جديدة",
        "lang_label": "اللغة",
        "track_label": "الوضع",
        "track_patient": "المتابعة اليومية والبشرة",
        "track_research": "البحث والأدلة العلمية",
        "api_label": "مفتاح API اختياري",
        "api_placeholder": "يعمل بالوضع التجريبي إذا تركته فارغاً",
        "welcome_title": "أقدر أساعدكِ في إيه النهارده؟",
        "welcome_sub": "احكي عن بشرتك، أو الضغط والنوم، أو التغذية والأبحاث—أو ابعتي صورة أو تسجيل صوتي.",
        "chat_placeholder": "اكتبي رسالتكِ هنا...",
        "attach_popover": "إضافة صورة أو تسجيل صوتي",
        "img_label": "ارفع صورة",
        "audio_record_label": "سجّل مقطع صوتي",
        "audio_upload_label": "أو ارفع ملف صوتي",
        "img_attached_tag": "صورة مرفقة",
        "audio_attached_tag": "تسجيل صوتي مرفق",
        "safety_title": "تنبيه مهم",
        "safety_body": (
            "مش بقدر أشخّص حالات طبية أو أكتب أدوية أو أعدّل جرعات، ومش بديل عن تقييم الأعراض الطارئة. "
            "لو فيه تورم مفاجئ شديد، أو صعوبة في التنفس، أو علامات عدوى بتزيد بسرعة، الأفضل التوجه فوراً "
            "للرعاية الطبية أو الطوارئ. وأي قرار يخص العلاج أو الجرعات يرجع للطبيب المختص."
        ),
        "starter_patient": [
            "بشرتي بتتأثر جداً لما بكون مضغوطة أو نومي قليل—نقدر نتكلم في ده؟",
            "شوفلي المكونات دي مناسبة ولا لأ: Niacinamide, Panthenol, Salicylic Acid, Fragrance.",
            "ساعدني أرتب روتين بسيط ومريح لبشرتي مع شوية عادات أكل ونوم.",
        ],
        "starter_research": [
            "ابحث عن دراسات مفتوحة حول ارتباط الضغط النفسي بالبشرة وحاجز الجلد.",
            "استعرض أبحاث التغذية الجينية وجينات البشرة مثل FLG وVDR وSOD2 وMMP1.",
            "شوف أحدث الأبحاث حول فيتامين D وأوميغا-3 وتهدئة التهابات الجلد.",
        ],
    },
}

lang_code = st.session_state.lang
t = UI[lang_code]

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
            border-radius: 16px;
            padding: 0.75rem 1rem;
        }}
        .block-container {{
            max-width: 740px;
            padding-top: 2.5rem;
            padding-bottom: 6.5rem;
        }}
        .dm-brand-title {{
            font-size: 1.5rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin-bottom: 1rem;
        }}
        .dm-welcome-box {{
            padding: 1.75rem 0 1.25rem 0;
        }}
        .dm-welcome-title {{
            font-size: 1.55rem;
            font-weight: 600;
            line-height: 1.35;
            margin-bottom: 0.45rem;
        }}
        .dm-welcome-sub {{
            font-size: 0.98rem;
            opacity: 0.75;
            line-height: 1.6;
        }}
        .stButton > button {{
            border-radius: 14px;
            padding: 0.65rem 1rem;
            border: 1px solid rgba(128, 128, 128, 0.22);
            text-align: {t["align"]};
            font-weight: 400;
            transition: all 0.15s ease;
        }}
        .stButton > button:hover {{
            border-color: rgba(128, 128, 128, 0.45);
        }}
        .dm-media-note {{
            font-size: 0.8rem;
            opacity: 0.75;
            margin-top: 0.25rem;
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
                "تحبي نكمل ونشوف نوع بشرتك إيه، أو نجرب نربط ده بعادات النوم والأكل اليومية؟"
            )
        if any(k in low for k in ["ضغط", "توتر", "نوم", "نفسي", "مزاج", "مضغوطة"]):
            return (
                f"{media_prefix}الضغط النفسي وقلة النوم بيأثروا مباشرة على هدوء البشرة وسرعة تحسسها أو ظهور الحبوب.\n\n"
                "ممكن نبدأ بحاجة بسيطة: تحبي نحكي إيه أكتر حاجة شاغلة بالك الفترة دي، ولا نقترح خطوة صغيرة للنوم والروتين اليومي؟"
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
            f"{media_prefix}تمام، إحنا ماشيين خطوة بخطوة وبهدوء.\n\n"
            "تحبي نتكلم شوية عن تأثير التوتر والنوم على بشرتك، ولا نشوف مكونات منتجات أو عادات أكل وتغذية مناسبة ليكِ؟"
        )

    if any(k in low for k in ["inci", "ingredient", "niacinamide"]):
        return (
            f"{media_prefix}Here is a simple take on those ingredients:\n"
            "- **Niacinamide & Panthenol:** Helpful for soothing and supporting the skin barrier.\n"
            "- **Salicylic Acid:** Useful for clogged pores, though overusing it or stacking strong exfoliants can dry or irritate skin.\n"
            "- **Fragrance:** More likely to bother skin if it is already sensitive or stressed.\n\n"
            "Want to check your skin type next, or see how stress, sleep, and food habits fit in?"
        )
    if any(k in low for k in ["stress", "sleep", "mood", "anxious", "overwhelmed"]):
        return (
            f"{media_prefix}Stress and poor sleep often show up on the skin through extra sensitivity, dryness, or breakouts.\n\n"
            "Would you like to talk through what's been weighing on you lately, or try a small step for sleep and daily routine?"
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
        f"{media_prefix}Let's take it one step at a time.\n\n"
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

        system_prompt = (
            "You are DermaMind, a warm, simple, conversational companion. "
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


with st.sidebar:
    st.markdown('<div class="dm-brand-title">🧬 DermaMind</div>', unsafe_allow_html=True)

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
