"""
PBI-Copiloto — Interfaz de chat con Streamlit.
Ejecutar con: streamlit run ui/app.py  (o python run.py)
"""

import streamlit as st
import sys
import os
import json
import time
import yaml
import pandas as pd
import dotenv
from pathlib import Path
from datetime import datetime

# ── Agregar raíz del proyecto al path ──────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Cargar variables de entorno si existen
dotenv.load_dotenv(override=True)

from config.providers_registry import get_all_providers
from config.preferences import load_user_preferences, save_user_preferences

# ── Configuración de página ────────────────────────────────────────────────────
st.set_page_config(
    page_title="PBI-Copiloto",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Cargar estilos CSS personalizados ─────────────────────────────────────────
def load_css():
    st.markdown("""
    <style>
    /* ─── Variables de diseño Premium Dark Glass ────────────────────────── */
    :root {
        --primary: #8a2be2;
        --primary-light: #b05bff;
        --primary-dark: #6314a8;
        --secondary: #00d2ff;
        --accent: #ff007a;
        --bg-dark: #0a0a0f;
        --bg-card: rgba(20, 20, 30, 0.4);
        --bg-card-hover: rgba(30, 30, 45, 0.6);
        --text-primary: #f0f0f5;
        --text-secondary: #a0a0b8;
        --border: rgba(255, 255, 255, 0.08);
        --success: #00e676;
        --warning: #ffb300;
        --error: #ff1744;
        --glass-blur: blur(12px);
    }

    /* ─── Fondo y tipografía base ────────────────────────────────────── */
    .stApp {
        background: radial-gradient(circle at 15% 50%, rgba(138, 43, 226, 0.08) 0%, transparent 40%),
                    radial-gradient(circle at 85% 30%, rgba(0, 210, 255, 0.06) 0%, transparent 40%),
                    #0a0a0f;
        background-color: var(--bg-dark);
        font-family: 'Inter', sans-serif;
        color: var(--text-primary);
    }
    
    /* Google Font & FontAwesome */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    @import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css');

    /* ─── Header principal (Glassmorphism) ───────────────────────────── */
    .pbi-header {
        background: linear-gradient(135deg, rgba(138, 43, 226, 0.2), rgba(0, 210, 255, 0.15));
        backdrop-filter: var(--glass-blur);
        -webkit-backdrop-filter: var(--glass-blur);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
        position: relative;
        overflow: hidden;
    }
    .pbi-header::after {
        content: '';
        position: absolute;
        top: 0; left: -100%;
        width: 50%; height: 100%;
        background: linear-gradient(to right, transparent, rgba(255,255,255,0.05), transparent);
        transform: skewX(-20deg);
        animation: shine 6s infinite;
    }
    @keyframes shine { 
        0% { left: -100%; } 
        20% { left: 200%; }
        100% { left: 200%; }
    }
    .pbi-header h1 { 
        background: linear-gradient(to right, #fff, #b05bff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.2rem; font-weight: 700; margin: 0; letter-spacing: -0.5px; 
    }
    .pbi-header p { color: var(--text-secondary); margin: 0.5rem 0 0; font-size: 1rem; font-weight: 300; }

    /* ─── Burbujas de chat ────────────────────────────────────────────── */
    .chat-bubble-user {
        background: linear-gradient(135deg, rgba(138,43,226,0.25), rgba(138,43,226,0.05));
        backdrop-filter: blur(8px);
        color: var(--text-primary);
        border: 1px solid rgba(138, 43, 226, 0.3);
        padding: 1rem 1.4rem;
        border-radius: 18px 18px 4px 18px;
        margin: 0.75rem 0 0.75rem auto;
        max-width: 82%;
        box-shadow: 0 8px 20px rgba(0,0,0,0.2);
        font-size: 0.95rem;
        line-height: 1.6;
    }
    .chat-bubble-assistant {
        background: var(--bg-card);
        backdrop-filter: var(--glass-blur);
        -webkit-backdrop-filter: var(--glass-blur);
        color: var(--text-primary);
        border: 1px solid var(--border);
        padding: 1.2rem 1.6rem;
        border-radius: 18px 18px 18px 4px;
        margin: 0.75rem auto 0.75rem 0;
        max-width: 82%;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        font-size: 0.95rem;
        line-height: 1.6;
        word-wrap: break-word;
    }
    .chat-bubble-assistant code {
        font-family: 'JetBrains Mono', monospace;
        background-color: #E2E8F0;
        border: 1px solid #CBD5E1;
        padding: 0.15rem 0.4rem;
        border-radius: 4px;
        font-size: 0.85rem;
        color: #0F172A;
    }
    .chat-bubble-assistant pre {
        background: rgba(0, 0, 0, 0.4);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 10px;
        padding: 1.2rem;
        overflow-x: auto;
        margin: 1rem 0;
        box-shadow: inset 0 2px 10px rgba(0,0,0,0.5);
    }
    .chat-bubble-assistant pre code {
        background: transparent;
        border: none;
        padding: 0;
        color: #a3a3c2;
        font-size: 0.9rem;
    }

    /* ─── Meta del mensaje ────────────────────────────────────────────── */
    .message-meta {
        font-size: 0.72rem;
        color: var(--text-secondary);
        margin-bottom: 0.25rem;
        padding-left: 0.25rem;
    }
    .badge-provider {
        display: inline-block;
        padding: 0.15rem 0.5rem;
        border-radius: 99px;
        font-size: 0.68rem;
        font-weight: 600;
        letter-spacing: 0.03em;
    }
    .badge-gemini    { background: rgba(66,133,244,0.2); color: #4285f4; border: 1px solid rgba(66,133,244,0.3); }
    .badge-deepseek  { background: rgba(0,212,170,0.2); color: #00D4AA; border: 1px solid rgba(0,212,170,0.3); }
    .badge-claude    { background: rgba(255,107,107,0.2); color: #FF6B6B; border: 1px solid rgba(255,107,107,0.3); }
    .badge-cache     { background: rgba(255,179,71,0.2); color: #FFB347; border: 1px solid rgba(255,179,71,0.3); }
    .badge-rag       { background: rgba(155,93,229,0.2); color: #9B5DE5; border: 1px solid rgba(155,93,229,0.3); }
    .badge-oos       { background: rgba(150,150,150,0.2); color: #999; border: 1px solid rgba(150,150,150,0.3); }

    /* ─── Cards del sidebar (Glass) ───────────────────────────────────── */
    .sidebar-card {
        background: var(--bg-card);
        backdrop-filter: var(--glass-blur);
        -webkit-backdrop-filter: var(--glass-blur);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        transition: transform 0.2s ease, background 0.3s;
    }
    .sidebar-card:hover {
        transform: scale(1.02);
        background: var(--bg-card-hover);
    }
    .sidebar-card-title {
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.75rem;
    }
    .metric-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.35rem 0;
        border-bottom: 1px solid rgba(255,255,255,0.05);
    }
    .metric-row:last-child { border-bottom: none; }
    .metric-label { color: var(--text-secondary); font-size: 0.82rem; }
    .metric-value { color: var(--text-primary); font-size: 0.88rem; font-weight: 600; }

    /* ─── Panel de cambio DAX ─────────────────────────────────────────── */
    .dax-proposal-box {
        background: linear-gradient(135deg, rgba(20, 20, 30, 0.8), rgba(30, 30, 45, 0.8));
        backdrop-filter: var(--glass-blur);
        border: 1px solid var(--border);
        border-left: 4px solid var(--primary);
        border-radius: 10px;
        padding: 1.2rem 1.5rem;
        margin-top: 1rem;
        box-shadow: 0 8px 25px rgba(0,0,0,0.3);
    }
    .dax-proposal-title {
        font-size: 0.85rem;
        font-weight: 700;
        color: var(--primary-light);
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.75rem;
    }

    /* ─── Botones de confirmación ─────────────────────────────────────── */
    .stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        color: var(--text-primary) !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        background: rgba(255,255,255,0.1) !important;
        border-color: var(--primary) !important;
        box-shadow: 0 6px 20px rgba(138,43,226,0.3) !important;
    }
    .stButton > button[data-testid="baseButton-primary"] {
        background: linear-gradient(135deg, var(--primary), var(--secondary)) !important;
        border: none !important;
        color: white !important;
    }
    .stButton > button[data-testid="baseButton-primary"]:hover {
        box-shadow: 0 8px 25px rgba(138,43,226,0.5) !important;
    }

    /* ─── Input de chat ───────────────────────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: rgba(10, 10, 15, 0.6) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        color: var(--text-primary) !important;
        border-radius: 14px !important;
        font-size: 1rem !important;
        padding: 0.8rem 1rem !important;
        transition: all 0.3s ease !important;
    }
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--primary) !important;
        box-shadow: 0 0 0 3px rgba(138, 43, 226, 0.25) !important;
    }

    /* ─── Sidebar estilo ──────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: rgba(10, 10, 15, 0.4) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border-right: 1px solid rgba(255,255,255,0.05) !important;
    }

    /* ─── Scrollbar personalizada ─────────────────────────────────────── */
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.15); border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.3); }

    /* ─── Alertas y notificaciones ────────────────────────────────────── */
    .stSuccess, .stError, .stWarning, .stInfo { border-radius: 10px !important; }

    /* ─── Ocultar elementos Streamlit ─────────────────────────────────── */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header { visibility: hidden; }

    /* ─── Indicador de estado de conexión ────────────────────────────── */
    .connection-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.7rem;
        border-radius: 99px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .conn-nivel-a { background: rgba(0,212,170,0.15); color: #00D4AA; border: 1px solid rgba(0,212,170,0.3); }
    .conn-nivel-c { background: rgba(255,179,71,0.15); color: #FFB347; border: 1px solid rgba(255,179,71,0.3); }
    .conn-none    { background: rgba(255,107,107,0.15); color: #FF6B6B; border: 1px solid rgba(255,107,107,0.3); }
    
    /* ─── Progress bar de cuota ───────────────────────────────────────── */
    .quota-bar-container { margin: 0.4rem 0; }
    .quota-bar {
        height: 6px;
        background: rgba(255,255,255,0.08);
        border-radius: 99px;
        overflow: hidden;
        margin-top: 0.2rem;
    }
    .quota-bar-fill {
        height: 100%;
        border-radius: 99px;
        transition: width 0.5s ease;
    }
    .quota-ok   { background: linear-gradient(90deg, #00D4AA, #6C63FF); }
    .quota-warn { background: linear-gradient(90deg, #FFB347, #FF8C00); }
    .quota-low  { background: linear-gradient(90deg, #FF6B6B, #FF4444); }

    /* ─── Animación de escritura ──────────────────────────────────────── */
    @keyframes blink { 0%,100% { opacity: 1; } 50% { opacity: 0; } }
    .typing-indicator span {
        display: inline-block;
        width: 6px; height: 6px;
        background: #6C63FF;
        border-radius: 50%;
        margin: 0 2px;
        animation: blink 1.2s infinite;
    }
    .typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
    .typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
    </style>
    """, unsafe_allow_html=True)


# ── Cargar configuración ───────────────────────────────────────────────────────
@st.cache_resource
def load_settings():
    """Carga settings.yaml y variables de entorno."""
    from dotenv import load_dotenv
    load_dotenv()
    settings_path = PROJECT_ROOT / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


# ── Inicializar Orquestador ────────────────────────────────────────────────────
@st.cache_resource
def get_orchestrator():
    """Inicializa el Orquestador (singleton por sesión de Streamlit)."""
    try:
        settings = load_settings()
        db_path = PROJECT_ROOT / settings.get("database", {}).get("path", "data/pbi_copiloto.db")
        db_path.parent.mkdir(parents=True, exist_ok=True)

        from core.orchestrator import Orchestrator
        orch = Orchestrator(settings=settings, db_path=str(db_path))
        return orch, None
    except Exception as e:
        return None, str(e)


# ── Estado de sesión ───────────────────────────────────────────────────────────
def init_session_state():
    defaults = {
        "messages": [],           # [{role, content, meta}]
        "session_id": None,
        "pbi_connection": None,   # 'nivel_a' | 'nivel_c' | None
        "loaded_files": [],
        "schema_context": "",
        "pending_dax": None,      # DAX propuesto esperando confirmación
        "current_change_id": None,
        "show_history": False,
        "language": "es",
        "show_config": False,
        "active_data_path": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# ── Obtener badge del proveedor ────────────────────────────────────────────────
def provider_badge(provider: str, from_cache: bool = False) -> str:
    if from_cache:
        return '<span class="badge-provider badge-cache">⚡ Caché</span>'
    badges = {
        "gemini":   '<span class="badge-provider badge-gemini">✦ Gemini</span>',
        "deepseek": '<span class="badge-provider badge-deepseek">◈ DeepSeek</span>',
        "claude":   '<span class="badge-provider badge-claude">◆ Claude</span>',
        "openai":   '<span class="badge-provider badge-oos">⬡ OpenAI</span>',
        "rag":      '<span class="badge-provider badge-rag">📚 RAG</span>',
        "out_of_scope": '<span class="badge-provider badge-oos">⊖ Fuera de alcance</span>',
    }
    return badges.get(provider, f'<span class="badge-provider badge-oos">{provider}</span>')


# ── Renderizar burbujas de chat ────────────────────────────────────────────────
def render_messages():
    for idx, msg in enumerate(st.session_state.messages):
        role = msg["role"]
        content = msg["content"]
        meta = msg.get("meta", {})

        if role == "user":
            st.markdown(
                f'<div class="message-meta" style="text-align:right;">Tú · {meta.get("time","")}</div>'
                f'<div class="chat-bubble-user">{content}</div>',
                unsafe_allow_html=True
            )
        else:
            badge = provider_badge(
                meta.get("provider", ""),
                from_cache=meta.get("from_cache", False)
            )
            st.markdown(
                f'<div class="message-meta">{badge} · {meta.get("time","")}'
                f' · {meta.get("tokens", 0)} tokens</div>',
                unsafe_allow_html=True
            )
            st.markdown(
                f'<div class="chat-bubble-assistant">{content}</div>',
                unsafe_allow_html=True
            )

            # Si hay DAX propuesto pendiente de confirmación
            if meta.get("has_dax") and st.session_state.pending_dax:
                render_dax_proposal(idx)
                
            # Si hay cambio estructural pendiente de confirmación
            if meta.get("has_structural") and getattr(st.session_state, "pending_structural_action", None):
                render_structural_action(idx)


# ── Renderizar propuesta DAX ───────────────────────────────────────────────────
def render_dax_proposal(idx: int = 0):
    dax = st.session_state.pending_dax
    if not dax:
        return

    st.markdown(
        f'<div class="dax-proposal-box">'
        f'<div class="dax-proposal-title">📐 Código DAX Propuesto — Pendiente de confirmación</div>'
        f'<pre><code>{dax.get("code","")}</code></pre>'
        f'</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        if st.button("✅ Aplicar", key=f"btn_apply_dax_{idx}", type="primary", use_container_width=True):
            apply_dax_change(dax)
    with col2:
        if st.button("❌ Rechazar", key=f"btn_reject_dax_{idx}", use_container_width=True):
            if "change_id" in dax:
                update_dax_status(dax["change_id"], "rechazado")
            st.session_state.pending_dax = None
            append_message("assistant", "❌ Cambio descartado. El código DAX no se aplicó al modelo.", {})
            st.rerun()


# ── Aplicar cambio DAX ─────────────────────────────────────────────────────────
def apply_dax_change(dax: dict):
    """Intenta aplicar el DAX via Nivel A, cae a Nivel C si no está disponible."""
    try:
        from connectors.pbi_connector import get_best_connector
        settings = load_settings()
        result = get_best_connector(settings)

        if result.success:
            apply_result = result.connector.apply_dax(
                dax_code=dax["code"],
                change_type=dax.get("type", "medida"),
                name=dax.get("name", "MedidaGenerada")
            )
            level = apply_result.get("applied_via", "nivel_c")

            if level == "nivel_a":
                msg = (
                    f"✅ **Medida aplicada directamente en Power BI Desktop** (Nivel A)\n\n"
                    f"La medida `{dax.get('name')}` fue creada exitosamente en el modelo."
                )
            else:
                instructions = apply_result.get("instructions", [])
                instructions_text = "\n".join([f"{i+1}. {step}" for i, step in enumerate(instructions)])
                file_path = apply_result.get("file_path", "")
                msg = (
                    f"📋 **Instrucciones para aplicar en Power BI** (Nivel C)\n\n"
                    f"{instructions_text}\n\n"
                    f"💾 El código DAX también fue guardado en: `{file_path}`"
                )
            
            if "change_id" in dax:
                update_dax_status(dax["change_id"], "aplicado", level=level, file_path=apply_result.get("file_path", ""))
                
            append_message("assistant", msg, {"provider": "system"})
        else:
            append_message("assistant", "⚠️ No se pudo conectar a Power BI. Intenta abrir Power BI Desktop primero.", {})

    except Exception as e:
        append_message("assistant", f"❌ Error al aplicar el cambio: {str(e)}", {})
    finally:
        st.session_state.pending_dax = None
        st.rerun()

# ── Renderizar acción estructural ──────────────────────────────────────────────
def render_structural_action(idx: int = 0):
    action = st.session_state.pending_structural_action
    if not action or action.get("action") != "rename_table":
        return

    st.markdown(
        f'<div class="dax-proposal-box" style="border-left: 4px solid var(--warning);">'
        f'<div class="dax-proposal-title" style="color: var(--warning);"><i class="fa-solid fa-triangle-exclamation"></i> Cambio Estructural — Autorización requerida</div>'
        f'<p style="margin-bottom: 0;">Se renombrará la tabla <strong>{action["old_name"]}</strong> a <strong>{action["new_name"]}</strong> en el modelo de Power BI.</p>'
        f'</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns([1, 1, 3])
    with col1:
        if st.button("Autorizar", key=f"btn_apply_struct_{idx}", type="primary", use_container_width=True):
            apply_structural_action(action)
    with col2:
        if st.button("❌ Rechazar", key=f"btn_reject_struct_{idx}", use_container_width=True):
            st.session_state.pending_structural_action = None
            append_message("assistant", "❌ Acción descartada. No se modificó el esquema.", {"provider": "system"})
            st.rerun()

def apply_structural_action(action: dict):
    try:
        from connectors.pbi_connector import get_best_connector
        settings = load_settings()
        result = get_best_connector(settings)

        if result.success and result.connector.__class__.__name__ == "PBILevelAConnector":
            if "renames" in action:
                successes = []
                errors = []
                for rename in action["renames"]:
                    apply_result = result.connector.rename_table(
                        old_name=rename["old_name"],
                        new_name=rename["new_name"]
                    )
                    if apply_result.get("success"):
                        successes.append(f"✅ {rename['old_name']} -> {rename['new_name']}")
                    else:
                        errors.append(f"❌ {rename['old_name']}: {apply_result['message']}")
                
                msg_parts = []
                if successes:
                    msg_parts.append("**Tablas Renombradas (Nivel A)**\n" + "\n".join(successes))
                if errors:
                    msg_parts.append("**Errores al renombrar**\n" + "\n".join(errors))
                
                msg = "\n\n".join(msg_parts)
            else:
                apply_result = result.connector.rename_table(
                    old_name=action["old_name"],
                    new_name=action["new_name"]
                )
                
                if apply_result.get("success"):
                    msg = f'✅ **Tabla Renombrada** (Nivel A)\n\n{apply_result["message"]}'
                else:
                    msg = f'❌ **Error al renombrar**\n\n{apply_result["message"]}'
                
            append_message("assistant", msg, {"provider": "system"})
            # Forzar actualización de esquema
            st.session_state.schema_context = "" 
        else:
            append_message("assistant", "⚠️ No se pudo conectar a Power BI en vivo para realizar este cambio. Verifica que estás en Nivel A.", {"provider": "system"})

    except Exception as e:
        append_message("assistant", f"❌ Error al aplicar el cambio: {str(e)}", {"provider": "system"})
    finally:
        st.session_state.pending_structural_action = None
        st.rerun()

def update_dax_status(change_id: int, status: str, level: str = None, file_path: str = None):
    settings = load_settings()
    db_path = str(PROJECT_ROOT / settings.get("database", {}).get("path", "data/pbi_copiloto.db"))
    import sqlite3
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            # file_path no está en CambioModelo nativamente, se omite por ahora, solo actualizamos estado y nivel
            cursor.execute("UPDATE cambios_modelo SET estado = ?, nivel_aplicacion = ? WHERE id = ?", (status, level, change_id))
            conn.commit()
    except Exception as e:
        pass


# ── Agregar mensaje al historial ───────────────────────────────────────────────
def append_message(role: str, content: str, meta: dict):
    meta["time"] = datetime.now().strftime("%H:%M")
    st.session_state.messages.append({"role": role, "content": content, "meta": meta})


# ── Sidebar: Panel de consumo ──────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        # Logo
        st.markdown("""
        <div style="text-align:center; padding: 1rem 0 1.5rem;">
            <div style="font-size:2.5rem;">📊</div>
            <div style="font-size:1.1rem; font-weight:700; color:#E8E8F0;">PBI-Copiloto</div>
            <div style="font-size:0.75rem; color:#9999BB;">Agente IA para Power BI</div>
        </div>
        """, unsafe_allow_html=True)

        # Estado de conexión Power BI
        conn = st.session_state.pbi_connection
        if conn == "nivel_a":
            badge_html = '<span class="connection-badge conn-nivel-a">🟢 Power BI (Nivel A)</span>'
        elif conn == "nivel_c":
            badge_html = '<span class="connection-badge conn-nivel-c">🟡 Modo Asistido (Nivel C)</span>'
        else:
            badge_html = '<span class="connection-badge conn-none">⚫ Sin dataset cargado</span>'

        st.markdown(f'<div style="text-align:center; margin-bottom:1rem;">{badge_html}</div>', unsafe_allow_html=True)

        # Cargar dataset
        st.markdown('<h3><i class="fa-solid fa-folder-open" style="color: var(--primary);"></i> Dataset</h3>', unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "Sube Excel o CSV",
            type=["xlsx", "xls", "csv"],
            accept_multiple_files=False, # Limit to single active file for simplicity
            help="Sube tus archivos de datos para análisis",
            label_visibility="collapsed"
        )

        if uploaded:
            if uploaded.name not in st.session_state.loaded_files:
                st.session_state.loaded_files.append(uploaded.name)
            
            # Persistir archivo
            uploads_dir = PROJECT_ROOT / "data" / "uploads"
            uploads_dir.mkdir(parents=True, exist_ok=True)
            file_path = uploads_dir / uploaded.name
            with open(file_path, "wb") as f:
                f.write(uploaded.getbuffer())
                
            st.session_state.active_data_path = str(file_path)
            st.session_state.pbi_connection = "nivel_c"
            
            # Obtener schema del archivo
            _update_schema_context()

        # Usar dataset de muestra
        if st.button("Usar dataset de muestra", icon=":material/casino:", use_container_width=True):
            sample_dir = PROJECT_ROOT / "data" / "sample"
            sample_file = sample_dir / "ventas.csv"
            if sample_file.exists():
                st.session_state.loaded_files = [sample_file.name]
                st.session_state.active_data_path = str(sample_file)
                st.session_state.pbi_connection = "nivel_c"
                _update_schema_context()
                st.success(f"Dataset de muestra cargado")
            else:
                st.warning("Genera el dataset primero: `python data/generate_sample.py`")

        # Botón conexión directa Power BI Desktop
        st.markdown('<h3><i class="fa-solid fa-chart-simple" style="color: var(--primary);"></i> Power BI Desktop</h3>', unsafe_allow_html=True)
        if st.button("Conectar a Power BI en vivo", icon=":material/bolt:", use_container_width=True):
            with st.spinner("Buscando Power BI Desktop abierto..."):
                try:
                    import psutil
                    port = None
                    for proc in psutil.process_iter(['name']):
                        if proc.info['name'] and 'msmdsrv' in proc.info['name'].lower():
                            for c in proc.connections(kind='inet'):
                                if c.status == 'LISTEN':
                                    port = c.laddr.port
                                    break
                    if port:
                        import sys
                        bin_path = str(PROJECT_ROOT / "bin")
                        if bin_path not in sys.path:
                            sys.path.insert(0, bin_path)
                        import clr
                        clr.AddReference('Microsoft.AnalysisServices.Tabular')
                        from Microsoft.AnalysisServices.Tabular import Server
                        server = Server()
                        server.Connect(f"localhost:{port}")
                        db = server.Databases[0]
                        tables = [t.Name for t in db.Model.Tables]
                        st.session_state.pbi_connection = "nivel_a"
                        st.session_state['pbi_live_port'] = port
                        st.session_state['pbi_live_tables'] = tables
                        # Construir schema_context desde el modelo vivo
                        schema_lines = [f"Modelo Power BI en vivo (puerto {port}):"]
                        for t in db.Model.Tables:
                            cols = [c.Name for c in t.Columns if c.Name != "RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61"]
                            schema_lines.append(f"Tabla: {t.Name}")
                            for col_name in cols:
                                schema_lines.append(f"  - {col_name}")
                            schema_lines.append("")
                        st.session_state.schema_context = "\n".join(schema_lines)
                        st.success(f"✅ Conectado! Tablas: {', '.join(tables)}")
                        st.rerun()
                    else:
                        st.error("❌ Power BI Desktop no está abierto o no tiene un archivo con datos cargado. Abre un .pbix con tablas y vuelve a intentar.")
                except Exception as e:
                    st.error(f"❌ Error al conectar: {str(e)}")

        if st.session_state.loaded_files:
            st.markdown(
                f'<div class="sidebar-card"><div class="sidebar-card-title"><i class="fa-solid fa-file"></i> Archivos cargados</div>'
                + "".join([f'<div class="metric-row"><span class="metric-label">{f}</span></div>' for f in st.session_state.loaded_files])
                + '</div>',
                unsafe_allow_html=True
            )

        # Panel de consumo LLM
        orch, err = get_orchestrator()
        if orch and not err:
            try:
                usage = orch.get_usage_dashboard()
                st.markdown("### 📈 Consumo de LLM")
                render_usage_panel(usage)
            except Exception:
                pass

        st.divider()

        # Configuración rápida
        st.markdown('<h3><i class="fa-solid fa-gear" style="color: var(--primary);"></i> Configuración</h3>', unsafe_allow_html=True)
        if st.button("Nueva conversación", icon=":material/refresh:", use_container_width=True):
            st.session_state.messages = []
            st.session_state.session_id = None
            st.session_state.pending_dax = None
            st.rerun()

        if st.button("Ver historial de cambios", icon=":material/history:", use_container_width=True):
            st.session_state.show_history = not st.session_state.show_history
            st.session_state.show_config = False
            st.rerun()
            
        if st.button("Configuración de APIs", icon=":material/settings:", use_container_width=True):
            st.session_state.show_config = not st.session_state.show_config
            st.session_state.show_history = False
            st.rerun()

        st.markdown("---")
        st.markdown(
            '<div style="font-size:0.7rem;color:#666;text-align:center;">PBI-Copiloto v0.1.0<br>'
            'Powered by Gemini · DeepSeek · Claude · OpenAI</div>',
            unsafe_allow_html=True
        )


def _update_schema_context():
    """Actualiza el schema_context a partir del active_data_path"""
    from connectors.pbi_connector import get_best_connector
    
    if st.session_state.active_data_path:
        settings = load_settings()
        res = get_best_connector(settings, data_source=st.session_state.active_data_path)
        if res.success and res.connector:
            schema = res.connector.get_schema()
            
            # Formatear el esquema en texto
            schema_lines = []
            for table in schema.get("tables", []):
                schema_lines.append(f"Tabla: {table['name']} ({table['row_count']} filas)")
                for col in table.get("columns", []):
                    schema_lines.append(f"  - {col['name']} ({col['dtype']}) | Muestra: {col['sample_values']} | Nulos: {col['null_count']}")
                schema_lines.append("")
                
            st.session_state.schema_context = "\n".join(schema_lines)
        else:
            st.session_state.schema_context = ""
    else:
        st.session_state.schema_context = ""


# ── Panel de consumo LLM ───────────────────────────────────────────────────────
def render_usage_panel(usage: dict):
    providers = usage if not usage.get("providers") else usage.get("providers", {})
    if not providers:
        st.markdown('<div class="sidebar-card"><div class="metric-label">Sin datos de consumo aún</div></div>', unsafe_allow_html=True)
        return

    for prov, provider_data in providers.items():
        # usage might be nested depending on get_dashboard_data return format
        data = provider_data.get("quota", provider_data) if isinstance(provider_data, dict) else {}
        usage_today = provider_data.get("usage_today", {}) if isinstance(provider_data, dict) else {}
        
        is_disabled = data.get("disabled", False)
        
        if is_disabled:
            st.markdown(f"""
            <div class="sidebar-card">
                <div class="sidebar-card-title" style="color: #666;">{prov.capitalize()} · Deshabilitado</div>
                <div class="metric-row">
                    <span class="metric-label" style="color: #666;">Modo gratuito</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            continue
            
        pct = data.get("percentage_used", 0)
        color_class = "quota-ok" if pct < 60 else ("quota-warn" if pct < 85 else "quota-low")
        
        if data.get("provider_type") == "daily_quota":
            remaining = data.get("remaining_requests", "—")
            requests = usage_today.get("requests", 0)
            type_label = "🔄 Cuota diaria"
        else:
            remaining = f"${data.get('remaining_usd', 0):.2f}"
            requests = usage_today.get("requests", 0)
            type_label = "💳 Crédito"

        st.markdown(f"""
        <div class="sidebar-card">
            <div class="sidebar-card-title">{prov.capitalize()} · {type_label}</div>
            <div class="quota-bar-container">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                    <span class="metric-label">{requests} solicitudes hoy</span>
                    <span class="metric-label">{int(pct)}% usado</span>
                </div>
                <div class="quota-bar">
                    <div class="quota-bar-fill {color_class}" style="width:{min(pct,100)}%"></div>
                </div>
            </div>
            <div class="metric-row">
                <span class="metric-label">Restantes estimados</span>
                <span class="metric-value">{remaining}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ── Panel de historial de cambios ──────────────────────────────────────────────
def undo_dax_change(change_id: int):
    settings = load_settings()
    db_path = str(PROJECT_ROOT / settings.get("database", {}).get("path", "data/pbi_copiloto.db"))
    import sqlite3
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE cambios_modelo SET estado = 'deshecho_pendiente_manual' WHERE id = ?", (change_id,))
            conn.commit()
        st.success("Se marcó como deshecho en el historial. Recuerda eliminar tú mismo la medida/columna en Power BI Desktop.")
        time.sleep(2)
        st.rerun()
    except Exception as e:
        st.error(f"Error al deshacer: {e}")

def render_history_panel():
    st.markdown("---")
    st.markdown("### 📋 Historial de Cambios DAX")
    
    settings = load_settings()
    db_path = str(PROJECT_ROOT / settings.get("database", {}).get("path", "data/pbi_copiloto.db"))
    
    import sqlite3
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, tipo_cambio, nombre, codigo_generado, estado, nivel_aplicacion, fecha
                FROM cambios_modelo 
                WHERE sesion_id = ?
                ORDER BY fecha DESC
                LIMIT 10
            ''', (st.session_state.session_id,))
            rows = cursor.fetchall()
            
            if not rows:
                st.info("No hay cambios DAX registrados en esta sesión.")
            else:
                for idx, row in enumerate(rows):
                    c_id, c_tipo, c_nombre, c_codigo, c_estado, c_nivel, c_fecha = row
                    
                    st.markdown(f"**{c_nombre}** ({c_tipo}) - *{c_fecha}* - Estado: `{c_estado}`")
                    st.code(c_codigo, language="dax")
                    
                    if c_estado == "aplicado":
                        if st.button("↩️ Deshacer", key=f"undo_{c_id}"):
                            undo_dax_change(c_id)
                    st.divider()
                        
    except Exception as e:
        st.error(f"Error cargando historial: {e}")


# ── Generar respuesta del agente ───────────────────────────────────────────────
def generate_response(user_input: str):
    """Procesa el mensaje del usuario y genera una respuesta."""
    orch, err = get_orchestrator()

    if err or not orch:
        append_message(
            "assistant",
            f"⚠️ El Orquestador no pudo iniciarse: `{err}`\n\n"
            "Verifica que tienes el archivo `.env` configurado con `GEMINI_API_KEY`.",
            {"provider": "error"}
        )
        return

    # Iniciar sesión si no existe
    if not st.session_state.session_id:
        try:
            st.session_state.session_id = orch.start_session()
        except Exception:
            st.session_state.session_id = 1  # fallback

    # Verificar si pide data operations sin dataset cargado
    active_path = st.session_state.get("active_data_path")
    pbi_conn = st.session_state.get("pbi_connection")
    data_keywords = ["medida", "columna", "modelo", "datos", "segmenta", "rfm", "tabla", "esquema"]
    is_data_request = any(x in user_input.lower() for x in data_keywords)
    has_data_source = active_path or pbi_conn in ("nivel_a", "nivel_c")
    
    if is_data_request and not has_data_source:
        append_message(
            "assistant",
            "⚠️ No hay un dataset activo. Por favor, sube un archivo, carga el dataset de muestra, o haz clic en **⚡ Conectar a Power BI en vivo** para conectarte a tu modelo abierto.",
            {"provider": "system"}
        )
        return

    # Indicador de escritura
    with st.spinner(""):
        thinking_placeholder = st.empty()
        thinking_placeholder.markdown(
            '<div class="chat-bubble-assistant">'
            '<div class="typing-indicator"><span></span><span></span><span></span></div>'
            '</div>',
            unsafe_allow_html=True
        )
        time.sleep(0.2)  # pequeña pausa para que el UX se sienta natural

        try:
            # Si estamos en Nivel A (Power BI vivo), pasar el puerto como data_source especial
            effective_data_source = active_path
            if not effective_data_source and pbi_conn == "nivel_a":
                port = st.session_state.get('pbi_live_port')
                if port:
                    effective_data_source = f"nivel_a://localhost:{port}"

            result = orch.process_message(
                user_message=user_input,
                session_id=st.session_state.session_id,
                schema_context=st.session_state.schema_context or None,
                data_source=effective_data_source
            )
        except Exception as e:
            thinking_placeholder.empty()
            append_message(
                "assistant",
                f"❌ Error al procesar tu mensaje: `{str(e)}`",
                {"provider": "error", "tokens": 0}
            )
            return

        thinking_placeholder.empty()

    # Detectar si la respuesta incluye DAX
    response_text = result.get("response", "")
    suggested_dax = result.get("suggested_dax")
    # Si hay una acción estructural, guardarla para confirmación
    has_structural = False
    if "structural_action" in result:
        st.session_state.pending_structural_action = result["structural_action"]
        has_structural = True

    # Si hay DAX propuesto, guardarlo para confirmación
    has_dax = False
    if suggested_dax:
        st.session_state.pending_dax = {
            "code": suggested_dax,
            "type": result.get("change_type", "medida"),
            "name": result.get("change_name", "MedidaGenerada"),
            "change_id": result.get("change_id")
        }
        has_dax = True

    # Mapear proveedor
    category = result.get("category", "requires_llm")
    provider_key = result.get("provider", "")
    if result.get("from_cache"):
        provider_key = "cache"
    elif category == "cache_rag":
        provider_key = "rag"
    elif category == "out_of_scope":
        provider_key = "out_of_scope"

    append_message(
        "assistant",
        response_text,
        {
            "provider": provider_key,
            "tokens": result.get("tokens", 0),
            "from_cache": result.get("from_cache", False),
            "has_dax": has_dax,
            "language": result.get("language", "es"),
        }
    )

    # Actualizar estado de conexión si se usó conectore
    if not st.session_state.pbi_connection and st.session_state.loaded_files:
        st.session_state.pbi_connection = "nivel_c"


# ── Pantalla de bienvenida ─────────────────────────────────────────────────────
def render_welcome():
    st.markdown("""
    <div style="text-align:center; padding: 2rem 1rem;">
        <div style="font-size:4rem; margin-bottom:1rem;">🤝</div>
        <h2 style="color:#E8E8F0; font-weight:600; margin-bottom:0.5rem;">
            ¡Hola! Soy PBI-Copiloto
        </h2>
        <p style="color:#9999BB; font-size:1rem; max-width:500px; margin:0 auto 2rem;">
            Tu asistente de IA para análisis de datos en Power BI. Dime qué necesitas y lo haremos juntos.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Sugerencias de inicio rápido
    st.markdown('<p style="text-align:center;color:#9999BB;font-size:0.85rem;">💡 Prueba alguna de estas preguntas:</p>', unsafe_allow_html=True)

    suggestions = {
        "es": [
            ("📊", "Muestra el esquema de mis datos", "schema"),
            ("🎯", "Segmenta mis clientes con el modelo RFM", "rfm"),
            ("🧹", "Analiza la calidad de mis datos", "quality"),
            ("❓", "¿Qué es una medida DAX vs columna calculada?", "learn"),
            ("🏆", "Define el segmento Premium: gastó más de $500 y compró en 30 días", "premium"),
        ]
    }

    cols = st.columns(3)
    for i, (icon, text, key) in enumerate(suggestions["es"]):
        with cols[i % 3]:
            if st.button(f"{icon} {text}", key=f"suggest_{key}", use_container_width=True):
                return text  # retorna el texto para enviarlo como mensaje

    return None


# ── Pantalla de Configuración de APIs ───────────────────────────────────────────
def render_api_config():
    st.markdown("## ⚙️ Configuración de APIs")
    st.markdown("Configura las claves de API y las preferencias de los modelos. Los cambios se aplicarán inmediatamente sin reiniciar la app.")
    
    registry = get_all_providers()
    prefs = load_user_preferences()
    
    # Inicializar cascada en session_state si no existe (orden editable)
    if "config_cascade" not in st.session_state:
        cascade = prefs.get("cascade", [])
        # Rellenar con los proveedores del registro que no tengan entrada todavía
        existing = {c["provider"] for c in cascade}
        for prov_id, info in registry.items():
            if prov_id not in existing:
                cascade.append({
                    "provider": prov_id,
                    "enabled": False,
                    "model": info["default_model"],
                    "credit_limit_usd": 0.0
                })
        st.session_state.config_cascade = cascade
    
    cascade = st.session_state.config_cascade
    
    # Botón de reordenamiento (fuera del loop para no interferir)
    for i in range(len(cascade)):
        prov_id = cascade[i]["provider"]
        col_header = st.columns([6, 1, 1])
        info = registry.get(prov_id, {})
        col_header[0].markdown(f"**{info.get('name', prov_id)}**")
        if col_header[1].button("🔼", key=f"up_{prov_id}", disabled=(i == 0)):
            cascade[i], cascade[i-1] = cascade[i-1], cascade[i]
            st.session_state.config_cascade = cascade
            st.rerun()
        if col_header[2].button("🔽", key=f"down_{prov_id}", disabled=(i == len(cascade)-1)):
            cascade[i], cascade[i+1] = cascade[i+1], cascade[i]
            st.session_state.config_cascade = cascade
            st.rerun()
    
    st.divider()
    
    # Formulario de configuración por proveedor
    new_cascade = []
    for i, config in enumerate(cascade):
        prov_id = config["provider"]
        info = registry.get(prov_id)
        if not info:
            continue
            
        with st.expander(f"{info['name']}", expanded=config.get('enabled', False)):
            col1, col2 = st.columns([3, 1])
            with col1:
                env_var = info["env_var"]
                current_key = os.getenv(env_var, "")
                masked_key = f"{current_key[:4]}...{current_key[-4:]}" if len(current_key) > 8 else ""
                
                api_key_input = st.text_input(
                    f"🔒 API Key ({env_var})",
                    value=masked_key if masked_key else "",
                    type="password",
                    key=f"key_{prov_id}",
                    help=f"Deja este campo sin cambiar para conservar la key actual. Solo escribe aquí si quieres reemplazarla." if masked_key else "Ingresa tu API Key."
                )
                if masked_key:
                    st.caption(f"✅ Key guardada: `{masked_key}`")
                else:
                    st.caption("⚠️ Sin API Key configurada")
                
                model_input = st.text_input(
                    "Modelo",
                    value=config.get("model", info["default_model"]),
                    key=f"model_{prov_id}",
                    help=f"Modelo sugerido: {info['default_model']}"
                )
                
                credit_limit = st.number_input(
                    "Límite de crédito USD (0.0 = gratis/deshabilitado)",
                    value=float(config.get("credit_limit_usd", 0.0)),
                    min_value=0.0,
                    step=1.0,
                    format="%.2f",
                    key=f"limit_{prov_id}"
                )
                
            with col2:
                enabled = st.checkbox(
                    "Habilitado",
                    value=config.get("enabled", False),
                    key=f"enabled_{prov_id}",
                    help="Desmarca para excluir de la cascada activa. La key guardada se conserva."
                )
            
            # Si el usuario escribió algo nuevo (diferente a la máscara), se guarda
            actual_key_to_save = api_key_input if api_key_input and api_key_input != masked_key else None
            
            new_cascade.append({
                "provider": prov_id,
                "enabled": enabled,
                "model": model_input,
                "credit_limit_usd": credit_limit,
                "_new_key": actual_key_to_save
            })
        
    st.divider()
    if st.button("💾 Guardar Cambios", type="primary", key="btn_save_config"):
        env_path = PROJECT_ROOT / ".env"
        saved_count = 0
        
        # Guardar keys en .env (solo si hay una nueva key introducida)
        for config in new_cascade:
            prov_id = config["provider"]
            new_key = config.pop("_new_key", None)
            env_var = registry[prov_id]["env_var"]
            
            if new_key:
                dotenv.set_key(str(env_path), env_var, new_key)
                os.environ[env_var] = new_key  # Aplicar en memoria actual
                saved_count += 1
                
        # Guardar preferencias en JSON (sin tocar settings.yaml)
        prefs["cascade"] = new_cascade
        save_user_preferences(prefs)
        
        # Limpiar estado de cascada local para que recargue desde prefs
        if "config_cascade" in st.session_state:
            del st.session_state["config_cascade"]
        
        # Recargar recursos en caché (reconstruye el orchestrator y el router)
        st.cache_resource.clear()
        
        msg = "✅ Preferencias guardadas."
        if saved_count > 0:
            msg += f" {saved_count} API Key(s) actualizadas en `.env`."
        st.success(msg)
        st.session_state.show_config = False
        st.rerun()

# ── Aplicación principal ───────────────────────────────────────────────────────
def main():
    load_css()
    init_session_state()

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="pbi-header">
        <h1>📊 PBI-Copiloto</h1>
        <p>Agente de IA para análisis de datos en Power BI · Powered by Gemini · DeepSeek · Claude</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar ────────────────────────────────────────────────────────────────
    render_sidebar()

    # ── Área principal ─────────────────────────────────────────────────────────
    chat_container = st.container()

    with chat_container:
        if st.session_state.show_config:
            render_api_config()
        elif not st.session_state.messages:
            # Pantalla de bienvenida con sugerencias
            quick_input = render_welcome()
            if quick_input:
                append_message("user", quick_input, {})
                generate_response(quick_input)
                st.rerun()
        else:
            render_messages()
            if st.session_state.show_history:
                render_history_panel()

    # ── Input del usuario ──────────────────────────────────────────────────────
    if not st.session_state.show_config:
        st.divider()
    
        with st.form(key="chat_form", clear_on_submit=True):
            col_input, col_btn = st.columns([5, 1])
            with col_input:
                user_input = st.text_input(
                    "Escribe tu pregunta o instrucción...",
                    key="user_input",
                    placeholder="Ej: Crea una medida de ventas totales por mes, segmenta mis clientes con RFM...",
                    label_visibility="collapsed"
                )
            with col_btn:
                send_clicked = st.form_submit_button("Enviar ➤", type="primary", use_container_width=True)
        
        if send_clicked and user_input.strip():
            append_message("user", user_input.strip(), {})
            generate_response(user_input.strip())
            st.rerun()

    # ── Footer info ────────────────────────────────────────────────────────────
    orch, err = get_orchestrator()
    if err:
        st.warning(f"⚠️ **Configuración incompleta**: {err}\n\nCrea el archivo `.env` con tu `GEMINI_API_KEY`.")


if __name__ == "__main__":
    main()
