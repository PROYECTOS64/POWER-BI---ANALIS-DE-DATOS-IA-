# PBI-Copiloto

PBI-Copiloto es un agente asistente inteligente basado en LLMs diseñado para ayudar a analistas de datos a trabajar con Power BI, generar código DAX, entender conceptos de modelado de datos y realizar tareas avanzadas como segmentación RFM.

## Prerrequisitos

- Python 3.11+
- Power BI Desktop (opcional para visualización)

## Instalación

1. Clona el repositorio:
   ```bash
   git clone <URL_DEL_REPO>
   cd pbi_copiloto
   ```

2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Configuración

1. Copia el archivo `.env.example` a `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edita el archivo `.env` y agrega tu clave API de Gemini:
   ```env
   GEMINI_API_KEY=tu_api_key_aqui
   ```

## Preparación de Datos

### Generar Dataset de Ejemplo

Para generar datos de prueba (ventas, clientes y productos) con algunos problemas de calidad intencionados, ejecuta:

```bash
python data/generate_sample.py
```

Esto creará los archivos `clientes.csv`, `productos.csv` y `ventas.csv` dentro de la carpeta `data/sample/`.

### Indexar Base de Conocimiento (RAG)

Para utilizar la base de conocimiento en las consultas conceptuales, necesitas indexar el documento de referencia. Ejecuta el módulo de indexación:

```bash
python -m knowledge.indexer
```

## Ejecución

Puedes arrancar la aplicación de dos formas:

Usando el script de inicio:
```bash
python run.py
```

O utilizando directamente Streamlit:
```bash
streamlit run ui/app.py
```

## Funcionalidades

- **Generación de DAX:** Creación automática de medidas y columnas calculadas.
- **Análisis RFM:** Soporte especializado para crear modelos de segmentación de clientes.
- **Modo Profesor:** Explicaciones didácticas sobre análisis de datos y funciones de Power BI.
- **Clasificador de Intención:** Enrutamiento inteligente de mensajes hacia la caché, la base de conocimiento (RAG) o el modelo de lenguaje (LLM).

## Estructura del Proyecto

```
pbi_copiloto/
├── config/
│   ├── prompts/           # Plantillas de prompts para los agentes
│   └── settings.yaml      # Configuración centralizada
├── data/
│   ├── sample/            # Datos de ejemplo generados
│   ├── knowledge/         # Documentos de referencia para RAG
│   └── pbi_copiloto.db    # Base de datos SQLite
├── db/                    # Modelos y utilidades de base de datos
├── ui/                    # Interfaz de usuario (Streamlit)
├── requirements.txt       # Dependencias
├── .env.example           # Plantilla de variables de entorno
├── run.py                 # Script de arranque
└── README.md              # Documentación
```

## ?? Configuraci�n de APIs desde la interfaz

No necesitas editar el archivo .env a mano. Al abrir la app, haz clic en
**"?? Configuraci�n de APIs"** en el panel lateral para configurar todo
desde la interfaz:

- Por cada proveedor (Gemini, DeepSeek, Claude, OpenAI) encontrar�s:
  - Campo de API Key enmascarada (solo se reemplaza si escribes algo nuevo).
  - Modelo a usar (con sugerencia por defecto).
  - L�mite de cr�dito USD (0.0 = modo gratuito/deshabilitado).
  - Checkbox "Habilitado" para incluirlo o excluirlo de la cascada.
  - Controles ???? para cambiar el orden de prioridad.

- Al guardar, la app actualiza autom�ticamente el .env local y recarga
  el enrutador sin necesidad de reiniciar.

### Primera vez que clonas el repositorio

El archivo .env no se incluye en el repositorio (est� en .gitignore).
Al clonar, simplemente:

1. pip install -r requirements.txt
2. python run.py (o streamlit run ui/app.py)
3. Abre la app ? clic en **"?? Configuraci�n de APIs"** ? pega tus keys.

Las keys solo existen en tu m�quina local y nunca se suben a GitHub.
