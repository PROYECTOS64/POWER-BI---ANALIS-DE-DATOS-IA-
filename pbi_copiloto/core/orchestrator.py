"""
Módulo orquestador del sistema PBI-Copiloto.
Coordina: clasificación de intención, caché semántico, RAG, router LLM y persistencia.
"""
import logging
import re

import datetime
from pathlib import Path
from typing import Optional

try:
    from core.intent_classifier import IntentClassifier
    from core.semantic_cache import SemanticCache
    from core.usage_counter import UsageCounter
    from core.llm_router import LLMRouter
    from knowledge.retriever import KnowledgeRetriever
    from generators.rfm_engine import RFMEngine
    from generators.recommendation_engine import RecommendationEngine
    from generators.dax_generator import DAXGenerator
except ImportError:
    from pbi_copiloto.core.intent_classifier import IntentClassifier
    from pbi_copiloto.core.semantic_cache import SemanticCache
    from pbi_copiloto.core.usage_counter import UsageCounter
    from pbi_copiloto.core.llm_router import LLMRouter
    from pbi_copiloto.knowledge.retriever import KnowledgeRetriever
    from pbi_copiloto.generators.rfm_engine import RFMEngine
    from pbi_copiloto.generators.recommendation_engine import RecommendationEngine
    from pbi_copiloto.generators.dax_generator import DAXGenerator
    
import pandas as pd
from db.models import get_session, CambioModelo, init_db, SesionChat, Mensaje

logger = logging.getLogger(__name__)


