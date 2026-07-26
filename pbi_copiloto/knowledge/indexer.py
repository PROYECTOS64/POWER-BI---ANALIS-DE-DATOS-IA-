"""
Módulo para indexar documentos en la base de conocimientos.
"""
import logging
import pathlib
import yaml
import json
import docx
import chromadb

logger = logging.getLogger(__name__)

class KnowledgeIndexer:
    """Clase para indexar documentos en una colección ChromaDB."""
    
    def __init__(self, settings: dict):
        """
        Inicializa el indexador.
        
        Args:
            settings (dict): Configuración del sistema (settings.yaml).
        """
        self.settings = settings
        self.chunk_size = settings.get('knowledge', {}).get('chunk_size', 500)
        self.chunk_overlap = settings.get('knowledge', {}).get('chunk_overlap', 50)
        self.persist_directory = settings.get('paths', {}).get('chroma_db', './data/chroma_db')
        
        # Inicializar ChromaDB
        self.chroma_client = chromadb.PersistentClient(path=self.persist_directory)
        self.collection_name = settings.get('knowledge', {}).get('collection_name', 'pbi_knowledge')
        self.collection = self.chroma_client.get_or_create_collection(name=self.collection_name)
        
        # Inicializar modelo de embeddings (importación diferida para evitar crash de torch DLL)
        model_name = settings.get('knowledge', {}).get('embedding_model', 'paraphrase-multilingual-MiniLM-L12-v2')
        try:
            from sentence_transformers import SentenceTransformer
            self.embedding_model = SentenceTransformer(model_name)
        except Exception as e:
            logger.warning(f"No se pudo cargar SentenceTransformer ({e}). Indexación desactivada.")
            self.embedding_model = None

    def needs_indexing(self) -> bool:
        """
        Comprueba si la colección está vacía y necesita indexación.
        
        Returns:
            bool: True si la colección está vacía.
        """
        return self.collection.count() == 0

    def index_document(self, docx_path: str) -> int:
        """
        Indexa un documento Word (.docx).
        
        Args:
            docx_path (str): Ruta al documento Word.
            
        Returns:
            int: Número de fragmentos creados e indexados.
        """
        path = pathlib.Path(docx_path)
        if not path.exists():
            logger.warning(f"El documento {docx_path} no existe. No se puede indexar.")
            return 0
            
        try:
            doc = docx.Document(docx_path)
            full_text = []
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text.append(para.text.strip())
            
            text_content = " ".join(full_text)
            return self.index_text(text_content, source=path.name)
        except Exception as e:
            logger.error(f"Error al indexar el documento {docx_path}: {str(e)}")
            return 0

    def index_text(self, text: str, source: str = "manual") -> int:
        """
        Indexa texto adicional.
        
        Args:
            text (str): Texto a indexar.
            source (str): Origen del texto.
            
        Returns:
            int: Número de fragmentos creados e indexados.
        """
        # Trocear texto
        words = text.split()
        chunks = []
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk = " ".join(words[i:i + self.chunk_size])
            if chunk:
                chunks.append(chunk)
                
        if not chunks:
            return 0
            
        # Generar embeddings
        embeddings = self.embedding_model.encode(chunks).tolist()
        
        # Almacenar en ChromaDB
        start_id = self.collection.count()
        ids = [f"frag_{start_id + i}" for i in range(len(chunks))]
        metadatas = [{"source": source} for _ in range(len(chunks))]
        
        self.collection.add(
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        return len(chunks)

    def get_collection_stats(self) -> dict:
        """
        Devuelve estadísticas de la colección.
        
        Returns:
            dict: Diccionario con total_fragments y sources.
        """
        total = self.collection.count()
        
        sources = set()
        if total > 0:
            # Obtener algunos metadatos para extraer fuentes (simplificado)
            results = self.collection.get(include=['metadatas'])
            if results and 'metadatas' in results and results['metadatas']:
                for meta in results['metadatas']:
                    if meta and 'source' in meta:
                        sources.add(meta['source'])
                        
        return {
            "total_fragments": total,
            "sources": list(sources)
        }
