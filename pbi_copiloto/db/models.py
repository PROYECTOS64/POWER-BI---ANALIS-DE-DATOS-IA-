from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, Float, Date, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func
from contextlib import contextmanager

Base = declarative_base()

class SesionChat(Base):
    """
    Representa una sesión de chat con el usuario.
    """
    __tablename__ = 'sesiones_chat'

    id = Column(Integer, primary_key=True, autoincrement=True)
    fecha_inicio = Column(DateTime, default=func.now())
    usuario = Column(String, default="usuario")
    idioma = Column(String, default="es")


class Mensaje(Base):
    """
    Representa un mensaje individual dentro de una sesión de chat.
    """
    __tablename__ = 'mensajes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    sesion_id = Column(Integer, nullable=False)
    rol = Column(String, nullable=False)
    texto = Column(Text, nullable=False)
    categoria = Column(String)
    proveedor_usado = Column(String, nullable=True)
    tokens_usados = Column(Integer, default=0)
    desde_cache = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=func.now())


class CambioModelo(Base):
    """
    Registra los cambios propuestos y aplicados al modelo de datos.
    """
    __tablename__ = 'cambios_modelo'

    id = Column(Integer, primary_key=True, autoincrement=True)
    sesion_id = Column(Integer, nullable=False)
    tipo_cambio = Column(String, nullable=False)
    nombre = Column(String, nullable=False)
    codigo_generado = Column(Text, nullable=False)
    estado = Column(String, nullable=False)
    nivel_aplicacion = Column(String, nullable=True)
    fecha = Column(DateTime, default=func.now())


class ContadorUso(Base):
    """
    Lleva el control del uso y coste de las APIs de LLM.
    """
    __tablename__ = 'contadores_uso'

    id = Column(Integer, primary_key=True, autoincrement=True)
    proveedor = Column(String, nullable=False)
    fecha = Column(Date, nullable=False)
    solicitudes = Column(Integer, default=0)
    tokens_entrada = Column(Integer, default=0)
    tokens_salida = Column(Integer, default=0)
    costo_estimado_usd = Column(Float, default=0.0)

    __table_args__ = (
        UniqueConstraint('proveedor', 'fecha', name='uix_proveedor_fecha'),
    )



def init_db(db_path: str):
    """
    Inicializa la base de datos creando todas las tablas.
    
    :param db_path: Ruta al archivo SQLite (ej. 'sqlite:///data/pbi_copiloto.db')
    :return: Una instancia de sessionmaker configurada.
    """
    engine = create_engine(db_path, echo=False)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@contextmanager
def get_session(db_path: str):
    """
    Context manager para obtener una sesión de base de datos.
    
    :param db_path: Ruta al archivo SQLite.
    """
    engine = create_engine(db_path, echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
