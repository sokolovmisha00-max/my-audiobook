import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Моя Аудиокнига", page_icon="🎧", layout="centered")

st.title("🎧 Моя Аудиокнига")
st.write("Выберите главу для прослушивания.")

AUDIO_DIR = Path("audio")
audio_files = sorted(list(AUDIO_DIR.glob("*.mp3")))

if not audio_files:
    st.warning("В папке 'audio' пока нет файлов. Добавь .mp3, чтобы они появились здесь.")
else:
    for audio in audio_files:
        st.subheader(f"📖 {audio.stem}")
        st.audio(str(audio), format="audio/mp3")
        st.divider()
