import streamlit as st
import json
import os
from pathlib import Path
import hashlib
from datetime import datetime
import shutil
import base64

# Configuración de página
st.set_page_config(
    page_title="Repertorio Coro",
    page_icon="🎵",
    layout="wide"
)

# Rutas
BASE_DIR = Path(__file__).parent
AUDIOS_DIR = BASE_DIR / "audios"
CONFIG_FILE = BASE_DIR / "config.json"

# Formatos de audio soportados
AUDIO_EXTENSIONS = ["mp3", "mp4", "m4a"]

# Crear directorios si no existen
AUDIOS_DIR.mkdir(exist_ok=True)

# Funciones de configuración
def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
            if "title" not in config:
                config["title"] = "Repertorio Coro"
                save_config(config)
            return config
    else:
        config = {
            "title": "Arreglos musicales Coro Corazones Inquietos",
            "admin_password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
            "sections": ["Sección 1"],
            "songs": []
        }
        save_config(config)
        return config

def save_config(config):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

# Funciones de autenticación
def check_password(password):
    config = load_config()
    return hashlib.sha256(password.encode()).hexdigest() == config["admin_password_hash"]

def change_password(new_password):
    config = load_config()
    config["admin_password_hash"] = hashlib.sha256(new_password.encode()).hexdigest()
    save_config(config)

def update_title(new_title):
    config = load_config()
    config["title"] = new_title
    save_config(config)

# Funciones auxiliares para manejo de archivos de audio
def find_audio_file(song_dir, voz):
    """Busca un archivo de audio para una voz específica, independientemente de la extensión"""
    if song_dir.exists():
        for ext in AUDIO_EXTENSIONS:
            file_path = song_dir / f"{voz}.{ext}"
            if file_path.exists():
                return file_path
    return None

def get_audio_path(section, name, voz):
    """Retorna la ruta del archivo de audio si existe"""
    song_dir = AUDIOS_DIR / section / name
    return find_audio_file(song_dir, voz)

def audio_exists(section, name, voz):
    """Verifica si existe un archivo de audio para una voz"""
    return get_audio_path(section, name, voz) is not None

def get_audio_format(audio_path):
    """Determina el formato MIME del archivo de audio"""
    if audio_path is None:
        return "audio/mp3"
    ext = audio_path.suffix.lower()
    format_map = {
        ".mp3": "audio/mp3",
        ".mp4": "video/mp4",
        ".m4a": "audio/mp4"
    }
    return format_map.get(ext, "audio/mp3")

# Funciones de gestión de canciones
def add_song(section, name, audio_files):
    config = load_config()
    
    song_dir = AUDIOS_DIR / section / name
    song_dir.mkdir(parents=True, exist_ok=True)
    
    voces = ["voz1", "voz2", "voz3", "voz4"]
    for voz, file in zip(voces, audio_files):
        if file is not None:
            ext = file.name.split('.')[-1].lower()
            if ext not in AUDIO_EXTENSIONS:
                ext = "mp3"
            
            file_path = song_dir / f"{voz}.{ext}"
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())
    
    song = {
        "section": section,
        "name": name,
        "date_added": datetime.now().isoformat()
    }
    config["songs"].append(song)
    save_config(config)

def update_song(section, name, audio_files):
    config = load_config()
    
    song_dir = AUDIOS_DIR / section / name
    song_dir.mkdir(parents=True, exist_ok=True)
    
    voces = ["voz1", "voz2", "voz3", "voz4"]
    for voz, file in zip(voces, audio_files):
        if file is not None:
            existing = find_audio_file(song_dir, voz)
            if existing:
                existing.unlink()
            
            ext = file.name.split('.')[-1].lower()
            if ext not in AUDIO_EXTENSIONS:
                ext = "mp3"
            
            file_path = song_dir / f"{voz}.{ext}"
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())

def delete_audio(section, name, voz):
    audio_path = get_audio_path(section, name, voz)
    if audio_path:
        audio_path.unlink()

def delete_song(section, name):
    config = load_config()
    
    song_dir = AUDIOS_DIR / section / name
    if song_dir.exists():
        shutil.rmtree(song_dir)
    
    config["songs"] = [s for s in config["songs"] if not (s["section"] == section and s["name"] == name)]
    save_config(config)

