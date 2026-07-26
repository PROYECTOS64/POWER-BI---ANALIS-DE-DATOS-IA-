"""
Módulo para recuperar información de la base de conocimientos.
"""
import logging
from typing import List
import chromadb

logger = logging.getLogger(__name__)

class KnowledgeRetriever:
    """Clase para recuperar fragmentos de información de ChromaDB."""
    
    def __init__(self, settings: dict):
        """
        Inicializa el recuperador.
        
        Args:
            settings (dict): Configuración del sistema.
        """
        self.settings = settings
        self.persist_directory = settings.get('paths', {}).get('chroma_db', './data/chroma_db')
        self.similarity_threshold = settings.get('knowledge', {}).get('similarity_threshold', 0.5)
        
        # Conectar a la misma colección
        self.chroma_client = chromadb.PersistentClient(path=self.persist_directory)
        self.collection_name = settings.get('knowledge', {}).get('collection_name', 'pbi_knowledge')
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Inicializar modelo
        model_name = settings.get('knowledge', {}).get('embedding_model', 'paraphrase-multilingual-MiniLM-L12-v2')
        try:
            from sentence_transformers import SentenceTransformer
            self.embedding_model = SentenceTransformer(model_name)
        except Exception as e:
            logger.warning(f"No se pudo cargar SentenceTransformer ({e}). RAG desactivado.")
            self.embedding_model = None
        
    def retrieve(self, query: str, top_k: int = None, language: str = 'es') -> List[dict]:
        """
        Recupera fragmentos relevantes para una consulta.
        
        Args:
            query (str): Consulta del usuario.
            top_k (int, optional): Número de resultados a devolver.
            language (str, optional): Idioma preferido.
            
        Returns:
            List[dict]: Lista de fragmentos encontrados.
        """
        if top_k is None:
            top_k = self.settings.get('knowledge', {}).get('top_k_fragments', 3)
            
        if not self.is_ready():
            return []
            
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        try:
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=top_k,
                include=["documents", "metadatas", "distances"]
            )
            
            fragments = []
            if results and results.get("documents") and len(results["documents"]) > 0:
                for i in range(len(results["documents"][0])):
                    # ChromaDB distances (L2 o similar). Convertir a similarity (simplificado)
                    distance = results["distances"][0][i] if results.get("distances") else 1.0
                    similarity = 1.0 - distance
                    
                    if similarity >= self.similarity_threshold:
                        fragments.append({
                            "text": results["documents"][0][i],
                            "source": results["metadatas"][0][i].get("source", "unknown") if results.get("metadatas") else "unknown",
                            "similarity": similarity,
                            "fragment_id": results["ids"][0][i] if results.get("ids") else f"res_{i}"
                        })
            
            # Ordenar por similitud
            fragments.sort(key=lambda x: x["similarity"], reverse=True)
            return fragments
            
        except Exception as e:
            logger.error(f"Error al recuperar información: {str(e)}")
            return []
            
    def retrieve_formatted(self, query: str, top_k: int = None, language: str = 'es') -> str:
        """
        Recupera fragmentos y los formatea como texto.
        
        Args:
            query (str): Consulta.
            top_k (int, optional): Número de resultados.
            language (str, optional): Idioma.
            
        Returns:
            str: Texto formateado con los fragmentos.
        """
        fragments = self.retrieve(query, top_k, language)
        if not fragments:
            return "No se encontró información relevante en la base de conocimientos."
            
        formatted_text = "Información de contexto recuperada:\n\n"
        for i, frag in enumerate(fragments):
            formatted_text += f"--- Fragmento {i+1} (Fuente: {frag['source']}) ---\n"
            formatted_text += f"{frag['text']}\n\n"
            
        return formatted_text
        
    def is_ready(self) -> bool:
        """
        Verifica si la colección tiene datos y el modelo está disponible.
        
        Returns:
            bool: True si hay al menos un fragmento y el modelo está listo.
        """
        try:
            return self.embedding_model is not None and self.collection.count() > 0
        except Exception:
            return False
