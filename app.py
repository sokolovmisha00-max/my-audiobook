from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


# --- Настройки страницы ---
st.set_page_config(
    page_title="Моя Аудиокнига",
    page_icon="🎧",
    layout="centered",
)

AUDIO_DIR = Path(__file__).parent / "audio"
SPEED_OPTIONS = ["0.5x", "1.0x", "1.5x", "2.0x"]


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
</style>
"""

base_css = """
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 860px;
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
    "Слушайте главы в удобном порядке. Добавьте MP3-файлы в папку `audio/`, "
    "и они появятся на этой странице."
)

# --- Список файлов ---
audio_files = load_audio_files(AUDIO_DIR)

if not audio_files:
    st.warning("В папке 'audio' пока нет файлов. Добавь .mp3, чтобы они появились здесь.")
    st.info("Подсказка: назовите файлы, например, `01_Вступление.mp3`, `02_Глава_1.mp3`.")
else:
    st.caption(f"Найдено файлов: {len(audio_files)}")

    for index, audio_path in enumerate(audio_files, start=1):
        title = format_title(audio_path)
        # Карточка главы
        st.markdown(
            f"""
            <div class="audiobook-card">
                <p class="audiobook-title">{index}. {title}</p>
                <p class="audiobook-meta">{audio_path.name}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Встроенный плеер Streamlit
        try:
            with audio_path.open("rb") as audio_file:
                audio_bytes = audio_file.read()
            st.audio(audio_bytes, format="audio/mp3")
        except OSError:
            st.error(f"Не удалось прочитать файл: {audio_path.name}")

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