def add_section(section_name):
    config = load_config()
    if section_name not in config["sections"]:
        config["sections"].append(section_name)
        save_config(config)

def delete_section(section_name):
    config = load_config()
    songs_to_delete = [s for s in config["songs"] if s["section"] == section_name]
    for song in songs_to_delete:
        delete_song(section_name, song["name"])
    
    config["sections"] = [s for s in config["sections"] if s != section_name]
    save_config(config)

def move_section_up(section_name):
    config = load_config()
    idx = config["sections"].index(section_name)
    if idx > 0:
        config["sections"][idx], config["sections"][idx-1] = config["sections"][idx-1], config["sections"][idx]
        save_config(config)

def move_section_down(section_name):
    config = load_config()
    idx = config["sections"].index(section_name)
    if idx < len(config["sections"]) - 1:
        config["sections"][idx], config["sections"][idx+1] = config["sections"][idx+1], config["sections"][idx]
        save_config(config)

# Función auxiliar para renderizar una canción en la tabla
def render_song_row(song):
    """Renderiza una fila de canción con sus audios"""
    cols = st.columns([2, 1, 1, 1, 1])
    
    with cols[0]:
        st.markdown(f"**{song['name']}**")
    
    for j in range(1, 5):
        with cols[j]:
            voz = f"voz{j}"
            audio_path = get_audio_path(song["section"], song["name"], voz)
            
            if audio_path:
                audio_file = open(audio_path, "rb")
                audio_bytes = audio_file.read()
                audio_format = get_audio_format(audio_path)
                st.audio(audio_bytes, format=audio_format)
            else:
                st.write("—")
    
    st.markdown("---")

# Función auxiliar para renderizar un grupo de canciones bajo un encabezado de sección
def render_section_group(section_name, songs, search_term):
    """Renderiza un grupo de canciones de una sección específica"""
    # Filtrar por búsqueda
    if search_term:
        songs = [s for s in songs if search_term.lower() in s["name"].lower()]
    
    if not songs:
        return
    
    # Ordenar alfabéticamente
    songs = sorted(songs, key=lambda x: x["name"])
    
    # Encabezado de sección
    st.markdown(f"### {section_name}")
    
    # Headers de la tabla
    header_cols = st.columns([2, 1, 1, 1, 1])
    with header_cols[0]:
        st.markdown("**Canción**")
    with header_cols[1]:
        st.markdown("**Voz 1**")
    with header_cols[2]:
        st.markdown("**Voz 2**")
    with header_cols[3]:
        st.markdown("**Voz 3**")
    with header_cols[4]:
        st.markdown("**Voz 4**")
    
    st.markdown("---")
    
    # Filas de canciones
    for song in songs:
        render_song_row(song)

# Vista pública
def public_view():
    config = load_config()
    st.title(f"🎵 {config['title']}")
    
    search_term = st.text_input("🔍 Buscar canción:", "")
    
    sections = ["Todas"] + config["sections"]
    tabs = st.tabs(sections)
    
    for i, tab in enumerate(tabs):
        with tab:
            section_name = sections[i]
            
            if section_name == "Todas":
                # Mostrar canciones agrupadas por sección, en el orden definido
                has_songs = False
                for sec in config["sections"]:
                    songs_in_section = [s for s in config["songs"] if s["section"] == sec]
                    if songs_in_section:
                        render_section_group(sec, songs_in_section, search_term)
                        has_songs = True
                
                if not has_songs:
                    st.info("No hay canciones en el repertorio")
            else:
                # Vista de una sección específica
                songs = [s for s in config["songs"] if s["section"] == section_name]
                
                # Filtrar por búsqueda
                if search_term:
                    songs = [s for s in songs if search_term.lower() in s["name"].lower()]
                
                # Ordenar alfabéticamente
                songs = sorted(songs, key=lambda x: x["name"])
                
                if not songs:
                    st.info("No hay canciones en esta sección")
                else:
                    # Headers de la tabla
                    header_cols = st.columns([2, 1, 1, 1, 1])
                    with header_cols[0]:
                        st.markdown("**Canción**")
                    with header_cols[1]:
                        st.markdown("**Voz 1**")
                    with header_cols[2]:
                        st.markdown("**Voz 2**")
                    with header_cols[3]:
                        st.markdown("**Voz 3**")
                    with header_cols[4]:
                        st.markdown("**Voz 4**")
                    
                    st.markdown("---")
                    
                    # Filas de canciones
                    for song in songs:
                        render_song_row(song)

