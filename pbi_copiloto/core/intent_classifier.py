"""
Módulo para clasificar la intención del usuario.
"""
import logging
from langdetect import detect

logger = logging.getLogger(__name__)

class IntentClassifier:
    """Clase para clasificar la intención y detectar el idioma de los mensajes."""
    
    def __init__(self, settings: dict):
        """
        Inicializa el clasificador.
        
        Args:
            settings (dict): Configuración del sistema.
        """
        self.settings = settings
        self.intent_settings = settings.get('intent', {})
        self.out_of_scope_keywords = self.intent_settings.get('out_of_scope_keywords', {'es': ['clima', 'deportes', 'receta', 'política']})
        self.rag_confidence_threshold = self.intent_settings.get('rag_confidence_threshold', 0.8)
        
    def detect_language(self, text: str) -> str:
        """
        Detecta el idioma del texto.
        
        Args:
            text (str): Texto a analizar.
            
        Returns:
            str: 'es' o 'en'.
        """
        try:
            lang = detect(text)
            if lang in ['es', 'en']:
                return lang
            return 'es'
        except Exception as e:
            logger.debug(f"Error detectando idioma: {str(e)}")
            return 'es'
            
    def classify(self, message: str, retriever=None) -> dict:
        """
        Clasifica la intención del mensaje.
        
        Args:
            message (str): Mensaje del usuario.
            retriever (KnowledgeRetriever, optional): Recuperador de conocimiento.
            
        Returns:
            dict: Resultados de la clasificación.
        """
        language = self.detect_language(message)
        msg_lower = message.lower()
        
        # 1. Verificar fuera de alcance
        keywords = self.out_of_scope_keywords.get(language, self.out_of_scope_keywords.get('es', []))
        for keyword in keywords:
            if keyword.lower() in msg_lower:
                return {
                    'category': 'out_of_scope',
                    'language': language,
                    'confidence': 1.0,
                    'reason': f"Contiene palabra clave fuera de alcance: {keyword}"
                }
                
        # 2. Verificar RAG Cache
        if retriever and retriever.is_ready():
            fragments = retriever.retrieve(message, top_k=1)
            if fragments and fragments[0]['similarity'] >= self.rag_confidence_threshold:
                return {
                    'category': 'cache_rag',
                    'language': language,
                    'confidence': fragments[0]['similarity'],
                    'reason': "Alta similitud con base de conocimientos."
                }
                
        # 3. Requiere LLM
        # Sub-clasificación de intenciones específicas
        if any(kw in msg_lower for kw in ['rfm', 'segmenta', 'premium']):
            return {
                'category': 'requires_llm_rfm',
                'language': language,
                'confidence': 1.0,
                'reason': "Petición de segmentación RFM detectada."
            }
            
        if any(kw in msg_lower for kw in ['recomendación', 'recomendacion', 'regla']):
            return {
                'category': 'requires_llm_recommendation',
                'language': language,
                'confidence': 1.0,
                'reason': "Petición de reglas de recomendación detectada."
            }
            
        if any(kw in msg_lower for kw in ['medida', 'columna', 'dax']):
            return {
                'category': 'requires_llm_dax',
                'language': language,
                'confidence': 1.0,
                'reason': "Petición explícita de código DAX detectada."
            }
            
        if any(kw in msg_lower for kw in ['explícame', 'explicame', 'enséñame', 'ensename', 'cómo funciona', 'como funciona', 'qué es', 'que es', 'modo profesor', 'aprende']):
            return {
                'category': 'requires_llm_professor',
                'language': language,
                'confidence': 1.0,
                'reason': "Petición de explicación didáctica detectada (Modo Profesor)."
            }
            
        if any(kw in msg_lower for kw in ['renombra', 'renombrar', 'cambiar nombre', 'cambia nombre', 'cambia el nombre']):
            return {
                'category': 'requires_llm_rename',
                'language': language,
                'confidence': 1.0,
                'reason': "Petición de cambio estructural (renombrar tabla) detectada."
            }

        return {
            'category': 'requires_llm',
            'language': language,
            'confidence': 1.0,
            'reason': "No es out_of_scope ni hay alta confianza en RAG directo."
        }
