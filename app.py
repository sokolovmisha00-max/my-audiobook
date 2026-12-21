import base64
import json
from html import escape
from pathlib import Path

import streamlit as st
from PIL import Image  # noqa: F401 (импорт по требованию проекта)


# --- Настройки страницы ---
st.set_page_config(
    page_title="Последняя нота",
    page_icon="◉",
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


def audio_available(path: Path | None) -> bool:
    """Проверяет, что аудиофайл существует и не пустой."""
    try:
        return bool(path and path.exists() and path.is_file() and path.stat().st_size > 0)
    except Exception:
        return False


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
    st.markdown(
        '<div class="side-brand"><span class="brand-dot">◉</span><span>Последняя нота</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="side-caption">Аудиокнига · морская история</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="side-rule"></div>', unsafe_allow_html=True)
    st.markdown('<div class="side-title">Настройки</div>', unsafe_allow_html=True)
    speed_label = st.selectbox(
        "Скорость воспроизведения",
        options=SPEED_OPTIONS,
        index=1,
        key="speed_select",
        help="Скорость применяется к плеерам на странице.",
    )
    night_mode = st.checkbox("Ночной режим", value=False, key="night_mode_toggle")
    st.markdown('<div class="side-rule"></div>', unsafe_allow_html=True)
    track_search = st.text_input(
        "Поиск по названию трека",
        value="",
        placeholder="Например: Море",
        key="track_search_input",
        help="Фильтрует треки на вкладке «Музыка».",
    )
    st.markdown(
        '<div class="side-note">Скорость применяется ко всем плеерам на странице.</div>',
        unsafe_allow_html=True,
    )

speed_value = float(speed_label.replace("x", ""))

# --- Цветовая система и оформление ---
THEME_LIGHT = {
    "bg": "#F4F6F8",
    "bg-soft": "#E9EEF3",
    "surface": "#FFFFFF",
    "surface-2": "#F8FAFC",
    "text": "#111827",
    "text-soft": "#64748B",
    "text-faint": "#94A3B8",
    "border": "rgba(15, 23, 42, 0.08)",
    "border-strong": "rgba(15, 23, 42, 0.14)",
    "divider": "rgba(15, 23, 42, 0.06)",
    "gold": "#C5A059",
    "gold-soft": "rgba(197, 160, 89, 0.14)",
    "gold-border": "rgba(197, 160, 89, 0.35)",
    "navy": "#1B3A57",
    "navy-soft": "rgba(27, 58, 87, 0.08)",
    "shadow": "0 10px 30px rgba(15, 23, 42, 0.06)",
    "shadow-hover": "0 16px 40px rgba(15, 23, 42, 0.10)",
    "sidebar": "linear-gradient(180deg, #F8FAFC 0%, #EEF3F7 100%)",
    "control": "rgba(255, 255, 255, 0.72)",
    "chip-bg": "rgba(27, 58, 87, 0.06)",
    "ready-bg": "rgba(22, 101, 52, 0.10)",
    "ready-text": "#166534",
    "ready-border": "rgba(22, 101, 52, 0.22)",
    "wip-bg": "rgba(100, 116, 139, 0.10)",
    "wip-text": "#64748B",
    "wip-border": "rgba(100, 116, 139, 0.20)",
    "track-hover": "rgba(197, 160, 89, 0.07)",
    "tab-inactive": "#64748B",
}

THEME_DARK = {
    "bg": "#0E141B",
    "bg-soft": "#111A23",
    "surface": "#121B24",
    "surface-2": "#17222D",
    "text": "#F8FAFC",
    "text-soft": "#A8B6C6",
    "text-faint": "#7F8EA0",
    "border": "rgba(248, 250, 252, 0.08)",
    "border-strong": "rgba(248, 250, 252, 0.14)",
    "divider": "rgba(248, 250, 252, 0.06)",
    "gold": "#C5A059",
    "gold-soft": "rgba(197, 160, 89, 0.12)",
    "gold-border": "rgba(197, 160, 89, 0.28)",
    "navy": "#9DBBD8",
    "navy-soft": "rgba(157, 187, 216, 0.10)",
    "shadow": "0 14px 36px rgba(0, 0, 0, 0.28)",
    "shadow-hover": "0 20px 48px rgba(0, 0, 0, 0.36)",
    "sidebar": "linear-gradient(180deg, #101821 0%, #0B1118 100%)",
    "control": "rgba(255, 255, 255, 0.035)",
    "chip-bg": "rgba(248, 250, 252, 0.05)",
    "ready-bg": "rgba(74, 222, 128, 0.10)",
    "ready-text": "#86EFAC",
    "ready-border": "rgba(74, 222, 128, 0.22)",
    "wip-bg": "rgba(148, 163, 184, 0.10)",
    "wip-text": "#A8B6C6",
    "wip-border": "rgba(148, 163, 184, 0.18)",
    "track-hover": "rgba(197, 160, 89, 0.08)",
    "tab-inactive": "#A8B6C6",
}

theme = THEME_DARK if night_mode else THEME_LIGHT
theme_vars = "\n".join(f"  --{name}: {value};" for name, value in theme.items())

BASE_CSS = r"""
* { box-sizing: border-box; }

html, body, [class*="css"] {
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

.stApp {
  background: var(--bg);
  color: var(--text);
}

header[data-testid="stHeader"] {
  background: transparent;
}

h1, h2, h3, .hero-title, .section-title, .char-name, .album-title, .track-title {
  font-family: Georgia, "Playfair Display", "Cormorant Garamond", serif !important;
  letter-spacing: -0.01em;
}

.block-container {
  max-width: 1180px;
  padding: 1.6rem 2rem 3rem 2rem;
}

[data-testid="stSidebar"] {
  background: var(--sidebar);
  border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
  padding: 1.6rem 1.25rem;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
  color: var(--text);
}

[data-testid="stSidebar"] label p {
  color: var(--text-soft) !important;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.02em;
}

[data-testid="stSidebar"] .stSelectbox [role="group"],
[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] {
  background-color: var(--control) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 12px !important;
  box-shadow: none !important;
}

[data-testid="stSidebar"] .stSelectbox input,
[data-testid="stSidebar"] .stSelectbox button,
[data-testid="stSidebar"] [data-testid="stTextInputField"] {
  color: var(--text) !important;
  background-color: transparent !important;
}

[data-testid="stSidebar"] .stSelectbox input::placeholder,
[data-testid="stSidebar"] [data-testid="stTextInputField"]::placeholder {
  color: var(--text-faint) !important;
}

[data-testid="stSidebar"] .stSelectbox svg {
  color: var(--text-soft) !important;
  fill: currentColor !important;
}

[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  color: var(--text-soft) !important;
}

[data-testid="stSidebar"] [data-testid="stCheckbox"] label {
  color: var(--text) !important;
  font-weight: 500;
}

[data-testid="stCheckbox"] label > div:first-of-type {
  background-color: var(--control) !important;
  border-color: var(--border-strong) !important;
}

[data-testid="stCheckbox"] label:has(input:checked) > div:first-of-type {
  background-color: var(--gold) !important;
  border-color: var(--gold) !important;
}

.side-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.05rem;
  letter-spacing: 0.03em;
  color: var(--text) !important;
}

.brand-dot {
  color: var(--gold) !important;
  font-size: 1.15rem;
  line-height: 1;
}

.side-caption {
  color: var(--text-soft) !important;
  font-size: 0.76rem;
  line-height: 1.5;
  margin-top: 4px;
}

.side-rule {
  height: 1px;
  background: var(--border);
  margin: 18px 0;
}

.side-title {
  color: var(--text) !important;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  margin-bottom: 12px;
}

.side-note {
  color: var(--text-faint) !important;
  font-size: 0.72rem;
  line-height: 1.55;
  margin-top: 12px;
}

.topbar {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 2px 0 16px 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}

.topbar-brand {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.15rem;
  color: var(--text) !important;
  letter-spacing: 0.03em;
}

.topbar-sub {
  color: var(--text-faint) !important;
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

/* Вкладки */
.stTabs [role="tablist"] {
  gap: 6px;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0;
  margin-bottom: 18px;
}

.stTabs [data-testid="stTab"],
.stTabs [role="tab"] {
  height: auto;
  padding: 10px 18px;
  background: transparent !important;
  border-radius: 12px 12px 0 0;
  color: var(--tab-inactive) !important;
  font-weight: 600;
  font-size: 0.94rem;
  letter-spacing: 0.01em;
}

.stTabs [data-testid="stTab"] p,
.stTabs [role="tab"] p,
.stTabs [data-testid="stTab"] span,
.stTabs [role="tab"] span {
  color: inherit !important;
  font-weight: inherit !important;
}

.stTabs [data-testid="stTab"]:hover,
.stTabs [role="tab"]:hover {
  color: var(--text) !important;
  background: var(--chip-bg) !important;
}

.stTabs [data-testid="stTab"][aria-selected="true"],
.stTabs [role="tab"][aria-selected="true"] {
  color: var(--gold) !important;
  background: var(--gold-soft) !important;
}

.stTabs [data-testid="stTab"] .react-aria-SelectionIndicator,
.stTabs [role="tab"] .react-aria-SelectionIndicator {
  background: var(--gold) !important;
  height: 2px !important;
}

/* Контролы */
.stSelectbox [role="group"],
[data-testid="stTextInputRootElement"] {
  background-color: var(--control) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: 12px !important;
  box-shadow: none !important;
}

.stSelectbox input,
.stSelectbox button,
[data-testid="stTextInputField"] {
  color: var(--text) !important;
}

[data-testid="stWidgetLabel"] p {
  color: var(--text-soft) !important;
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.stButton > button {
  border-radius: 12px;
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
  transition: all 0.2s ease;
}

.stButton > button:hover {
  border-color: var(--gold-border);
  color: var(--gold);
  transform: translateY(-1px);
  box-shadow: var(--shadow);
}

/* Hero */
.hero-kicker {
  color: var(--gold) !important;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  margin-bottom: 10px;
}

.hero-title {
  font-size: clamp(2.3rem, 4.3vw, 3.8rem) !important;
  line-height: 1.02;
  margin: 0 0 12px 0;
  color: var(--text) !important;
  font-weight: 600;
}

.hero-subtitle {
  color: var(--text-soft) !important;
  font-size: 1.02rem;
  line-height: 1.65;
  margin-bottom: 18px;
  max-width: 56ch;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0 0 18px 0;
}

.meta-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 12px;
  border-radius: 999px;
  background: var(--chip-bg);
  border: 1px solid var(--border);
  color: var(--text-soft) !important;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.01em;
}

.meta-pill b {
  color: var(--text) !important;
  font-weight: 700;
}

.annotation-box {
  background: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--gold);
  border-radius: 18px;
  padding: 20px 22px;
  color: var(--text) !important;
  line-height: 1.65;
  box-shadow: var(--shadow);
  font-size: 0.97rem;
}

.annotation-label {
  color: var(--gold) !important;
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.cover-frame {
  background: #0F1A24;
  border-radius: 22px;
  padding: 10px;
  border: 1px solid var(--gold-border);
  box-shadow: var(--shadow);
  overflow: hidden;
}

.cover-image {
  width: 100%;
  display: block;
  border-radius: 14px;
  aspect-ratio: 3 / 4;
  object-fit: cover;
}

.cover-fallback {
  background: radial-gradient(circle at 50% 24%, rgba(197, 160, 89, 0.16), transparent 48%), linear-gradient(160deg, #142331 0%, #0D171F 100%);
  border-radius: 22px;
  min-height: 430px;
  border: 1px solid var(--gold-border);
  box-shadow: var(--shadow);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  padding: 28px;
  text-align: center;
}

.cover-fallback:before {
  content: "";
  position: absolute;
  inset: 12px;
  border: 1px solid rgba(197, 160, 89, 0.22);
  border-radius: 16px;
  pointer-events: none;
}

.cover-anchor {
  color: #E8D4A2 !important;
  font-size: 64px;
  line-height: 1;
  margin-bottom: 10px;
  filter: drop-shadow(0 8px 18px rgba(0, 0, 0, 0.35));
}

.cover-kicker {
  color: #C5A059 !important;
  font-size: 0.68rem;
  font-weight: 800;
  letter-spacing: 0.22em;
  text-transform: uppercase;
}

.cover-title {
  color: #F5EBD3 !important;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(1.15rem, 1.9vw, 1.5rem);
  line-height: 1.18;
  margin-top: 10px;
  padding: 0 8px;
  overflow-wrap: normal;
}

.cover-author {
  color: #A9B7C5 !important;
  font-size: 0.84rem;
  margin-top: 8px;
}

/* Секции */
.section-head {
  margin: 30px 0 16px 0;
}

.section-title {
  font-size: clamp(1.55rem, 2.2vw, 2rem);
  color: var(--text) !important;
  margin: 0 0 4px 0;
  font-weight: 600;
}

.section-sub {
  color: var(--text-soft) !important;
  font-size: 0.94rem;
  line-height: 1.55;
  margin-bottom: 14px;
}

/* Бейджи */
.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid transparent;
  font-size: 0.66rem;
  font-weight: 800;
  letter-spacing: 0.05em;
  line-height: 1.25;
  text-transform: uppercase;
  white-space: nowrap;
}

.badge-ready {
  background: var(--ready-bg);
  color: var(--ready-text) !important;
  border-color: var(--ready-border);
}

.badge-wip {
  background: var(--wip-bg);
  color: var(--wip-text) !important;
  border-color: var(--wip-border);
}

.badge-muted {
  background: var(--chip-bg);
  color: var(--text-faint) !important;
  border-color: var(--border);
}

.badge-audio,
.badge-click {
  background: var(--gold-soft);
  color: var(--gold) !important;
  border-color: var(--gold-border);
}

.badge-format {
  background: var(--navy-soft);
  color: var(--navy) !important;
  border-color: var(--border);
}

/* Оглавление */
.chapter-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 18px 20px;
  box-shadow: var(--shadow);
  display: flex;
  gap: 14px;
  align-items: flex-start;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  height: 100%;
}

.chapter-card:hover {
  border-color: var(--gold-border);
  box-shadow: var(--shadow-hover);
  transform: translateY(-2px);
}

.chapter-card.is-wip {
  background: var(--surface-2);
  box-shadow: none;
  opacity: 0.78;
}

.chapter-num {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: var(--gold-soft);
  border: 1px solid var(--gold-border);
  color: var(--gold) !important;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.02rem;
  font-weight: 700;
  flex-shrink: 0;
}

.chapter-title {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.06rem;
  color: var(--text) !important;
  line-height: 1.3;
  margin-bottom: 8px;
}

.chapter-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

/* Аудио */
div[data-testid="stAudio"],
div[data-testid="stAudio"] > div {
  width: 100% !important;
  max-width: 100% !important;
  min-width: 0 !important;
}

div[data-testid="stAudio"] {
  margin-top: 8px;
}

audio {
  width: 100%;
  height: 40px;
  border-radius: 10px;
}

/* Персонажи */
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
  height: 100%;
}

[data-testid="stElementContainer"]:has(.character-card) {
  height: 100%;
}

[data-testid="stElementContainer"]:has(.character-card) .stMarkdown,
[data-testid="stElementContainer"]:has(.character-card) .stMarkdown > div,
[data-testid="stElementContainer"]:has(.character-card) [data-testid="stMarkdownContainer"] {
  height: 100%;
}

.character-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 20px;
  box-shadow: var(--shadow);
  padding: 22px 20px;
  min-height: 560px;
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 14px;
  color: var(--text);
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.character-card:hover {
  border-color: var(--gold-border);
  box-shadow: var(--shadow-hover);
  transform: translateY(-2px);
}

.char-head {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.char-avatar {
  width: 92px;
  height: 92px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 2rem;
  font-weight: 700;
  color: #F5EBD3 !important;
  background: linear-gradient(135deg, #1B3A57 0%, #2E5B7E 55%, #C5A059 130%);
  border: 3px solid var(--gold-border);
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.16);
  margin-bottom: 12px;
}

.char-image {
  width: 92px;
  height: 92px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid var(--gold-border);
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.16);
  margin-bottom: 12px;
}

.char-name {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text) !important;
  margin-bottom: 4px;
}

.char-role {
  font-size: 0.85rem;
  color: var(--text-soft) !important;
  line-height: 1.5;
  margin-bottom: 6px;
}

.char-age {
  font-size: 0.66rem;
  color: var(--gold) !important;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-weight: 800;
}

.char-section {
  border-top: 1px solid var(--divider);
  padding-top: 12px;
}

.char-label {
  font-size: 0.64rem;
  color: var(--gold) !important;
  text-transform: uppercase;
  letter-spacing: 0.16em;
  font-weight: 800;
  margin-bottom: 6px;
}

.char-motivation,
.char-arc {
  font-size: 0.89rem;
  color: var(--text) !important;
  line-height: 1.65;
}

.char-quote {
  margin-top: auto;
  border-top: 1px solid var(--divider);
  padding-top: 14px;
  font-style: italic;
  color: var(--text-soft) !important;
  line-height: 1.6;
  font-size: 0.88rem;
}

.quote-mark {
  color: var(--gold) !important;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.35rem;
  line-height: 0;
  vertical-align: -0.15em;
}

/* Музыка */
.note-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--gold);
  border-radius: 16px;
  padding: 14px 18px;
  color: var(--text-soft) !important;
  line-height: 1.6;
  font-size: 0.88rem;
  box-shadow: var(--shadow);
  margin-bottom: 14px;
}

.note-card b {
  color: var(--text) !important;
}

div[data-testid="stExpander"] {
  border: 1px solid var(--border) !important;
  border-radius: 18px !important;
  background: var(--surface) !important;
  box-shadow: var(--shadow);
  overflow: hidden;
  margin-bottom: 14px;
}

div[data-testid="stExpander"] summary {
  padding: 14px 18px;
  font-weight: 600;
  color: var(--text) !important;
}

div[data-testid="stExpander"] summary p {
  color: var(--text) !important;
  font-size: 0.96rem;
}

.album-cover {
  width: 132px;
  height: 132px;
  border-radius: 16px;
  object-fit: cover;
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
  display: block;
}

.album-cover-fallback {
  width: 132px;
  height: 132px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: linear-gradient(135deg, #172635 0%, #0F1A24 100%);
  border: 1px solid var(--gold-border);
  color: #F3E7C3 !important;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 1.5rem;
  font-weight: 700;
  box-shadow: var(--shadow);
}

.album-title {
  font-size: 1.2rem;
  color: var(--text) !important;
  margin: 0 0 4px 0;
  font-weight: 600;
}

.album-desc {
  color: var(--text-soft) !important;
  font-size: 0.86rem;
  line-height: 1.5;
}

div[class*="st-key-track_row_"] {
  padding: 12px 8px;
  border-bottom: 1px solid var(--divider);
  border-radius: 12px;
  transition: background 0.2s ease;
}

div[class*="st-key-track_row_"]:hover {
  background: var(--track-hover);
}

div[class*="st-key-track_row_"]:last-child {
  border-bottom: none;
}

.track-num {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 0.92rem;
  color: var(--text-faint) !important;
  padding-top: 2px;
}

.track-title {
  font-size: 1rem;
  color: var(--text) !important;
  line-height: 1.3;
  margin-bottom: 2px;
  font-weight: 600;
}

.track-scene {
  font-size: 0.78rem;
  color: var(--text-soft) !important;
  margin-bottom: 6px;
}

.track-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* Служебные тексты Streamlit */
[data-testid="stCaptionContainer"] p,
.stCaption p,
.small-muted {
  color: var(--text-soft) !important;
  font-size: 0.82rem;
}

div[data-testid="stAlert"] {
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
}

@media (max-width: 900px) {
  .block-container {
    padding: 1rem 1rem 2.5rem 1rem;
  }
  .topbar-sub {
    display: none;
  }
  .character-card {
    min-height: auto;
  }
  .cover-fallback {
    min-height: 260px;
    padding: 16px 8px;
  }
  .cover-fallback:before {
    inset: 7px;
    border-radius: 12px;
  }
  .cover-anchor {
    font-size: 38px;
    margin-bottom: 6px;
  }
  .cover-kicker {
    font-size: 0.52rem;
    letter-spacing: 0.12em;
  }
  .cover-title {
    font-size: 0.82rem;
    margin-top: 6px;
    padding: 0 2px;
  }
  .cover-author {
    font-size: 0.68rem;
    margin-top: 5px;
  }
}
"""

st.markdown(
    f"<style>\n:root {{\n{theme_vars}\n}}\n{BASE_CSS}\n</style>",
    unsafe_allow_html=True,
)

# --- Данные книги ---
book = load_book_info()
book_title = str(book.get("title", "Последняя нота"))
book_subtitle = str(book.get("subtitle", "Аудио-приключение на краю света"))
book_author = str(book.get("author", "Михаил Соколов"))
book_annotation = str(book.get("annotation", ""))
book_genre = str(book.get("genre", ""))
book_status = str(book.get("status", ""))

st.markdown(
    f"""
    <div class="topbar">
      <div class="topbar-brand">{escape(book_title)}</div>
      <div class="topbar-sub">Аудиокнига · Саундтрек · Персонажи</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_audio, tab_characters, tab_music = st.tabs(
    ["Аудиокнига", "Персонажи", "Музыка"],
    key="main_tabs",
)

# --- Вкладка: Аудиокнига ---
with tab_audio:
    cover_uri = image_to_data_uri(COVER_PATH)
    left, right = st.columns([0.95, 1.75], gap="large")

    with left:
        if cover_uri:
            st.markdown(
                f"""
                <div class="cover-frame">
                  <img class="cover-image" src="{cover_uri}" alt="{escape(book_title)}" />
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="cover-fallback">
                  <div class="cover-anchor">⚓</div>
                  <div class="cover-kicker">Аудиокнига</div>
                  <div class="cover-title">{escape(book_title)}</div>
                  <div class="cover-author">{escape(book_author)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with right:
        st.markdown(
            '<div class="hero-kicker">Аудиокнига · Морская история</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f"<h1 class='hero-title'>{escape(book_title)}</h1>", unsafe_allow_html=True)
        st.markdown(f"<div class='hero-subtitle'>{escape(book_subtitle)}</div>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="meta-row">
              <span class="meta-pill"><b>Автор</b> {escape(book_author)}</span>
              <span class="meta-pill"><b>Жанр</b> {escape(book_genre)}</span>
              <span class="meta-pill"><b>Статус</b> {escape(book_status)}</span>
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

    st.markdown(
        f"""
        <div class="section-head">
          <div class="section-title">Оглавление</div>
          <div class="section-sub">{escape(book_status)}. Готовые главы можно слушать, остальные появятся по мере записи.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chapters = load_chapters()
    if not chapters:
        st.info("Оглавление пока не добавлено.")
    else:
        chapter_cols = st.columns(2, gap="medium")
        for idx, chapter in enumerate(chapters):
            chapter_title = str(chapter.get("title", "Без названия"))
            chapter_file = str(chapter.get("file", "")).strip()
            chapter_status = str(chapter.get("status", "В работе")).strip() or "В работе"
            chapter_duration = str(chapter.get("duration", "")).strip()
            is_ready = chapter_status.lower().startswith("готов")
            audio_path = AUDIO_DIR / chapter_file if chapter_file else None
            has_audio = audio_available(audio_path)

            badges = [
                f'<span class="badge {"badge-ready" if is_ready else "badge-wip"}">{escape(chapter_status)}</span>'
            ]
            if chapter_duration:
                badges.append(f'<span class="badge badge-muted">{escape(chapter_duration)}</span>')
            if has_audio:
                badges.append('<span class="badge badge-audio">▶ Слушать</span>')
            else:
                badges.append('<span class="badge badge-muted">Аудио ещё не загружено</span>')

            card_html = f"""
            <div class="chapter-card{' is-wip' if not is_ready else ''}">
              <div class="chapter-num">{idx + 1:02d}</div>
              <div class="chapter-body">
                <div class="chapter-title">{escape(chapter_title)}</div>
                <div class="chapter-meta">{''.join(badges)}</div>
              </div>
            </div>
            """
            with chapter_cols[idx % 2]:
                st.markdown(card_html, unsafe_allow_html=True)
                if has_audio and audio_path is not None:
                    try:
                        st.audio(audio_path.read_bytes(), format="audio/mp3")
                    except Exception:
                        st.markdown(
                            '<span class="badge badge-muted">Не удалось загрузить аудио</span>',
                            unsafe_allow_html=True,
                        )

# --- Вкладка: Персонажи ---
with tab_characters:
    st.markdown(
        """
        <div class="section-head">
          <div class="section-title">Персонажи</div>
          <div class="section-sub">Команда экспедиции и люди из прошлого, чьи голоса звучат в истории.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    characters = load_characters()
    if characters is None:
        st.error("Файл с персонажами не найден.")
    elif not characters:
        st.info("Файл с персонажами найден, но список персонажей пуст или повреждён.")
    else:
        filter_value = st.selectbox(
            "Фильтр по ролям",
            options=["Все персонажи", "Команда", "Прошлое", "Компания"],
            index=0,
            key="characters_role_filter",
        )

        if filter_value == "Команда":
            filtered = [c for c in characters if str(c.get("id")) in TEAM_IDS]
        elif filter_value == "Прошлое":
            filtered = [c for c in characters if str(c.get("id")) in PAST_IDS]
        elif filter_value == "Компания":
            filtered = [c for c in characters if str(c.get("id")) in COMPANY_IDS]
        else:
            filtered = characters

        st.caption(f"Показано: {len(filtered)} из {len(characters)}")
        if not filtered:
            st.info("По выбранному фильтру персонажей нет.")
        else:
            cols_per_row = 3
            for row_start in range(0, len(filtered), cols_per_row):
                row = filtered[row_start:row_start + cols_per_row]
                cols = st.columns(cols_per_row, gap="large")
                for col, character in zip(cols, row):
                    with col:
                        name = str(character.get("name", "Без имени"))
                        role = str(character.get("role", ""))
                        age = str(character.get("age", "")).strip()
                        motivation = str(character.get("motivation", ""))
                        arc = str(character.get("arc", ""))
                        quote = str(character.get("quote", "")).strip()
                        initials = str(character.get("initials", "")).strip()
                        image_value = str(character.get("image", "")).strip()
                        image_path = (BASE_DIR / image_value) if image_value else None
                        img_src = image_to_data_uri(image_path) if image_path else None

                        if img_src:
                            avatar_html = (
                                f'<img class="char-image" src="{img_src}" alt="{escape(name)}" />'
                            )
                        else:
                            avatar_html = (
                                f'<div class="char-avatar">{escape(get_initials(name, initials))}</div>'
                            )

                        age_html = (
                            f'<div class="char-age">{escape(age)}</div>'
                            if age and age != "—"
                            else ""
                        )
                        quote_html = (
                            f'<div class="char-quote"><span class="quote-mark">«</span>'
                            f'{escape(quote)}<span class="quote-mark">»</span></div>'
                            if quote
                            else ""
                        )

                        card_html = f"""
                        <div class="character-card">
                          <div class="char-head">
                            {avatar_html}
                            <div class="char-name">{escape(name)}</div>
                            <div class="char-role">{escape(role)}</div>
                            {age_html}
                          </div>
                          <div class="char-section">
                            <div class="char-label">Мотивация</div>
                            <div class="char-motivation">{escape(motivation)}</div>
                          </div>
                          <div class="char-section">
                            <div class="char-label">Арка</div>
                            <div class="char-arc">{escape(arc)}</div>
                          </div>
                          {quote_html}
                        </div>
                        """
                        st.markdown(card_html, unsafe_allow_html=True)

# --- Вкладка: Музыка ---
with tab_music:
    st.markdown(
        """
        <div class="section-head">
          <div class="section-title">Музыка</div>
          <div class="section-sub">Саундтрек к главам: сырая запись переходит в аранжировку, треки с треснувшего цилиндра звучат со щелчком.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    albums = load_tracks()
    tracks_data = load_json(TRACKS_PATH, {})
    format_note = str(tracks_data.get("format", "")).strip() if isinstance(tracks_data, dict) else ""

    if albums is None:
        st.error("Файл с треками не найден.")
    elif not albums:
        st.info("Файл с треками найден, но список альбомов пуст или повреждён.")
    else:
        total_tracks = sum(
            len([t for t in album.get("tracks", []) if isinstance(t, dict)])
            for album in albums
            if isinstance(album, dict)
        )
        note_text = f"<b>Всего треков: {total_tracks}.</b>"
        if format_note:
            note_text += f" {escape(format_note)}"
        st.markdown(f'<div class="note-card">{note_text}</div>', unsafe_allow_html=True)

        only_available = st.checkbox(
            "Показывать только доступные треки",
            value=False,
            key="music_only_available",
        )
        query = track_search.strip()
        if query:
            st.caption(f"Поиск по трекам: «{query}»")

        visible_albums = 0
        for album_idx, album in enumerate(albums):
            if not isinstance(album, dict):
                continue
            album_id = str(album.get("id", "")).strip()
            album_title = str(album.get("title", "Альбом"))
            album_desc = str(album.get("description", ""))
            tracks = album.get("tracks", [])
            if not isinstance(tracks, list):
                tracks = []

            filtered_tracks = []
            for track_idx, track in enumerate(tracks, 1):
                if not isinstance(track, dict):
                    continue
                if not track_matches_search(track, query):
                    continue
                track_path = resolve_track_path(track)
                exists = audio_available(track_path)
                if only_available and not exists:
                    continue
                filtered_tracks.append((track_idx, track, track_path, exists))

            if not filtered_tracks:
                continue

            visible_albums += 1
            expander_label = f"{album_title} — {album_desc}" if album_desc else album_title
            with st.expander(expander_label, expanded=False):
                top_l, top_r = st.columns([1, 3.2], gap="medium")
                with top_l:
                    cover_value = str(album.get("cover", "")).strip()
                    cover_path = (
                        (BASE_DIR / cover_value)
                        if cover_value
                        else (BASE_DIR / "music" / f"{album_id}.jpg")
                    )
                    cover_uri = image_to_data_uri(cover_path) if cover_path.exists() else None
                    if cover_uri:
                        st.markdown(
                            f'<img class="album-cover" src="{cover_uri}" alt="{escape(album_title)}" />',
                            unsafe_allow_html=True,
                        )
                    else:
                        album_initial = escape(album_title[:1].upper() or "♪")
                        st.markdown(
                            f'<div class="album-cover-fallback">{album_initial}</div>',
                            unsafe_allow_html=True,
                        )
                with top_r:
                    st.markdown(
                        f'<div class="album-title">{escape(album_title)}</div>'
                        + (f'<div class="album-desc">{escape(album_desc)}</div>' if album_desc else ""),
                        unsafe_allow_html=True,
                    )

                st.markdown('<div style="height: 10px"></div>', unsafe_allow_html=True)
                for track_idx, track, track_path, exists in filtered_tracks:
                    title = str(track.get("title", "Без названия"))
                    duration = str(track.get("duration", "")).strip()
                    scene = str(track.get("scene", "")).strip()
                    is_click = bool(track.get("click"))

                    with st.container(key=f"track_row_{album_idx}_{track_idx}"):
                        c_num, c_info, c_audio = st.columns([0.45, 3.0, 2.4], gap="small")
                        with c_num:
                            st.markdown(
                                f'<div class="track-num">{track_idx:02d}</div>',
                                unsafe_allow_html=True,
                            )
                        with c_info:
                            badges = []
                            if duration:
                                badges.append(
                                    f'<span class="badge badge-muted">{escape(duration)}</span>'
                                )
                            badges.append(
                                '<span class="badge badge-format">Сырая запись → аранжировка</span>'
                            )
                            if is_click:
                                badges.append(
                                    '<span class="badge badge-click">Треснувший цилиндр · щелчок</span>'
                                )
                            scene_html = (
                                f'<div class="track-scene">{escape(scene)}</div>' if scene else ""
                            )
                            st.markdown(
                                f"""
                                <div class="track-title">{escape(title)}</div>
                                {scene_html}
                                <div class="track-badges">{''.join(badges)}</div>
                                """,
                                unsafe_allow_html=True,
                            )
                        with c_audio:
                            if exists and track_path is not None:
                                try:
                                    st.audio(track_path.read_bytes(), format="audio/mp3")
                                except Exception:
                                    st.markdown(
                                        '<span class="badge badge-muted">Не удалось загрузить файл</span>',
                                        unsafe_allow_html=True,
                                    )
                            else:
                                st.markdown(
                                    '<span class="badge badge-muted">Файл ещё не добавлен</span>',
                                    unsafe_allow_html=True,
                                )

        if visible_albums == 0:
            if query:
                st.info("По запросу ничего не найдено.")
            else:
                st.info("Нет треков для отображения.")

# --- Применение выбранной скорости к audio-элементам ---
st.html(
    f"""
    <script>
    (function() {{
        const win = window.parent || window;
        const doc = win.document;
        const rate = {speed_value};
        if (win.__lastNoteRateTimer) {{
            win.clearInterval(win.__lastNoteRateTimer);
        }}
        function applyRate() {{
            try {{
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
        win.setTimeout(applyRate, 300);
        win.setTimeout(applyRate, 1000);
        win.__lastNoteRateTimer = win.setInterval(applyRate, 2000);
    }})();
    </script>
    """,
    unsafe_allow_javascript=True,
)
