import json
from html import escape
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


# --- Настройки страницы ---
st.set_page_config(
    page_title="Моя Аудиокнига",
    page_icon="🎧",
    layout="centered",
)

BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "audio"
CHARACTERS_PATH = BASE_DIR / "characters" / "characters.json"
TRACKS_PATH = BASE_DIR / "music" / "tracks.json"
SPEED_OPTIONS = ["0.5x", "1.0x", "1.5x", "2.0x"]
TEAM_IDS = {"mark", "boatswain", "navigator", "captain", "cartographer"}
PAST_IDS = {"pianist", "grandfather"}


def load_audio_files(audio_dir: Path) -> list[Path]:
    """Возвращает список MP3-файлов из папки, отсортированный по имени."""
    if not audio_dir.exists():
        audio_dir.mkdir(parents=True, exist_ok=True)
    return sorted(
        [p for p in audio_dir.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"],
        key=lambda p: p.name.lower(),
    )


def format_title(path: Path) -> str:
    """Преобразует имя файла в читаемое название."""
    return path.stem.replace("_", " ").replace("-", " ").strip()


def load_characters(path: Path) -> list[dict] | None:
    """Загружает персонажей из JSON. Возвращает None, если файла нет или формат неверный."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    characters = data.get("characters", [])
    return characters if isinstance(characters, list) else []


def load_tracks(path: Path) -> list[dict] | None:
    """Загружает альбомы/треки из JSON. Возвращает None, если файла нет."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    albums = data.get("albums", [])
    return albums if isinstance(albums, list) else []


def get_initials(name: str) -> str:
    """Возвращает инициалы для заглушки."""
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def make_placeholder_svg(name: str) -> str:
    """Создаёт SVG-заглушку (серый квадрат с инициалами)."""
    initials = escape(get_initials(name))
    label = escape(name)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#6b7280"/>
      <stop offset="100%" stop-color="#4b5563"/>
    </linearGradient>
  </defs>
  <rect width="400" height="400" fill="url(#g)"/>
  <circle cx="200" cy="170" r="62" fill="#9ca3af" opacity="0.35"/>
  <text x="200" y="190" text-anchor="middle" font-family="Arial, sans-serif" font-size="72" fill="#f3f4f6" font-weight="700">{initials}</text>
  <text x="200" y="320" text-anchor="middle" font-family="Arial, sans-serif" font-size="24" fill="#e5e7eb">{label}</text>
</svg>"""


def render_character_card(character: dict) -> None:
    """Отрисовывает карточку персонажа."""
    name = str(character.get("name", "Без имени"))
    role = str(character.get("role", ""))
    age = str(character.get("age", ""))
    motivation = str(character.get("motivation", ""))
    arc = str(character.get("arc", ""))
    quote = str(character.get("quote", ""))
    image_value = str(character.get("image", "")).strip()

    image_path = (BASE_DIR / image_value) if image_value else None
    if image_path and image_path.exists() and image_path.is_file():
        st.image(str(image_path), width=200)
    else:
        st.image(make_placeholder_svg(name), width=200)

    st.markdown(f"### {escape(name)}")
    if role:
        st.markdown(f"**{escape(role)}**")
    if age:
        st.markdown(f"**Возраст:** {escape(age)}")
    if motivation:
        st.markdown(f"*{escape(motivation)}*")
    if arc:
        st.markdown(escape(arc))
    if quote:
        st.markdown(
            f"<p class='character-quote'>«{escape(quote)}»</p>",
            unsafe_allow_html=True,
        )


def track_matches_search(track: dict, query: str) -> bool:
    """Проверяет, подходит ли трек под поисковый запрос."""
    if not query:
        return True
    title = str(track.get("title", ""))
    return query.lower() in title.lower()


def resolve_track_path(track: dict) -> Path | None:
    """Возвращает путь к файлу трека, если он задан."""
    file_value = str(track.get("file", "")).strip()
    if not file_value:
        return None
    return BASE_DIR / file_value


# --- Боковая панель ---
with st.sidebar:
    st.header("Настройки")
    speed_label = st.selectbox(
        "Скорость воспроизведения",
        options=SPEED_OPTIONS,
        index=1,  # 1.0x по умолчанию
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

# --- Стили (ночной режим + мобильная адаптивность) ---
night_css = """
<style>
    .stApp {
        background-color: #121417;
        color: #f2f2f2;
    }
    [data-testid="stSidebar"] {
        background-color: #1a1e24;
    }
    [data-testid="stSidebar"] * {
        color: #f2f2f2 !important;
    }
    .audiobook-card {
        background: #1d222a;
        border: 1px solid #333a45;
    }
    .audiobook-title {
        color: #f5f5f5;
    }
    .audiobook-meta {
        color: #c7c7c7;
    }
    .character-quote {
        color: #b8bec7;
    }
    .track-scene {
        color: #aeb6c2;
    }
    .track-title {
        color: #f2f2f2;
    }
</style>
""" if night_mode else """
<style>
    .audiobook-card {
        background: #ffffff;
        border: 1px solid #e6e6e6;
    }
    .audiobook-title {
        color: #1f1f1f;
    }
    .audiobook-meta {
        color: #5c5c5c;
    }
    .character-quote {
        color: #6b7280;
    }
    .track-scene {
        color: #6b7280;
    }
    .track-title {
        color: #1f1f1f;
    }
</style>
"""

base_css = """
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 980px;
    }
    .audiobook-card {
        border-radius: 14px;
        padding: 14px 16px 10px 16px;
        margin-bottom: 14px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    .audiobook-title {
        font-size: 1.02rem;
        font-weight: 700;
        margin: 0 0 2px 0;
        line-height: 1.35;
        word-break: break-word;
    }
    .audiobook-meta {
        font-size: 0.85rem;
        margin: 0 0 8px 0;
    }
    /* Плеер не должен выходить за границы на мобильных */
    div[data-testid="stAudio"],
    div[data-testid="stAudio"] > div,
    audio {
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        display: block;
    }
    audio {
        height: 40px;
    }
    /* Карточки персонажей */
    .character-quote {
        font-size: 0.95rem;
        margin-top: 0.25rem;
        margin-bottom: 0.5rem;
    }
    div[data-testid="stImage"] img {
        border-radius: 10px;
        object-fit: cover;
        max-width: 100%;
        height: auto;
    }
    /* Треки */
    .track-title {
        font-size: 0.98rem;
        font-weight: 700;
        margin: 0 0 2px 0;
        line-height: 1.35;
    }
    .track-scene {
        font-size: 0.84rem;
        margin: 0 0 6px 0;
        line-height: 1.4;
    }
    @media (max-width: 640px) {
        .block-container {
            padding-left: 0.8rem;
            padding-right: 0.8rem;
        }
        .audiobook-card {
            padding: 12px 12px 8px 12px;
        }
        .audiobook-title {
            font-size: 0.98rem;
        }
    }
</style>
"""

st.markdown(base_css, unsafe_allow_html=True)
st.markdown(night_css, unsafe_allow_html=True)

# --- Заголовок ---
st.title("🎧 Моя Аудиокнига")
st.write(
    "Слушайте главы, знакомьтесь с персонажами и включайте саундтрек истории."
)

tab_audio, tab_characters, tab_music = st.tabs(["🎧 Аудиокнига", "👥 Персонажи", "🎵 Музыка"])

# --- Вкладка: Аудиокнига ---
with tab_audio:
    st.subheader("Аудиокнига")
    st.write(
        "Добавьте MP3-файлы в папку `audio/`, и они появятся на этой странице."
    )

    audio_files = load_audio_files(AUDIO_DIR)

    if not audio_files:
        st.warning("В папке 'audio' пока нет файлов. Добавь .mp3, чтобы они появились здесь.")
        st.info("Подсказка: назовите файлы, например, `01_Вступление.mp3`, `02_Глава_1.mp3`.")
    else:
        st.caption(f"Найдено файлов: {len(audio_files)}")

        for index, audio_path in enumerate(audio_files, start=1):
            title = format_title(audio_path)
            st.markdown(
                f"""
                <div class="audiobook-card">
                    <p class="audiobook-title">{index}. {escape(title)}</p>
                    <p class="audiobook-meta">{escape(audio_path.name)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            try:
                audio_bytes = audio_path.read_bytes()
                st.audio(audio_bytes, format="audio/mp3")
            except OSError:
                st.error(f"Не удалось прочитать файл: {audio_path.name}")

# --- Вкладка: Персонажи ---
with tab_characters:
    st.subheader("Персонажи")
    st.write("Карточки героев истории.")

    characters = load_characters(CHARACTERS_PATH)
    if characters is None:
        st.error("Файл с персонажами не найден.")
    elif not characters:
        st.warning("Файл с персонажами найден, но список персонажей пуст или повреждён.")
    else:
        filter_value = st.selectbox(
            "Фильтр по персонажам",
            options=["Все", "Команда", "Прошлое"],
            index=0,
        )

        if filter_value == "Команда":
            filtered = [c for c in characters if str(c.get("id")) in TEAM_IDS]
        elif filter_value == "Прошлое":
            filtered = [c for c in characters if str(c.get("id")) in PAST_IDS]
        else:
            filtered = characters

        if not filtered:
            st.info("По выбранному фильтру персонажей нет.")
        else:
            cards_container = st.container()
            with cards_container:
                cols_per_row = 2
                for i in range(0, len(filtered), cols_per_row):
                    row = filtered[i:i + cols_per_row]
                    cols = st.columns(cols_per_row, gap="large")
                    for col, character in zip(cols, row):
                        with col:
                            with st.container(border=True):
                                render_character_card(character)

# --- Вкладка: Музыка ---
with tab_music:
    st.subheader("Саундтрек")
    st.write("Музыка по альбомам и сценам.")

    albums = load_tracks(TRACKS_PATH)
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
            album_title = str(album.get("title", "Альбом"))
            album_desc = str(album.get("description", ""))
            tracks = album.get("tracks", [])
            if not isinstance(tracks, list):
                tracks = []

            # Фильтрация треков по поиску и доступности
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
            expander_label = f"{album_title} — {album_desc}" if album_desc else album_title
            with st.expander(expander_label, expanded=False):
                tracks_container = st.container()
                with tracks_container:
                    for track, track_path, exists in filtered_tracks:
                        title = str(track.get("title", "Без названия"))
                        duration = str(track.get("duration", "")).strip()
                        scene = str(track.get("scene", "")).strip()

                        # Название и длительность в одну строку
                        title_line = f"{escape(title)}"
                        if duration:
                            title_line += f" <span style='opacity:0.75; font-weight:500;'>· {escape(duration)}</span>"
                        st.markdown(
                            f"<p class='track-title'>{title_line}</p>",
                            unsafe_allow_html=True,
                        )

                        # Сцена (серым, мелким шрифтом)
                        if scene:
                            st.markdown(
                                f"<p class='track-scene'>{escape(scene)}</p>",
                                unsafe_allow_html=True,
                            )

                        # Плеер или сообщение об отсутствии файла
                        if exists and track_path is not None:
                            try:
                                st.audio(track_path.read_bytes(), format="audio/mp3")
                            except OSError:
                                st.warning("Файл не найден")
                        else:
                            st.warning("Файл не найден")

                        st.divider()

        if visible_albums == 0:
            if query:
                st.info("По запросу ничего не найдено.")
            else:
                st.info("Нет треков для отображения.")

# --- Применение выбранной скорости к audio-элементам ---
# Небольшой JS: Streamlit рендерит <audio> на странице; меняем playbackRate.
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
                    if (a.playbackRate !== rate) {{
                        a.playbackRate = rate;
                    }}
                    // Сохраняем скорость при смене источника/перезагрузке плеера
                    if (!a.__rateBound) {{
                        a.__rateBound = true;
                        a.addEventListener('loadedmetadata', () => {{ a.playbackRate = rate; }});
                        a.addEventListener('play', () => {{ a.playbackRate = rate; }});
                    }}
                }});
            }} catch (e) {{
                // Безопасно игнорируем, если доступ к родительскому документу ограничен
            }}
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
