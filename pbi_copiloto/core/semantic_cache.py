"""
Módulo para caché semántica de respuestas.
"""
import logging
from typing import Optional
import chromadb

logger = logging.getLogger(__name__)

class SemanticCache:
    """Caché semántica para reutilizar respuestas previas."""
    
    def __init__(self, settings: dict):
        """
        Inicializa la caché.
        
        Args:
            settings (dict): Configuración del sistema.
        """
        self.settings = settings
        self.persist_directory = settings.get('cache', {}).get('db_path', './chroma_cache')
        self.similarity_threshold = settings.get('cache', {}).get('similarity_threshold', 0.9)
        
        self.chroma_client = chromadb.PersistentClient(path=self.persist_directory)
        self.collection = self.chroma_client.get_or_create_collection(
            name='semantic_cache',
            metadata={"hnsw:space": "cosine"}
        )
        
        model_name = settings.get('knowledge', {}).get('embedding_model', 'paraphrase-multilingual-MiniLM-L12-v2')
        try:
            from sentence_transformers import SentenceTransformer
            self.embedding_model = SentenceTransformer(model_name)
        except Exception as e:
            logger.warning(f"No se pudo cargar SentenceTransformer ({e}). Caché semántica desactivada.")
            self.embedding_model = None
        
        self.hits_total = 0
        
    def search(self, query: str) -> Optional[dict]:
        """
        Busca en caché por similitud semántica.
        
        Args:
            query (str): Consulta del usuario.
            
        Returns:
            Optional[dict]: Resultado de caché o None si no hay acierto.
        """
        if not self.embedding_model or self.collection.count() == 0:
            return None
            
        try:
            query_embedding = self.embedding_model.encode([query]).tolist()
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=1,
                include=["documents", "metadatas", "distances"]
            )
            
            if results and results.get("documents") and len(results["documents"][0]) > 0:
                distance = results["distances"][0][0] if results.get("distances") else 1.0
                similarity = 1.0 - distance
                
                if similarity >= self.similarity_threshold:
                    self.hits_total += 1
                    meta = results["metadatas"][0][0] if results.get("metadatas") else {}
                    return {
                        "response": meta.get("response", ""),
                        "category": meta.get("category", "general"),
                        "similarity": similarity
                    }
            return None
        except Exception as e:
            logger.error(f"Error buscando en caché: {str(e)}")
            return None
            
    def store(self, query: str, response: str, category: str = 'general') -> None:
        """
        Almacena una respuesta en caché.
        
        Args:
            query (str): Consulta original.
            response (str): Respuesta generada.
            category (str): Categoría de la consulta.
        """
        if not self.embedding_model:
            return
        try:
            embedding = self.embedding_model.encode([query]).tolist()
            doc_id = f"cache_{self.collection.count()}"
            
            self.collection.add(
                documents=[query],
                embeddings=embedding,
                metadatas=[{"response": response, "category": category}],
                ids=[doc_id]
            )
        except Exception as e:
            logger.error(f"Error almacenando en caché: {str(e)}")
            
    def get_stats(self) -> dict:
        """
        Obtiene estadísticas de la caché.
        
        Returns:
            dict: total_entries y cache_hits_total.
        """
        return {
            "total_entries": self.collection.count(),
            "cache_hits_total": self.hits_total
        }
        
    def clear(self) -> None:
        """Limpia toda la caché."""
        try:
            # Eliminamos y recreamos la colección para vaciarla
            self.chroma_client.delete_collection('semantic_cache')
            self.collection = self.chroma_client.create_collection(name='semantic_cache')
            self.hits_total = 0
        except Exception as e:
            logger.error(f"Error limpiando caché: {str(e)}")
