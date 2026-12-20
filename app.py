import base64
import json
import os
from html import escape
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from PIL import Image  # noqa: F401 (импорт по требованию проекта)


# --- Настройки страницы ---
st.set_page_config(
    page_title="Последняя нота",
    page_icon="⚓",
    layout="wide",
)

BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "audio"
CHARACTERS_PATH = BASE_DIR / "characters.json"
TRACKS_PATH = BASE_DIR / "tracks.json"
BOOK_INFO_PATH = BASE_DIR / "book_info.json"
CHAPTERS_PATH = BASE_DIR / "chapters.json"
COVER_PATH = BASE_DIR / "cover.jpg"

SPEED_OPTIONS = ["0.5x", "1.0x", "1.5x", "2.0x"]
TEAM_IDS = {"mark", "bosman", "cartographer", "navigator", "captain"}
PAST_IDS = {"pianist", "grandfather"}
COMPANY_IDS = {"company"}


def load_json(path: Path, default):
    """Безопасно читает JSON. При ошибке возвращает default."""
    try:
        if not path.exists():
            return default
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def load_book_info() -> dict:
    data = load_json(BOOK_INFO_PATH, {})
    return data if isinstance(data, dict) else {}


def load_chapters() -> list[dict]:
    """Загружает оглавление из JSON; данные синхронизированы с сюжетным текстом."""
    data = load_json(CHAPTERS_PATH, [])
    if isinstance(data, dict):
        data = data.get("chapters", [])
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def load_audio_files(audio_dir: Path) -> list[Path]:
    """Возвращает список MP3-файлов из папки, отсортированный по имени."""
    try:
        if not audio_dir.exists():
            audio_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        return []
    try:
        return sorted(
            [p for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"],
            key=lambda p: p.name.lower(),
        )
    except Exception:
        return []


def format_title(path: Path) -> str:
    """Преобразует имя файла в читаемое название."""
    return path.stem.replace("_", " ").replace("-", " ").strip()


def load_characters() -> list[dict] | None:
    """Загружает персонажей. None = файла нет."""
    if not CHARACTERS_PATH.exists():
        return None
    data = load_json(CHARACTERS_PATH, [])
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        chars = data.get("characters", [])
        return chars if isinstance(chars, list) else []
    return []


def load_tracks() -> list[dict] | None:
    """Загружает альбомы. None = файла нет."""
    if not TRACKS_PATH.exists():
        return None
    data = load_json(TRACKS_PATH, {})
    if isinstance(data, dict):
        albums = data.get("albums", [])
        return albums if isinstance(albums, list) else []
    if isinstance(data, list):
        return data
    return []


def get_initials(name: str, override: str = "") -> str:
    """Возвращает инициал. Для персонажей без имени используется подпись из JSON."""
    if override.strip():
        return override.strip()[:2]
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def image_to_data_uri(path: Path) -> str | None:
    """Кодирует изображение в data URI для вставки в HTML."""
    try:
        if not path.exists() or not path.is_file():
            return None
        mime = "image/jpeg"
        suffix = path.suffix.lower()
        if suffix == ".png":
            mime = "image/png"
        elif suffix == ".svg":
            mime = "image/svg+xml"
        elif suffix in (".jpg", ".jpeg"):
            mime = "image/jpeg"
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{data}"
    except Exception:
        return None


def placeholder_svg_data_uri(name: str, size: int = 400, initials_override: str = "") -> str:
    initials = escape(get_initials(name, initials_override))
    svg = f"""<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' viewBox='0 0 400 400'>
  <defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0%' stop-color='#4b5563'/><stop offset='100%' stop-color='#1f2937'/></linearGradient></defs>
  <rect width='400' height='400' fill='url(#g)'/>
  <circle cx='200' cy='185' r='70' fill='#9ca3af' opacity='0.22'/>
  <text x='200' y='205' text-anchor='middle' font-family='Georgia,serif' font-size='76' fill='#f3f4f6' font-weight='700'>{initials}</text>
</svg>"""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def track_matches_search(track: dict, query: str) -> bool:
    if not query:
        return True
    title = str(track.get("title", ""))
    return query.lower() in title.lower()


def resolve_track_path(track: dict) -> Path | None:
    file_value = str(track.get("file", "")).strip()
    if not file_value:
        return None
    return BASE_DIR / file_value


# --- Боковая панель ---
with st.sidebar:
    st.markdown("## ⚓ Навигация")
    st.caption("«Последняя нота» — аудиопроект")
    st.divider()
    st.header("Настройки")
    speed_label = st.selectbox(
        "Скорость воспроизведения",
        options=SPEED_OPTIONS,
        index=1,
        help="Скорость применяется к плеерам на странице.",
    )
    night_mode = st.checkbox("Ночной режим", value=False)
    st.divider()
    track_search = st.text_input(
        "Поиск по названию трека",
        value="",
        placeholder="Например: Море",
        help="Фильтрует треки на вкладке «Музыка».",
    )

speed_value = float(speed_label.replace("x", ""))

# --- CSS ---
NIGHT_EXTRA = """
.stApp { background: radial-gradient(ellipse at top, #1a2230 0%, #0d1117 45%, #090c10 100%); color: #e8edf2; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #141a22 0%, #10151c 100%); border-right: 1px solid rgba(212,175,55,0.12); }
""" if night_mode else """
.stApp { background: radial-gradient(ellipse at top, #eef3f7 0%, #dfe8ef 45%, #d5e0ea 100%); color: #1f2937; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #f7f9fb 0%, #edf2f6 100%); border-right: 1px solid rgba(30,35,40,0.08); }
"""

st.markdown(
    f"""
<style>
{NIGHT_EXTRA}
html, body, [class*="css"] {{
  font-family: "Manrope", "Segoe UI", sans-serif;
}}
h1, h2, h3, .hero-title, .serif {{
  font-family: Georgia, "Times New Roman", serif !important;
  letter-spacing: 0.01em;
}}
.block-container {{
  max-width: 1280px;
  padding-top: 1.2rem;
  padding-bottom: 2.5rem;
}}
/* Base text contrast (Streamlit often overrides colors in widgets) */
.stApp, .stApp p, .stApp li, .stApp label, .stApp span {{
  color: {"#e8edf2" if night_mode else "#1f2937"};
}}
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, [data-testid="stMarkdownContainer"] span {{
  color: {"#e8edf2" if night_mode else "#1f2937"};
}}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
.stCaption, .stCaption p {{
  color: {"#b7c4d1" if night_mode else "#4b5563"} !important;
}}
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] span {{
  color: {"#e8edf2" if night_mode else "#1f2937"} !important;
}}
/* Tabs */
button[data-baseweb="tab"] {{
  font-size: 0.95rem !important;
  font-weight: 600 !important;
  color: {"#c9d5e1" if night_mode else "#475569"} !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
  color: {"#f4efe6" if night_mode else "#111827"} !important;
}}
button[data-baseweb="tab"] p {{ color: inherit !important; }}
[data-baseweb="input"] input, [data-baseweb="select"] div, [data-baseweb="select"] span {{
  color: {"#e8edf2" if night_mode else "#1f2937"} !important;
}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] li,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p {{
  color: {"#e8edf2" if night_mode else "#1f2937"} !important;
}}
div[data-testid="stAlert"] p, div[data-testid="stAlert"] li, div[data-testid="stAlert"] span {{
  color: {"#e8edf2" if night_mode else "#1f2937"} !important;
}}
.hero-kicker {{
  color: #d4af37 !important;
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  margin-bottom: 10px;
}}
.hero-title {{
  font-size: clamp(2rem, 4vw, 3.4rem) !important;
  line-height: 1.06;
  margin: 0 0 10px 0;
  color: {"#f4efe6" if night_mode else "#18212b"} !important;
}}
.hero-subtitle {{
  color: {"#d3dde7" if night_mode else "#475569"} !important;
  font-size: 1.06rem;
  margin-bottom: 18px;
  line-height: 1.7;
}}
.meta-row {{
  display: flex;
  flex-wrap: wrap;
  gap: 10px 12px;
  margin: 0 0 18px 0;
}}
.meta-pill {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  background: {"rgba(212,175,55,0.10)" if night_mode else "rgba(30,35,40,0.06)"};
  border: 1px solid {"rgba(212,175,55,0.22)" if night_mode else "rgba(30,35,40,0.10)"};
  color: {"#f0e6cf" if night_mode else "#1f2937"} !important;
  font-size: 0.9rem;
  font-weight: 600;
}}
.annotation-box {{
  background: {"linear-gradient(180deg, rgba(30,35,40,0.92) 0%, rgba(20,24,29,0.96) 100%)" if night_mode else "linear-gradient(180deg, rgba(255,255,255,0.96) 0%, rgba(246,248,250,0.98) 100%)"};
  border: 1px solid {"rgba(212,175,55,0.20)" if night_mode else "rgba(30,35,40,0.10)"};
  border-radius: 16px;
  padding: 22px 22px;
  color: {"#edf2f7" if night_mode else "#1f2937"} !important;
  line-height: 1.85;
  box-shadow: 0 14px 36px rgba(0,0,0,{ "0.28" if night_mode else "0.08"});
}}
.annotation-label {{
  color: #d4af37 !important;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  margin-bottom: 10px;
}}
.cover-placeholder {{
  background: linear-gradient(180deg, #24303d 0%, #161d26 100%);
  border-radius: 18px;
  min-height: 460px;
  display:flex; align-items:center; justify-content:center; flex-direction:column;
  border:1px solid rgba(212,175,55,0.22);
  box-shadow: 0 18px 40px rgba(0,0,0,0.32);
  position: relative; overflow: hidden;
}}
.cover-placeholder:before {{
  content:""; position:absolute; inset:0;
  background: radial-gradient(circle at 50% 30%, rgba(212,175,55,0.12), transparent 45%);
}}
.cover-anchor {{ font-size: 92px; line-height: 1; filter: drop-shadow(0 8px 18px rgba(0,0,0,0.35)); }}
.cover-title {{ color:#f3e7c3 !important; font-family:Georgia,serif; font-size:30px; margin-top:14px; text-align:center; padding:0 16px; }}
.cover-sub {{ color:#d7dde3 !important; margin-top:10px; font-size:14px; text-align:center; padding:0 20px; }}
.section-title {{
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.8rem;
  color: {"#f0e6d2" if night_mode else "#1f2a36"} !important;
  margin: 0.2rem 0 0.2rem 0;
}}
.section-sub {{
  color: {"#c2ced9" if night_mode else "#4b5563"} !important;
  margin-bottom: 1rem;
}}
.chapter-status {{
  display:inline-block; padding: 4px 10px; border-radius: 999px;
  font-size: 12px; font-weight: 700;
}}
.status-ready {{ color: {"#dcfce7" if night_mode else "#166534"} !important; background: rgba(34,197,94,0.14); border: 1px solid rgba(34,197,94,0.28); }}
.status-wip {{ color: {"#f5e7b2" if night_mode else "#7a5b1a"} !important; background: rgba(212,175,55,0.12); border: 1px solid rgba(212,175,55,0.28); }}
div[data-testid="stAudio"], div[data-testid="stAudio"] > div, audio {{
  width: 100% !important; max-width: 100% !important; min-width: 0 !important;
}}
audio {{ height: 42px; border-radius: 8px; }}
.character-card {{
  max-width: 400px; margin: 0 auto 20px auto;
  background: linear-gradient(180deg, #232a31 0%, #1a1f25 100%);
  color: #E8EDF2; border-radius: 14px; padding: 22px 20px 18px 20px;
  box-shadow: 0 16px 34px rgba(0,0,0,0.28);
  border: 1px solid rgba(212,175,55,0.14);
}}
.character-card .char-image-wrap {{ display:flex; justify-content:center; margin-bottom:16px; }}
.character-card .char-image {{
  width: 168px; height: 168px; border-radius: 50%; object-fit: cover;
  border: 3px solid rgba(212,175,55,0.35); box-shadow: 0 10px 22px rgba(0,0,0,0.32); background:#374151;
}}
.character-card .char-name {{
  font-size: 24px; font-weight: 700; color: #F5EFE2 !important; margin: 0 0 6px 0; text-align:center;
  font-family: Georgia, "Times New Roman", serif;
}}
.character-card .char-role {{ font-size: 13px; color: #D4DDE6 !important; margin: 0 0 8px 0; text-align:center; line-height:1.6; min-height: 40px; }}
.character-card .char-age {{ font-size: 12px; color: #E4D6AE !important; margin: 0 0 12px 0; text-align:center; text-transform: uppercase; letter-spacing: 0.08em; }}
.character-card .char-label {{ font-size: 11px; color: #E4C96A !important; text-transform: uppercase; letter-spacing: 0.12em; margin-bottom: 4px; font-weight: 700; }}
.character-card .char-motivation {{ font-size: 14px; color: #EDF2F7 !important; font-style: italic; margin: 0 0 12px 0; line-height: 1.7; }}
.character-card .char-arc {{ font-size: 14px; color: #E2E8EE !important; margin: 0 0 14px 0; line-height: 1.7; }}
.character-card .char-quote {{
  font-size: 14px; color: #F0D97A !important; font-style: italic; margin: 0; line-height: 1.7; text-align:center;
  border-top: 1px solid rgba(212,175,55,0.18); padding-top: 12px;
}}
.album-cover {{ width: 100%; max-width: 240px; border-radius: 12px; box-shadow: 0 10px 24px rgba(0,0,0,0.28); border: 1px solid rgba(255,255,255,0.08); }}
.track-title {{ font-family: Georgia, "Times New Roman", serif; font-size: 1.02rem; color: {"#f0e6d2" if night_mode else "#1f2a36"} !important; margin-bottom: 2px; }}
.track-scene {{ font-size: 0.84rem; color: {"#c5d1dc" if night_mode else "#4b5563"} !important; margin: 0 0 8px 0; }}
.small-muted {{ color: {"#c2ced9" if night_mode else "#4b5563"} !important; font-size: 0.92rem; }}
@media (max-width: 768px) {{
  .block-container {{ padding-left: 0.8rem; padding-right: 0.8rem; }}
  .character-card {{ max-width: 100%; }}
  .hero-title {{ font-size: 2rem !important; }}
  .cover-placeholder {{ min-height: 340px; }}
}}
</style>
""",
    unsafe_allow_html=True,
)
# --- Шапка ---
book = load_book_info()
book_title = str(book.get("title", "Последняя нота"))
book_subtitle = str(book.get("subtitle", "Аудио-приключение на краю света"))
book_author = str(book.get("author", "Михаил Соколов"))
book_annotation = str(book.get("annotation", ""))
book_genre = str(book.get("genre", ""))
book_status = str(book.get("status", ""))

st.title("⚓ Последняя нота")
st.caption("Профессиональная страница аудиокниги: главы, персонажи и саундтрек")

tab_audio, tab_characters, tab_music = st.tabs(["📖 Аудиокнига", "👥 Персонажи", "🎵 Музыка"])

# --- Вкладка: Аудиокнига ---
with tab_audio:
    left, right = st.columns([1, 2], gap="large")

    with left:
        if COVER_PATH.exists():
            st.image(str(COVER_PATH), use_container_width=True)
        else:
            st.markdown(
                f"""
                <div class="cover-placeholder">
                  <div class="cover-anchor">⚓</div>
                  <div class="cover-title">{escape(book_title)}</div>
                  <div class="cover-sub">Обложка появится здесь, когда вы добавите <code>cover.jpg</code></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with right:
        st.markdown('<div class="hero-kicker">Аудиокнига • Морская история</div>', unsafe_allow_html=True)
        st.markdown(f"<h1 class='hero-title'>{escape(book_title)}</h1>", unsafe_allow_html=True)
        st.markdown(f"<div class='hero-subtitle'>{escape(book_subtitle)}</div>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="meta-row">
              <span class="meta-pill">✍️ Автор: {escape(book_author)}</span>
              <span class="meta-pill">🏷️ {escape(book_genre)}</span>
              <span class="meta-pill">📌 {escape(book_status)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="annotation-box">
              <div class="annotation-label">Аннотация</div>
              {escape(book_annotation)}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

    st.markdown('<div class="section-title">Оглавление</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Доступные главы можно слушать прямо на странице. Остальные — в работе.</div>', unsafe_allow_html=True)

    for chapter in load_chapters():
        chapter_title = str(chapter.get("title", "Без названия"))
        audio_path = AUDIO_DIR / str(chapter.get("file", ""))
        with st.container():
            c1, c2 = st.columns([2, 3], gap="medium")
            with c1:
                st.markdown(f"**{escape(chapter_title)}**")
                if audio_path.exists():
                    st.markdown("<span class='chapter-status status-ready'>Аудио доступно</span>", unsafe_allow_html=True)
                else:
                    st.markdown("<span class='chapter-status status-wip'>В работе</span>", unsafe_allow_html=True)
            with c2:
                if audio_path.exists():
                    try:
                        st.audio(audio_path.read_bytes(), format="audio/mp3")
                    except Exception:
                        st.warning("Не удалось загрузить аудио.")
                else:
                    st.write("В работе")
            st.divider()

# --- Вкладка: Персонажи ---
with tab_characters:
    st.markdown('<div class="section-title">Персонажи</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Команда экспедиции и люди из прошлого, чьи голоса звучат в истории.</div>', unsafe_allow_html=True)

    characters = load_characters()
    if characters is None:
        st.error("Файл с персонажами не найден.")
    elif not characters:
        st.warning("Файл с персонажами найден, но список персонажей пуст или повреждён.")
    else:
        filter_value = st.selectbox(
            "Фильтр по ролям",
            options=["Все персонажи", "Команда", "Прошлое", "Компания"],
            index=0,
        )

        if filter_value == "Команда":
            filtered = [c for c in characters if str(c.get("id")) in TEAM_IDS]
        elif filter_value == "Прошлое":
            filtered = [c for c in characters if str(c.get("id")) in PAST_IDS]
        elif filter_value == "Компания":
            filtered = [c for c in characters if str(c.get("id")) in COMPANY_IDS]
        else:
            filtered = characters

        if not filtered:
            st.info("По выбранному фильтру персонажей нет.")
        else:
            cols_per_row = 3
            for i in range(0, len(filtered), cols_per_row):
                row = filtered[i:i + cols_per_row]
                cols = st.columns(cols_per_row, gap="large")
                for col, character in zip(cols, row):
                    with col:
                        name = str(character.get("name", "Без имени"))
                        role = str(character.get("role", ""))
                        age = str(character.get("age", ""))
                        motivation = str(character.get("motivation", ""))
                        arc = str(character.get("arc", ""))
                        quote = str(character.get("quote", "")).strip()
                        initials = str(character.get("initials", "")).strip()
                        image_value = str(character.get("image", "")).strip()
                        image_path = (BASE_DIR / image_value) if image_value else None
                        img_src = image_to_data_uri(image_path) if image_path else None
                        if not img_src:
                            img_src = placeholder_svg_data_uri(name, initials_override=initials)

                        quote_html = f'<div class="char-quote">«{escape(quote)}»</div>' if quote else ""
                        card_html = f"""
<div class="character-card">
  <div class="char-image-wrap">
    <img class="char-image" src="{img_src}" alt="{escape(name)}" />
  </div>
  <div class="char-name">{escape(name)}</div>
  <div class="char-role">{escape(role)}</div>
  <div class="char-age">{escape(age)}</div>
  <div class="char-label">Мотивация</div>
  <div class="char-motivation">{escape(motivation)}</div>
  <div class="char-label">Арка</div>
  <div class="char-arc">{escape(arc)}</div>
  {quote_html}
</div>
"""
                        st.markdown(card_html, unsafe_allow_html=True)

# --- Вкладка: Музыка ---
with tab_music:
    st.markdown('<div class="section-title">Саундтрек</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Альбомы и треки, сопровождающие сцены книги.</div>', unsafe_allow_html=True)

    albums = load_tracks()
    tracks_data = load_json(TRACKS_PATH, {})
    format_note = str(tracks_data.get("format", "")).strip() if isinstance(tracks_data, dict) else ""
    if albums is not None:
        total_tracks = sum(
            len([t for t in album.get("tracks", []) if isinstance(t, dict)])
            for album in albums
            if isinstance(album, dict)
        )
        st.caption(f"Всего треков: {total_tracks}")
    if format_note:
        st.caption(format_note)
    if albums is None:
        st.error("Файл с треками не найден.")
    elif not albums:
        st.warning("Файл с треками найден, но список альбомов пуст или повреждён.")
    else:
        only_available = st.checkbox("Показывать только доступные треки", value=False)
        query = track_search.strip()
        if query:
            st.caption(f"Поиск по трекам: «{query}»")

        visible_albums = 0
        for album in albums:
            album_id = str(album.get("id", "")).strip()
            album_title = str(album.get("title", "Альбом"))
            album_desc = str(album.get("description", ""))
            tracks = album.get("tracks", [])
            if not isinstance(tracks, list):
                tracks = []

            filtered_tracks = []
            for track in tracks:
                if not isinstance(track, dict):
                    continue
                if not track_matches_search(track, query):
                    continue
                track_path = resolve_track_path(track)
                exists = bool(track_path and track_path.exists() and track_path.is_file())
                if only_available and not exists:
                    continue
                filtered_tracks.append((track, track_path, exists))

            if not filtered_tracks:
                continue

            visible_albums += 1
            with st.expander(f"{album_title} — {album_desc}" if album_desc else album_title, expanded=False):
                top_l, top_r = st.columns([1, 3], gap="medium")
                with top_l:
                    cover_value = str(album.get("cover", "")).strip()
                    cover_path = (BASE_DIR / cover_value) if cover_value else (BASE_DIR / "music" / f"{album_id}.jpg")
                    if cover_path.exists():
                        st.image(str(cover_path), use_container_width=True)
                    else:
                        st.markdown(
                            "<div class='small-muted'>Обложка альбома не найдена (ожидается music/"
                            + escape(str(cover_path.relative_to(BASE_DIR)))
                            + ")</div>",
                            unsafe_allow_html=True,
                        )
                with top_r:
                    st.markdown(f"**{escape(album_title)}**")
                    if album_desc:
                        st.markdown(f"<div class='small-muted'>{escape(album_desc)}</div>", unsafe_allow_html=True)

                st.divider()
                for track, track_path, exists in filtered_tracks:
                    title = str(track.get("title", "Без названия"))
                    duration = str(track.get("duration", "")).strip()
                    scene = str(track.get("scene", "")).strip()

                    st.markdown(f"**{escape(title)}**" + (f"  ·  {escape(duration)}" if duration else ""))
                    if scene:
                        st.markdown(f"<div class='track-scene'>{escape(scene)}</div>", unsafe_allow_html=True)
                    if track.get("click"):
                        st.markdown(
                            "<div class='small-muted'>Со щелчком · треснувший цилиндр</div>",
                            unsafe_allow_html=True,
                        )

                    player_box = st.container()
                    with player_box:
                        st.markdown("<div style='max-width:600px'>", unsafe_allow_html=True)
                        if exists and track_path is not None:
                            try:
                                st.audio(track_path.read_bytes(), format="audio/mp3")
                            except Exception:
                                st.warning("Файл не найден")
                        else:
                            st.warning("Файл не найден")
                        st.markdown("</div>", unsafe_allow_html=True)
                    st.divider()

        if visible_albums == 0:
            if query:
                st.info("По запросу ничего не найдено.")
            else:
                st.info("Нет треков для отображения.")

# --- Применение выбранной скорости к audio-элементам ---
components.html(
    f"""
    <script>
    (function() {{
        const rate = {speed_value};
        function applyRate() {{
            try {{
                const doc = window.parent.document;
                const audios = doc.querySelectorAll('audio');
                audios.forEach((a) => {{
                    if (a.playbackRate !== rate) a.playbackRate = rate;
                    if (!a.__rateBound) {{
                        a.__rateBound = true;
                        a.addEventListener('loadedmetadata', () => {{ a.playbackRate = rate; }});
                        a.addEventListener('play', () => {{ a.playbackRate = rate; }});
                    }}
                }});
            }} catch (e) {{}}
        }}
        applyRate();
        setTimeout(applyRate, 300);
        setTimeout(applyRate, 1000);
        setInterval(applyRate, 2000);
    }})();
    </script>
    """,
    height=0,
)