class Orchestrator:
    """Clase principal que coordina el flujo de mensajes."""
    
    def __init__(self, settings: dict, db_path: str):
        """
        Inicializa el orquestador y todos sus subsistemas.
        
        Args:
            settings (dict): Configuración del sistema.
            db_path (str): Ruta base para base de datos.
        """
        self.settings = settings
        self.db_path = db_path
        
        # Inicializar base de datos SQLAlchemy para garantizar que las tablas existan
        init_db(f"sqlite:///{self.db_path}")
        
        # Inicializar subsistemas
        self.intent_classifier = IntentClassifier(settings)
        self.semantic_cache = SemanticCache(settings)
        self.knowledge_retriever = KnowledgeRetriever(settings)
        
        counter_db_path = f"{db_path}_usage.db"
        self.usage_counter = UsageCounter(counter_db_path, settings)
        self.llm_router = LLMRouter(settings, self.usage_counter)
        
        self._init_chat_db()
        
    def _init_chat_db(self):
        """Inicializa la tabla de sesiones y mensajes (ahora delegada al ORM en init_db)."""
        pass # La inicialización real ocurre en el __init__ llamando a init_db()

    def start_session(self, user: str = "usuario") -> int:
        """
        Inicia una nueva sesión de chat usando ORM.
        
        Args:
            user (str): Nombre del usuario.
            
        Returns:
            int: ID de la sesión.
        """
        with get_session(f"sqlite:///{self.db_path}") as session:
            nueva_sesion = SesionChat(usuario=user)
            session.add(nueva_sesion)
            session.commit()
            return nueva_sesion.id

    def _save_message(self, session_id: int, role: str, content: str):
        """Guarda un mensaje en la base de datos usando ORM."""
        with get_session(f"sqlite:///{self.db_path}") as session:
            nuevo_mensaje = Mensaje(sesion_id=session_id, rol=role, texto=content)
            session.add(nuevo_mensaje)
            session.commit()

    def process_message(self, user_message: str, session_id: int = 1, schema_context: str = None, data_source: str = None) -> dict:
        """
        Procesa un mensaje del usuario completo:
        1. Clasifica intención
        2. Genera respuesta (con Caché, RAG o LLM/Motores)
        3. Persiste mensaje y posibles cambios DAX propuestos.
        """
        self._save_message(session_id, "user", user_message)
        
        # 1. Clasificar intención
        intent_info = self.intent_classifier.classify(user_message, self.knowledge_retriever)
        category = intent_info['category']
        language = intent_info['language']
        
        response = None
        provider = "system"
        tokens = 0
        from_cache = False
        suggested_dax = None
        
        # 2. Manejar según categoría
        if category == 'out_of_scope':
            response = "Lo siento, como asistente de Power BI, solo puedo ayudarte con temas relacionados al análisis de datos, DAX y modelo semántico."
        
        elif category == 'cache_rag':
            # Intentar caché semántico
            cache_hit = self.semantic_cache.search(user_message)
            if cache_hit:
                response = cache_hit['response']
                from_cache = True
                provider = "semantic_cache"
            else:
                # Recuperar de KB
                kb_text = self.knowledge_retriever.retrieve_formatted(user_message, language=language)
                system_prompt = f"Eres un experto en Power BI. Usa esta información para responder: {kb_text}"
                try:
                    llm_result = self.llm_router.generate(user_message, system_prompt)
                    response = llm_result['text']
                    provider = llm_result['provider']
                    tokens = llm_result['tokens_in'] + llm_result['tokens_out']
                    self.semantic_cache.store(user_message, response, category)
                except Exception as e:
                    response = f"Error generando respuesta: {str(e)}"
                    
        elif category == 'requires_llm_rfm':
            # Run RFM Engine
            try:
                rfm_engine = RFMEngine(self.settings)
                
                # Usar data_source provisto por UI, caer a sample si es None (solo para testing directo)
                if not data_source:
                    response = "⚠️ No hay ningún dataset cargado. Sube un archivo o usa el dataset de muestra antes de pedir segmentación."
                    provider = "system"
                    from_cache = False
                else:
                    file_path = Path(data_source)
                    if str(data_source).startswith('nivel_a://'):
                        response = "La funcionalidad RFM automática requiere subir un dataset directamente. Para conexiones en vivo, por favor pídelo mediante una instrucción DAX explícita."
                        provider = "system"
                        from_cache = False
                    elif file_path.exists():
                        if file_path.suffix.lower() == '.csv':
                            df = pd.read_csv(file_path)
                        elif file_path.suffix.lower() in ['.xlsx', '.xls']:
                            df = pd.read_excel(file_path)
                        else:
                            df = None
                            
                        if df is not None:
                            # Validación de columnas antes de calcular RFM (P3.1)
                            required_cols = {'id_cliente', 'fecha', 'total'}
                            missing = required_cols - set(df.columns)
                            if missing:
                                response = (
                                    f"⚠️ El archivo **{file_path.name}** no contiene las columnas requeridas para el análisis RFM.\n\n"
                                    f"**Columnas faltantes**: `{', '.join(sorted(missing))}`\n\n"
                                    f"**Columnas detectadas**: `{', '.join(df.columns.tolist())}`\n\n"
                                    "Por favor, asegúrate de que tu archivo tenga columnas llamadas `id_cliente`, `fecha` y `total`."
                                )
                                provider = "system"
                            else:
                                rfm_df = rfm_engine.calculate_rfm_from_dataframe(df)
                                stats = rfm_df['segmento'].value_counts().to_dict() if not rfm_df.empty else {}
                                
                                dax_dict = rfm_engine.generate_rfm_dax(schema_context or "")
                                
                                dax_parts = [
                                    dax_dict.get('recencia_dax', ''),
                                    dax_dict.get('frecuencia_dax', ''),
                                    dax_dict.get('monetario_dax', ''),
                                    dax_dict.get('r_score_dax', ''),
                                    dax_dict.get('f_score_dax', ''),
                                    dax_dict.get('m_score_dax', ''),
                                    dax_dict.get('segmento_premium_dax') or dax_dict.get('segmentos_rfm_dax', '')
                                ]
                                suggested_dax = "\n\n// ---\n\n".join([p for p in dax_parts if p])
                                
                                response = f"He calculado la segmentación RFM en base a tus datos ({file_path.name}). \n\nDistribución de segmentos: {stats}\n\nAquí tienes el código DAX propuesto para clasificar los clientes en tu modelo."
                                provider = "system"
                                from_cache = False
                        else:
                            response = f"Formato de archivo no soportado para RFM: {file_path.name}"
                    else:
                        response = f"No se encontró el dataset en la ruta: {file_path}"
            except Exception as e:
                response = f"Error ejecutando segmentación RFM: {str(e)}"
                
        elif category == 'requires_llm_recommendation':
            try:
                if not data_source:
                    response = "⚠️ No hay ningún dataset cargado. Sube un archivo o usa el dataset de muestra antes de pedir recomendaciones."
                    provider = "system"
                    from_cache = False
                else:
                    if str(data_source).startswith('nivel_a://'):
                        segments = ["General"]
                        response_intro = "He detectado una conexión en vivo a Power BI (Nivel A). Como no puedo leer los datos directamente, te ofrezco recomendaciones generales."
                    else:
                        file_path = Path(data_source)
                        df = pd.read_csv(file_path) if file_path.suffix.lower() == '.csv' else pd.read_excel(file_path)
                        
                        # Calcular segmentos reales
                        rfm_engine = RFMEngine(self.settings)
                        rfm_df = rfm_engine.calculate_rfm_from_dataframe(df)
                        segments = list(rfm_df['segmento'].unique()) if not rfm_df.empty else ["General"]
                        response_intro = f"He analizado tus datos activos y detecté los segmentos: **{', '.join(segments)}**."
                    
                    # Generar recomendaciones dinámicas
                    rec_engine = RecommendationEngine(self.settings)
                    dax_code = rec_engine.generate_recommendation_rules_dax(segments)
                    
                    response = f"{response_intro}\n\nAquí tienes el código DAX propuesto con reglas de recomendación para tu modelo:\n\n```dax\n{dax_code}\n```"
                    provider = "system"
                    from_cache = False
                    suggested_dax = dax_code
            except Exception as e:
                response = f"Error generando recomendaciones: {str(e)}"
                
        elif category in ('requires_llm', 'requires_llm_dax', 'requires_llm_professor', 'requires_llm_rename'):
            # Recuperar fragmentos KB si es posible
            kb_text = self.knowledge_retriever.retrieve_formatted(user_message, language=language) if self.knowledge_retriever.is_ready() else ""
            
            if category == 'requires_llm_professor':
                # Cargar prompt de Modo Profesor desde archivo (P3.2)
                try:
                    prompts_dir = Path(self.settings.get('paths', {}).get('prompts', 'config/prompts'))
                    professor_prompt_path = Path(__file__).parent.parent / prompts_dir / 'professor_mode.txt'
                    kb_text_for_template = kb_text if kb_text else "No se encontró información relevante en la base de conocimientos."
                    system_prompt = professor_prompt_path.read_text(encoding='utf-8')
                    system_prompt = system_prompt.replace('{language}', language)
                    system_prompt = system_prompt.replace('{kb_fragments}', kb_text_for_template)
                    system_prompt = system_prompt.replace('{user_question}', user_message)
                except Exception:
                    system_prompt = f"Eres un profesor experto en Power BI y análisis de datos. Explica de forma clara y didáctica. Escribe en {language}."
            elif category == 'requires_llm_dax':
                dax_gen = DAXGenerator(self.settings)
                # En build_dax_prompt el requerimiento de usuario, schema y kb ya van incluidos
                system_prompt = dax_gen.build_dax_prompt(user_message, schema_context or "", kb_text, language)
            elif category == 'requires_llm_rename':
                system_prompt = f"""
                Eres un experto en Power BI. El usuario quiere renombrar una tabla.
                El esquema actual es:
                {schema_context}
                
                Analiza el requerimiento del usuario y responde estrictamente con un arreglo JSON (lista de diccionarios) con esta estructura (sin backticks ni formato markdown, solo el JSON):
                [
                    {{"old_name": "nombre exacto de la tabla en el esquema", "new_name": "nuevo nombre solicitado"}}
                ]
                
                Si el usuario quiere renombrar varias tablas, incluye varios objetos en el arreglo.
                Si no puedes determinar el nombre original o nuevo, devuelve: [{{"error": "mensaje explicativo"}}]
                """
            else:
                system_prompt = (
                    f"Eres PBI-Copiloto, un asistente experto de Inteligencia Artificial integrado directamente "
                    f"en Power BI mediante Nivel A (Analysis Services TOM). Escribe en {language}.\n"
                    f"IMPORTANTE: TIENES CAPACIDAD de alterar el modelo de Power BI del usuario. "
                    f"NO DIGAS que no tienes acceso a la interfaz o que no puedes modificar el modelo. "
                    f"Si el usuario te pide crear una medida DAX, columnas calculadas o renombrar tablas, "
                    f"DÍ que puedes hacerlo y entrégale el código DAX o confirma la acción para que la aplicación (que interceptará tu respuesta) lo aplique automáticamente tras la autorización del usuario."
                )
                if kb_text:
                    system_prompt += f"\nContexto base de conocimiento:\n{kb_text}"
                if schema_context:
                    system_prompt += f"\nContexto de esquema:\n{schema_context}"
                
            try:
                llm_result = self.llm_router.generate(user_message, system_prompt)
                response = llm_result['text']
                provider = llm_result['provider']
                tokens = llm_result['tokens_in'] + llm_result['tokens_out']
                
                # Use DAXGenerator
                structural_action = None
                if category == 'requires_llm_rename':
                    try:
                        import json
                        match = re.search(r'(\[.*\])', response, re.DOTALL)
                        json_str = match.group(1) if match else response
                        action_data = json.loads(json_str)
                        if isinstance(action_data, dict): # Fallback si el LLM devuleve un solo objeto
                            action_data = [action_data]
                            
                        if action_data and "error" not in action_data[0] and "old_name" in action_data[0]:
                            renames_text = []
                            renames_list = []
                            for item in action_data:
                                if "old_name" in item and "new_name" in item:
                                    renames_text.append(f"{item['old_name']} → {item['new_name']}")
                                    renames_list.append({"old_name": item["old_name"], "new_name": item["new_name"]})
                            
                            structural_action = {
                                "action": "rename_table",
                                "renames": renames_list
                            }
                            response = f"He preparado la instrucción para renombrar las tablas:\n" + "\n".join([f"- **{t}**" for t in renames_text]) + "\n\nPor favor, autoriza el cambio usando el botón de abajo."
                        else:
                            response = f"No pude interpretar qué tabla renombrar: {action_data[0].get('error', 'Faltan datos en la respuesta')}"
                    except Exception as e:
                        response = f"Error interpretando la petición de renombrado: {e}"
                elif category == 'requires_llm_dax':
                    dax_gen = DAXGenerator(self.settings)
                    suggested_dax = dax_gen.extract_dax_from_response(response)
                else:
                    # Generic extraction fallback
                    dax_match = re.search(r'```(?:dax|DAX)?\s*([\s\S]+?)```', response)
                    if dax_match:
                        suggested_dax = dax_match.group(1).strip()
                    
                self.semantic_cache.store(user_message, response, category)

            except Exception as e:
                response = f"Error generando respuesta mediante LLM: {str(e)}"
                
        self._save_message(session_id, "assistant", response)
        
        # Guardar la propuesta DAX si existe
        if suggested_dax:
            try:
                with get_session(f"sqlite:///{self.db_path}") as session:
                    nuevo_cambio = CambioModelo(
                        sesion_id=session_id,
                        tipo_cambio="medida", # O derivar del generador
                        nombre="MedidaGenerada", 
                        codigo_generado=suggested_dax,
                        estado="propuesto"
                    )
                    session.add(nuevo_cambio)
                    session.flush() # Ensure it gets an ID
                    change_id = nuevo_cambio.id
            except Exception as e:
                logger.error(f"Error guardando CambioModelo: {e}")
                change_id = None
        else:
            change_id = None
            
        result = {
            "response": response,
            "provider": provider,
            "category": category,
            "tokens": tokens,
            "from_cache": from_cache,
            "language": language
        }
        
        if suggested_dax:
            result["suggested_dax"] = suggested_dax
            result["change_id"] = change_id
            
        if 'structural_action' in locals() and structural_action:
            result["structural_action"] = structural_action
            
        return result
    def get_usage_dashboard(self) -> dict:
        """Obtiene datos del panel de uso."""
        return self.usage_counter.get_dashboard_data()