# Vista de administración
def admin_view():
    st.title("🔧 Panel de Administración")
    
    config = load_config()
    
    if "editing_song" not in st.session_state:
        st.session_state.editing_song = None
    
    # Cambiar título
    with st.expander("📝 Cambiar Título de la Página"):
        new_title = st.text_input("Nuevo título:", value=config["title"])
        if st.button("Actualizar Título"):
            if new_title:
                update_title(new_title)
                st.success("Título actualizado")
                st.rerun()
    
    st.markdown("---")
    
    # Cambiar contraseña
    with st.expander("🔐 Cambiar Contraseña"):
        new_password = st.text_input("Nueva contraseña:", type="password")
        confirm_password = st.text_input("Confirmar contraseña:", type="password")
        
        if st.button("Cambiar Contraseña"):
            if new_password == confirm_password:
                if len(new_password) >= 4:
                    change_password(new_password)
                    st.success("Contraseña cambiada exitosamente")
                    st.rerun()
                else:
                    st.error("La contraseña debe tener al menos 4 caracteres")
            else:
                st.error("Las contraseñas no coinciden")
    
    st.markdown("---")
    
    # Gestión de secciones
    st.subheader("📁 Gestionar Secciones")
    
    col1, col2 = st.columns(2)
    
    with col1:
        new_section = st.text_input("Nueva sección:")
        if st.button("Agregar Sección"):
            if new_section:
                add_section(new_section)
                st.success(f"Sección '{new_section}' agregada")
                st.rerun()
    
    with col2:
        if config["sections"]:
            st.markdown("**Ordenar secciones:**")
            for i, section in enumerate(config["sections"]):
                col_up, col_name, col_down, col_del = st.columns([1, 4, 1, 1])
                with col_up:
                    if st.button("↑", key=f"up_{i}"):
                        move_section_up(section)
                        st.rerun()
                with col_name:
                    st.write(section)
                with col_down:
                    if st.button("↓", key=f"down_{i}"):
                        move_section_down(section)
                        st.rerun()
                with col_del:
                    if st.button("🗑️", key=f"del_sec_{i}"):
                        delete_section(section)
                        st.rerun()
    
    st.markdown("---")
    
    # Formulario de canción (agregar o editar)
    if st.session_state.editing_song:
        song = st.session_state.editing_song
        st.subheader(f"✏️ Editando: {song['name']}")
        
        st.markdown("**Audios actuales:**")
        
        audio_cols = st.columns(4)
        for j, voz in enumerate(["Voz 1", "Voz 2", "Voz 3", "Voz 4"]):
            with audio_cols[j]:
                voz_key = f"voz{j+1}"
                audio_path = get_audio_path(song["section"], song["name"], voz_key)
                
                if audio_path:
                    st.success(f"✓ {voz}")
                    audio_file = open(audio_path, "rb")
                    audio_bytes = audio_file.read()
                    audio_format = get_audio_format(audio_path)
                    st.audio(audio_bytes, format=audio_format)
                    
                    if st.button(f"🗑️ Eliminar {voz}", key=f"del_audio_{voz_key}"):
                        delete_audio(song["section"], song["name"], voz_key)
                        st.success(f"Audio de {voz} eliminado")
                        st.rerun()
                else:
                    st.info(f"— {voz} (sin audio)")
        
        st.markdown("---")
        
        with st.form("edit_song_form", clear_on_submit=True):
            section = st.selectbox("Sección:", config["sections"], 
                                   index=config["sections"].index(song["section"]))
            song_name = st.text_input("Nombre de la canción:", value=song["name"])
            
            st.markdown("**Subir nuevos audios (opcional - deja vacío para mantener los actuales):**")
            voz1 = st.file_uploader("Voz 1", type=AUDIO_EXTENSIONS, key="edit_voz1")
            voz2 = st.file_uploader("Voz 2", type=AUDIO_EXTENSIONS, key="edit_voz2")
            voz3 = st.file_uploader("Voz 3", type=AUDIO_EXTENSIONS, key="edit_voz3")
            voz4 = st.file_uploader("Voz 4", type=AUDIO_EXTENSIONS, key="edit_voz4")
            
            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("💾 Actualizar Canción")
            with col2:
                cancel = st.form_submit_button("❌ Cancelar Edición")
            
            if submitted:
                if song_name:
                    old_section = song["section"]
                    old_name = song["name"]
                    
                    if section != old_section or song_name != old_name:
                        old_dir = AUDIOS_DIR / old_section / old_name
                        new_dir = AUDIOS_DIR / section / song_name
                        if old_dir.exists():
                            new_dir.mkdir(parents=True, exist_ok=True)
                            for file in old_dir.iterdir():
                                shutil.copy2(file, new_dir / file.name)
                            shutil.rmtree(old_dir)
                    
                    update_song(section, song_name, [voz1, voz2, voz3, voz4])
                    
                    if section != old_section or song_name != old_name:
                        config = load_config()
                        for s in config["songs"]:
                            if s["section"] == old_section and s["name"] == old_name:
                                s["section"] = section
                                s["name"] = song_name
                                break
                        save_config(config)
                    
                    st.session_state.editing_song = None
                    st.success(f"Canción '{song_name}' actualizada")
                    st.rerun()
                else:
                    st.error("Por favor ingresa el nombre de la canción")
            
            if cancel:
                st.session_state.editing_song = None
                st.rerun()
    else:
        st.subheader("🎵 Agregar Canción")
        
        with st.form("add_song_form", clear_on_submit=True):
            section = st.selectbox("Sección:", config["sections"])
            song_name = st.text_input("Nombre de la canción:")
            
            st.markdown("**Archivos de audio - Opcional:**")
            st.info("Formatos aceptados: MP3, MP4, M4A")
            
            voz1 = st.file_uploader("Voz 1", type=AUDIO_EXTENSIONS, key="add_voz1")
            voz2 = st.file_uploader("Voz 2", type=AUDIO_EXTENSIONS, key="add_voz2")
            voz3 = st.file_uploader("Voz 3", type=AUDIO_EXTENSIONS, key="add_voz3")
            voz4 = st.file_uploader("Voz 4", type=AUDIO_EXTENSIONS, key="add_voz4")
            
            submitted = st.form_submit_button("➕ Agregar Canción")
            
            if submitted:
                if song_name:
                    if any([voz1, voz2, voz3, voz4]):
                        add_song(section, song_name, [voz1, voz2, voz3, voz4])
                        st.success(f"Canción '{song_name}' agregada exitosamente")
                        st.rerun()
                    else:
                        st.error("Debes subir al menos un archivo de audio")
                else:
                    st.error("Por favor ingresa el nombre de la canción")
    
    st.markdown("---")
    
    # Lista de canciones
    st.subheader("📋 Canciones Existentes")
    
    for section in config["sections"]:
        songs = [s for s in config["songs"] if s["section"] == section]
        if songs:
            st.markdown(f"**{section}**")
            for song in songs:
                col1, col2, col3 = st.columns([4, 1, 1])
                with col1:
                    st.write(f"• {song['name']}")
                with col2:
                    if st.button("✏️ Editar", key=f"edit_{section}_{song['name']}"):
                        st.session_state.editing_song = song
                        st.rerun()
                with col3:
                    if st.button("🗑️ Eliminar", key=f"del_{section}_{song['name']}"):
                        delete_song(section, song["name"])
                        st.rerun()

# Página principal
def main():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    
    st.sidebar.title("Navegación")
    page = st.sidebar.radio("Ir a:", ["Vista Pública", "Administración"])
    
    if page == "Administración":
        if not st.session_state.authenticated:
            st.sidebar.markdown("---")
            st.sidebar.subheader("🔐 Acceso Admin")
            password = st.sidebar.text_input("Contraseña:", type="password")
            
            if st.sidebar.button("Ingresar"):
                if check_password(password):
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.sidebar.error("Contraseña incorrecta")
        else:
            if st.sidebar.button("Cerrar Sesión"):
                st.session_state.authenticated = False
                st.rerun()
            
            admin_view()
    else:
        public_view()

if __name__ == "__main__":
    main()