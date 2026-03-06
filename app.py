import json
import os
import random
import anthropic
import streamlit as st
import streamlit.components.v1 as components

DICT_FILE = "dictionary.json"


# ── 資料存取 ───────────────────────────────────────────────────────────────────

def load_dict() -> dict:
    if os.path.exists(DICT_FILE):
        with open(DICT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_dict(data: dict):
    with open(DICT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── AI 生成解釋 ────────────────────────────────────────────────────────────────

def generate_explanation(word: str) -> str:
    client = anthropic.Anthropic()
    prompt = (
        f"請用繁體中文，以輕鬆好懂的方式解釋英文單字「{word}」。\n"
        "格式如下（請嚴格遵守）：\n\n"
        "【發音】/音標/\n"
        "【詞性】名詞／動詞／形容詞…\n"
        "【白話解釋】一句話說明意思，像在跟朋友解釋一樣\n"
        "【例句1】英文句子\n"
        "【例句1翻譯】中文翻譯\n"
        "【例句2】英文句子\n"
        "【例句2翻譯】中文翻譯\n"
        "【記憶小技巧】幫助記憶的小撇步（諧音、聯想或故事）"
    )

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    usage = message.usage
    st.caption(f"Token 用量：input {usage.input_tokens} / output {usage.output_tokens}（本次約 ${ (usage.input_tokens * 0.0000008 + usage.output_tokens * 0.000004):.5f} USD）")
    return message.content[0].text


# ── 發音 ──────────────────────────────────────────────────────────────────────

def speak_button(word: str):
    components.html(
        f"""
        <button onclick="window.speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance('{word}'), {{lang:'en-US', rate:0.9}}))"
                style="font-size:1rem; padding:6px 16px; border-radius:8px; border:1px solid #ccc;
                       background:#f8f9fa; cursor:pointer;">
            🔊 發音
        </button>
        """,
        height=45,
    )


# ── Streamlit UI ───────────────────────────────────────────────────────────────

st.set_page_config(page_title="我的個人字典", page_icon="📖", layout="centered")
st.title("📖 我的個人字典")

# session state 初始化
if "dictionary" not in st.session_state:
    st.session_state.dictionary = load_dict()
if "flashcard_word" not in st.session_state:
    st.session_state.flashcard_word = None
if "flashcard_revealed" not in st.session_state:
    st.session_state.flashcard_revealed = False

tab_search, tab_list, tab_flash = st.tabs(["🔍 查詢單字", "📚 我的字典", "🃏 閃示卡"])


# ── Tab 1：查詢 & 加入字典 ────────────────────────────────────────────────────
with tab_search:
    st.subheader("輸入英文單字，讓 AI 幫你解釋")
    word_input = st.text_input("單字", placeholder="例如：serendipity").strip().lower()

    col_search, col_add = st.columns([1, 1])
    search_clicked = col_search.button("✨ AI 解釋", use_container_width=True)
    add_clicked = col_add.button("➕ 加入字典", use_container_width=True, disabled=not word_input)

    if search_clicked and word_input:
        # 如果字典裡已有，直接顯示
        if word_input in st.session_state.dictionary:
            st.info("📂 從你的字典載入")
            speak_button(word_input)
            st.markdown(st.session_state.dictionary[word_input])
        else:
            with st.spinner(f"AI 正在解釋「{word_input}」..."):
                explanation = generate_explanation(word_input)
            speak_button(word_input)
            st.markdown(explanation)
            # 暫存到 session，讓「加入字典」用
            st.session_state["last_word"] = word_input
            st.session_state["last_explanation"] = explanation

    if add_clicked and word_input:
        # 優先用剛查的解釋，否則重新生成
        if st.session_state.get("last_word") == word_input and "last_explanation" in st.session_state:
            explanation = st.session_state["last_explanation"]
        else:
            with st.spinner("生成解釋中…"):
                explanation = generate_explanation(word_input)

        st.session_state.dictionary[word_input] = explanation
        save_dict(st.session_state.dictionary)
        st.success(f"✅ 「{word_input}」已加入字典！")
        speak_button(word_input)
        st.markdown(explanation)


# ── Tab 2：瀏覽 & 刪除 ────────────────────────────────────────────────────────
with tab_list:
    st.subheader(f"已收錄 {len(st.session_state.dictionary)} 個單字")

    if not st.session_state.dictionary:
        st.info("字典還是空的，去「查詢單字」加幾個吧！")
    else:
        search_filter = st.text_input("篩選單字", placeholder="輸入關鍵字…").strip().lower()
        words = [w for w in sorted(st.session_state.dictionary) if search_filter in w]

        for word in words:
            with st.expander(f"**{word}**"):
                speak_button(word)
                st.markdown(st.session_state.dictionary[word])
                if st.button(f"🗑️ 刪除「{word}」", key=f"del_{word}"):
                    del st.session_state.dictionary[word]
                    save_dict(st.session_state.dictionary)
                    st.rerun()


# ── Tab 3：閃示卡 ─────────────────────────────────────────────────────────────
with tab_flash:
    st.subheader("閃示卡練習")

    if not st.session_state.dictionary:
        st.info("字典是空的，先去加一些單字吧！")
    else:
        col_new, col_reveal = st.columns(2)

        if col_new.button("🎲 隨機抽卡", use_container_width=True):
            st.session_state.flashcard_word = random.choice(list(st.session_state.dictionary.keys()))
            st.session_state.flashcard_revealed = False

        if col_reveal.button("👁️ 翻牌看答案", use_container_width=True, disabled=not st.session_state.flashcard_word):
            st.session_state.flashcard_revealed = True

        if st.session_state.flashcard_word:
            word = st.session_state.flashcard_word
            st.markdown("---")
            st.markdown(
                f"<div style='text-align:center; font-size:2.5rem; font-weight:bold; "
                f"padding:30px; background:#f0f4ff; border-radius:16px;'>{word}</div>",
                unsafe_allow_html=True,
            )
            speak_button(word)

            if st.session_state.flashcard_revealed:
                st.markdown("---")
                st.markdown(st.session_state.dictionary[word])
        else:
            st.markdown(
                "<div style='text-align:center; color:#aaa; padding:40px;'>"
                "按「隨機抽卡」開始練習</div>",
                unsafe_allow_html=True,
            )
