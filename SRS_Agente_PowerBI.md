# SRS — Especificación de Requisitos de Software
## Agente de IA para Análisis de Datos en Power BI (nombre provisional: **PBI-Copiloto**)

| Campo | Valor |
|---|---|
| Versión | 0.1 (borrador inicial — documento vivo) |
| Fecha | 2026-07-20 |
| Origen | Generado a partir de la conversación con el usuario y del documento fuente `ANALISIS_DE_DATOS_DE_POWER_BI.docx` (curso de Edutin Academy) |
| Estado | Para revisión del usuario. Este documento debe actualizarse en cada sesión de trabajo. |

---

## 1. Introducción

### 1.1 Propósito
Definir qué debe hacer, cómo debe comportarse y con qué debe integrarse un agente de inteligencia artificial (en adelante, **el Agente**) capaz de realizar análisis de datos en Power BI en nombre del usuario: limpieza de datos, modelado (relaciones, tabla de fechas), medidas DAX, segmentación de clientes (RFM/clustering, incluida la segmentación "Premium"), motor de recomendaciones, dashboards y un modo de enseñanza — todo ello **minimizando el consumo de tokens/costo de LLM**, mediante enrutamiento inteligente entre proveedores gratuitos/económicos (Gemini, DeepSeek) y una capa de caché/RAG local.

### 1.2 Alcance del producto
El Agente actúa como un **copiloto conversacional de análisis de datos** especializado en Power BI. El usuario le da instrucciones en lenguaje natural ("analiza mis datos", "créame la tabla de fechas", "segmenta a mis clientes premium") y el Agente:
1. Decide si puede responder sin usar un LLM (fuera de alcance, o ya cubierto por la base de conocimiento).
2. Si necesita razonar o generar código, enruta la consulta al proveedor de LLM más barato disponible.
3. Ejecuta o propone la acción sobre el modelo de datos de Power BI (u ofrece el script para que el usuario lo aplique manualmente, según el nivel de integración disponible).

Fuera de alcance en esta v0.1: no se construye un modelo de Machine Learning propio de recomendación (se usan reglas de negocio + lo que Power BI/DAX permite); no se gestionan múltiples usuarios/equipos (uso individual).

### 1.3 Definiciones, acrónimos y abreviaturas
- **DAX**: Data Analysis Expressions, lenguaje de fórmulas de Power BI.
- **M / Power Query**: lenguaje de transformación de datos de Power BI.
- **ETL**: Extract, Transform, Load.
- **RFM**: Recency, Frequency, Monetary — modelo de segmentación de clientes.
- **RAG**: Retrieval-Augmented Generation — recuperar contexto relevante antes de generar una respuesta con un LLM.
- **RPM / RPD / TPM**: Requests per Minute / per Day, Tokens per Minute — métricas de cuota de las APIs de LLM.
- **TOM / AMO**: Tabular Object Model / Analysis Management Objects — librerías de Microsoft para leer/escribir modelos tabulares (las usan Tabular Editor y DAX Studio).
- **XMLA endpoint**: interfaz que expone un modelo de Power BI para lectura/escritura externa; en el servicio en la nube requiere licencia Premium/Fabric/PPU.

### 1.4 Referencias
- Documento fuente subido por el usuario: *"Análisis de Datos de Power BI"* (curso de Edutin Academy), usado como **base de conocimiento (KB)** del Agente. Ver Anexo A para el índice de sus 24 lecciones.
- Documentación oficial de Google AI Studio (Gemini API) y de DeepSeek API (verificar límites vigentes antes de programar, ver sección 5.3).

### 1.5 Visión general
Sección 2: descripción general del producto. Sección 3: arquitectura y herramientas propuestas. Sección 4: requisitos funcionales. Sección 5: requisitos no funcionales. Sección 6: interfaces externas. Sección 7: flujo anti-fuga de tokens. Sección 8: base de conocimiento. Sección 9: fases de implementación. Sección 10: riesgos. Sección 11: glosario. Anexo A: índice de la KB.

---

## 2. Descripción general

### 2.1 Perspectiva del producto
El Agente **no reemplaza** Power BI Desktop; se sienta *al lado* de él, como un orquestador externo que:
- Lee/escribe el modelo de datos abierto en Power BI Desktop (opción recomendada, ver 3.2.5), o
- Trabaja sobre el archivo de datos fuente (Excel/CSV/SQL) y entrega scripts DAX/M listos para pegar (modo asistido, sin requerir licencia especial).

### 2.2 Resumen de funciones principales
1. Conexión y exploración del dataset.
2. Limpieza de datos (equivalente a pasos de Power Query).
3. Modelado: tabla de fechas, relaciones entre tablas.
4. Medidas y columnas calculadas en DAX a partir de preguntas de negocio.
5. Segmentación de clientes (RFM, clustering, segmento "Premium" configurable).
6. Motor de reglas de recomendación por segmento.
7. Apoyo a la construcción de dashboards (KPIs, segmentos, tendencias, recomendaciones).
8. Modo de enseñanza (explica conceptos citando la base de conocimiento).
9. Enrutamiento multi-LLM con caché/RAG para minimizar costo y evitar quedarse sin cuota.

### 2.3 Características del usuario
Usuario único, analista o estudiante de datos con conocimientos básicos-intermedios de Power BI (nivel del curso fuente), sin necesidad de saber programar para operar el Agente vía lenguaje natural, pero capaz de revisar y pegar código DAX/M si el modo asistido lo requiere.

### 2.4 Restricciones
- **Licenciamiento de Power BI**: la escritura remota vía *XMLA endpoint* sobre datasets publicados en el servicio requiere Premium, Premium-Per-User o Fabric; Power BI Desktop en solitario (gratis) **no** lo requiere si se conecta al puerto local de Analysis Services (ver 3.2.5), pero eso solo funciona **mientras el archivo está abierto localmente**.
- **Cuotas de los LLM gratuitos/económicos**: ver sección 5.3 — no son infinitas, aunque se reinicien.
- **Datos sensibles**: si el dataset contiene datos personales de clientes, enviar filas reales a un LLM de terceros (Google, DeepSeek) tiene implicaciones de privacidad que deben gestionarse (ver 5.4).
- **Sistema operativo**: Power BI Desktop solo corre en Windows; el orquestador puede ser multiplataforma, pero la integración "en vivo" (3.2.5) exige que el Agente corra en la misma máquina Windows donde está abierto Power BI Desktop.

### 2.5 Supuestos y dependencias
- El usuario tiene (o puede crear) una API key gratuita de Google AI Studio para Gemini y una cuenta de API de DeepSeek.
- El usuario cuenta con Power BI Desktop instalado, o al menos con el archivo de datos fuente (Excel/CSV/base de datos) que alimenta el modelo.
- El contenido del documento fuente del curso se usa como base de conocimiento inicial; se asume que puede ampliarse con más documentación propia del usuario en el futuro.

### 2.6 Decisiones abiertas (pendientes de definir con el usuario)
Estas decisiones **no bloquean** el resto del documento (se asume un valor por defecto marcado en negrita), pero conviene confirmarlas:
- **Forma final del producto**: ¿app de escritorio local con interfaz de chat propia (**por defecto asumido**), extensión de navegador, o un flujo dentro de Claude Code/Claude Projects que llama herramientas externas? Un "custom visual" nativo de Power BI se descarta como opción principal por las fuertes restricciones de sandbox y llamadas externas que Microsoft impone a los visuales certificados.
- **Modo de integración con Power BI**: ¿conexión en vivo vía TOM/AMO al puerto local (más potente, requiere algo de configuración inicial) o modo asistido de scripts para copiar/pegar (**por defecto asumido para el MVP**, cero fricción)?
- **Tercer proveedor de respaldo**: si Gemini y DeepSeek se agotan el mismo día, ¿usar Claude (si el usuario ya tiene suscripción/API) como última instancia, o simplemente informar "cuota agotada, vuelve mañana"? (**por defecto: informar y esperar**, para no generar gasto inesperado).

---

## 3. Arquitectura propuesta y herramientas

### 3.1 Vista general

```
Usuario (lenguaje natural)
        │
        ▼
┌───────────────────────────┐
│   Interfaz de chat         │  (app local / extensión — ver 2.6)
└──────────────┬────────────┘
               ▼
┌────────────────────────────────────────────┐
│  ORQUESTADOR / ROUTER                       │
│  1) Clasificador de intención               │
│     (¿dentro de alcance? ¿ya respondido?)   │
│  2) Caché semántico + FAQ                   │
│  3) RAG sobre la base de conocimiento       │
│  4) Selector de proveedor LLM por costo/cuota│
│  5) Contador de uso (RPM/RPD/tokens)        │
└───────┬───────────────┬───────────────┬─────┘
        │               │               │
  respuesta local   Gemini API      DeepSeek API
  (sin costo,        (gratis,        (crédito inicial +
  sin llamada LLM)   con cuota)      pago por uso, barato)
        │               │               │
        └───────┬───────┴───────┬───────┘
                ▼               ▼
        ┌───────────────────────────┐
        │  Conector Power BI         │
        │  A) Puerto local AS (TOM)  │  ← recomendado, sin licencia extra
        │  B) XMLA endpoint (nube)   │  ← requiere Premium/Fabric/PPU
        │  C) Modo asistido (scripts)│  ← siempre disponible, fallback universal
        └───────────────────────────┘
```

### 3.2 Componentes y herramientas propuestas

**3.2.1 Orquestador / Router de intención y costo**
Componente central (propuesto en Python, por su ecosistema de librerías de datos y de IA). Antes de gastar una sola llamada a un LLM, clasifica el mensaje entrante en una de tres categorías (ver detalle en sección 7):
- (a) Fuera de alcance → respuesta predeterminada, sin LLM.
- (b) Ya cubierto por la caché o la base de conocimiento → respuesta local, sin LLM.
- (c) Requiere razonamiento/generación → se enruta al LLM más barato disponible.

**3.2.2 Caché semántico + FAQ**
Almacén clave-valor de preguntas ya respondidas, indexado por *embeddings* (vectores semánticos), no por coincidencia exacta de texto — así "¿cómo creo una medida de ventas totales?" y "quiero una medida que sume las ventas" caen en la misma respuesta cacheada. Puede implementarse con una base vectorial ligera y local (p. ej. Chroma o FAISS) para no depender de servicios pagos.

**3.2.3 Base de conocimiento (RAG)**
El contenido íntegro del documento del curso (y cualquier documentación adicional que el usuario suba) se trocea e indexa como vectores. Antes de llamar a un LLM, el orquestador recupera los fragmentos más relevantes y decide si ya son suficientes para responder sin generación adicional (modo profesor, sección 4.G) o si deben pasarse como contexto a un LLM para reducir alucinaciones y la longitud del prompt.

**3.2.4 Proveedores de LLM**

| Proveedor | Rol propuesto | Notas de costo (ver 5.3 para detalle y fuentes) |
|---|---|---|
| **Gemini** (Google AI Studio, modelos *Flash* / *Flash-Lite*) | Proveedor primario para tareas de razonamiento y generación de DAX/M | Nivel gratuito con cuota diaria que se reinicia — **no es ilimitado** |
| **DeepSeek** (API, modelo *V4 Flash*) | Proveedor secundario/de respaldo cuando Gemini agota su cuota, o para tareas donde ya no se dispone de free tier | El "gratis" es un **crédito inicial de tokens que se agota**, no una cuota que se renueve sola; después es de pago (muy económico) |
| **Claude** (opcional) | Última instancia para tareas de alta complejidad, solo si el usuario ya tiene acceso propio | Se recomienda dejarlo **desactivado por defecto** para no generar gasto inesperado (ver decisión abierta 2.6) |

**3.2.5 Conector con Power BI — tres niveles**

*Nivel A — Conexión en vivo (recomendada, sin licencia adicional):* Cuando Power BI Desktop tiene un archivo abierto, expone internamente una instancia local de Analysis Services en un puerto dinámico (el mismo mecanismo que usan herramientas externas ya establecidas como Tabular Editor, DAX Studio o ALM Toolkit). El Agente puede conectarse a ese puerto mediante las librerías TOM/AMO (.NET) o un puente Python↔.NET, para: leer el esquema, ejecutar consultas DAX, y aplicar cambios estructurales (crear medidas, columnas, relaciones, la tabla de fechas) mediante *scripts TMSL*. Esto **no requiere Power BI Pro ni Premium**, porque ocurre localmente contra el Desktop.

*Nivel B — XMLA endpoint en el servicio (opcional, requiere licencia):* Para operar sobre datasets ya publicados en la nube, Microsoft exige un endpoint XMLA de lectura/escritura, disponible solo con Premium, Premium-Per-User o capacidad Fabric. Se deja como extensión futura, no como requisito del MVP.

*Nivel C — Modo asistido (fallback universal, siempre disponible):* El Agente analiza directamente el archivo fuente (Excel/CSV/consulta SQL) con `pandas`, calcula lo que necesite calcular, y entrega al usuario el código DAX/M exacto junto con instrucciones paso a paso para pegarlo en Power BI. No requiere ninguna licencia ni configuración de puertos, a costa de no aplicar los cambios automáticamente.

**Recomendación para el MVP:** empezar por el **Nivel C** (cero fricción, funciona para cualquier usuario) y añadir el **Nivel A** en una segunda fase para quienes quieran automatización real (ver sección 9).

**3.2.6 Motor de reglas de negocio**
Módulo que traduce segmentos (RFM, clustering, o el segmento "Premium" definido por el usuario) en reglas condicionales `SWITCH`/`IF` en DAX, siguiendo el patrón ya usado en el curso fuente (ver Anexo A, lecciones sobre reglas dinámicas y motor de recomendaciones).

**3.2.7 Contador de uso / medidor de cuota**
Lleva la cuenta de solicitudes y tokens consumidos por proveedor y por día, para decidir cuándo cambiar de proveedor y para mostrarle al usuario cuánta cuota le queda (RF-24, RF-26).

---

## 4. Requisitos funcionales (RF)

### A. Conexión y gestión de datos
- **RF-01**: El Agente debe poder conectarse al dataset activo (Power BI Desktop vía Nivel A, o archivo fuente vía Nivel C) y listar las tablas y columnas disponibles.
- **RF-02**: Debe detectar el tipo de cada variable (cuantitativa, cualitativa/categórica, fecha) y el porcentaje de valores faltantes por columna.
- **RF-03**: Debe detectar problemas de calidad de datos: duplicados, inconsistencias de formato (mayúsculas/minúsculas, formatos de fecha), valores fuera de rango o negativos donde no corresponde.
- **RF-04**: Debe generar y, según el nivel de conexión disponible, aplicar transformaciones de limpieza equivalentes a pasos de Power Query (eliminar duplicados, estandarizar texto, convertir tipos, tratar nulos).

### B. Modelado
- **RF-05**: Debe crear una tabla de fechas/calendario (vía `CALENDAR`/`CALENDARAUTO` en DAX) marcada como tabla de fechas, con columnas derivadas (año, mes, trimestre, nombre de mes, etc.).
- **RF-06**: Debe detectar columnas candidatas a clave (IDs repetidos entre tablas) y proponer/crear relaciones (1:1, 1:N, N:N), indicando el tipo detectado.
- **RF-07**: Debe advertir sobre relaciones inactivas, ambiguas o con dirección de filtro que pueda generar resultados inesperados.

### C. Cálculos DAX
- **RF-08**: Debe traducir preguntas de negocio en lenguaje natural ("¿qué productos generan más ingresos?") en medidas DAX ejecutables (p. ej. `SUMX`, `CALCULATE`, `DISTINCTCOUNT`).
- **RF-09**: Debe crear columnas calculadas cuando el resultado deba fijarse fila por fila (y no medidas, cuando el cálculo deba responder dinámicamente al contexto de filtro).
- **RF-10**: Debe poder explicar, citando la base de conocimiento, cuándo conviene una medida frente a una columna calculada.

### D. Segmentación y analítica de clientes
- **RF-11**: Debe calcular el modelo RFM (Recencia, Frecuencia, Valor monetario) como medidas DAX.
- **RF-12**: Debe clasificar clientes en segmentos con nombre configurable (Campeones, Leales, En riesgo, Nuevos, y un segmento **"Premium"** definido a medida) usando reglas `SWITCH(TRUE(), …)`.
- **RF-13**: Debe permitir, como capacidad opcional, *clustering* (p. ej. K-Means) para segmentación multivariable, vía script de Python/R (dentro o fuera de Power Query).
- **RF-14**: Debe permitir que el usuario redefina en lenguaje natural los umbrales del segmento "Premium" (p. ej. "premium = gastó más de $1000 y compró en los últimos 30 días") y regenerar la regla DAX correspondiente.

### E. Recomendaciones
- **RF-15**: Debe generar reglas de recomendación condicionales por segmento (p. ej. Premium → productos premium + acceso anticipado).
- **RF-16**: Debe calcular métricas de evaluación del sistema de recomendación (CTR, tasa de conversión, revenue por recomendación) cuando existan datos de interacciones/impresiones.

### F. Visualización y dashboards
- **RF-17**: Debe proponer una estructura de dashboard siguiendo buenas prácticas (KPIs arriba, distribución de segmentos, tendencia temporal, recomendaciones), según el patrón validado en la base de conocimiento.
- **RF-18**: Cuando la conexión en vivo lo permita, debe poder crear las visualizaciones básicas automáticamente; en modo asistido, debe entregar instrucciones exactas paso a paso.

### G. Modo profesor / enseñanza
- **RF-19**: Debe responder preguntas conceptuales (qué es DAX, qué es RFM, diferencia entre medida y columna calculada, etc.) usando primero la base de conocimiento local, **sin** consumir una llamada a un LLM cuando el contenido ya cubra la respuesta.
- **RF-20**: Opcionalmente, debe poder generar preguntas tipo quiz a partir del contenido del curso para reforzar el aprendizaje del usuario.

### H. Optimización de costos / anti-fuga de tokens (requisito prioritario del usuario)
- **RF-21**: Debe clasificar cada mensaje entrante en: *(a)* fuera de alcance, *(b)* respondible con caché/FAQ/RAG local, *(c)* requiere LLM — antes de gastar ninguna llamada.
- **RF-22**: Para *(a)* y *(b)*, debe responder con un mensaje predeterminado o con contenido recuperado localmente, sin invocar ningún LLM.
- **RF-23**: Para *(c)*, debe enrutar primero al proveedor gratuito disponible (Gemini); si se agota su cuota (RPM/RPD) o falla, debe conmutar automáticamente a DeepSeek; un tercer proveedor (p. ej. Claude) queda como opción configurable de última instancia (ver decisión abierta 2.6).
- **RF-24**: Debe mantener un contador de uso por proveedor (solicitudes y tokens del día), reiniciándolo automáticamente según el ciclo de cada proveedor (Gemini reinicia a medianoche hora del Pacífico), y debe alertar antes de agotar el crédito prepago de DeepSeek.
- **RF-25**: Toda respuesta nueva generada por un LLM debe quedar disponible como candidata de caché semántico, para no volver a gastar cuota/dinero en la misma pregunta (o una equivalente).
- **RF-26**: Debe poder mostrar, bajo demanda, un panel simple de consumo: solicitudes/tokens usados hoy por proveedor, cuota restante estimada, y proveedor actualmente activo.

### I. Explicabilidad y confianza
- **RF-27**: Por defecto, el Agente debe mostrar el código DAX/M generado y pedir confirmación antes de aplicarlo sobre el modelo real (modo "revisar y confirmar"), ya que puede escribir sobre datos de producción del usuario.
- **RF-28**: Debe mantener un historial de cambios aplicados al modelo, para permitir deshacer una acción si el resultado no es el esperado.

---

## 5. Requisitos no funcionales (RNF)

### 5.1 Rendimiento
- Respuestas servidas desde caché/RAG local: objetivo **< 1 segundo**.
- Respuestas que requieren llamar a un LLM: objetivo **< 10-15 segundos** (dependiente del proveedor y tamaño del contexto).

### 5.2 Disponibilidad y resiliencia
- Si **ambos** proveedores de LLM están sin cuota/saldo, el Agente debe degradar con gracia a un "modo solo caché/RAG": sigue respondiendo preguntas conceptuales y tareas ya resueltas antes, e informa claramente que las tareas nuevas que requieren generación deberán esperar al reinicio de cuota (o a que el usuario recargue saldo).

### 5.3 Eficiencia de costo / cuotas de LLM (verificado en julio de 2026 — **estos números cambian con frecuencia y deben revalidarse antes de programar límites duros**)
- **Gemini (Google AI Studio), nivel gratuito**: los modelos *Flash* y *Flash-Lite* son los que sostienen uso real gratuito, con aproximadamente **10-15 solicitudes por minuto y ~1.000-1.500 solicitudes por día**, con un límite generoso de tokens por minuto; el límite diario se reinicia a medianoche, hora del Pacífico. <cite index="6-1">El nivel gratuito ofrece 1.500 solicitudes por día, 15 solicitudes por minuto y 1 millón de tokens por minuto, sin necesidad de tarjeta de crédito y sin fecha de expiración</cite>, aunque <cite index="6-1">Google puede usar las conversaciones del nivel gratuito para mejorar sus productos</cite>. Los modelos *Pro*, en cambio, prácticamente **ya no están disponibles gratis** en 2026: <cite index="4-1">Gemini 2.5 Pro en el nivel gratuito está limitado a solo 5 solicitudes por minuto y 50 por día</cite>, un límite pensado solo para pruebas.
- **Implicación de diseño**: el "Gemini gratis infinito" que el usuario imagina existe **solo en el sentido de que la cuota diaria se renueva cada día** (no se agota "para siempre"), pero **no es ilimitado en el día** ni cubre los modelos más potentes (Pro). Por eso el Agente debe usar los modelos *Flash/Flash-Lite* como caballo de batalla y reservar el volumen diario mediante la caché semántica (RF-25), no depender de Pro.
- **DeepSeek**: no ofrece un nivel gratuito recurrente; en su lugar <cite index="10-1">la API de DeepSeek entrega 5 millones de tokens gratis a cada cuenta nueva</cite>, un **crédito único que se agota** (no se reinicia solo). Superado ese crédito, el costo por uso es muy bajo: <cite index="10-1">DeepSeek V4 Flash cuesta 0,14 USD por millón de tokens de entrada (en fallo de caché) y 0,28 USD por millón de tokens de salida, con los aciertos de caché reducidos a apenas 0,0028 USD por millón</cite>. Es decir: DeepSeek debe tratarse en el diseño como un **presupuesto que se gasta**, no como una segunda fuente infinita — y su propio mecanismo de *cache hits* debe aprovecharse formulando prompts reutilizables.
- El módulo de contador de uso (RF-24) debe reflejar esta diferencia: cuota diaria renovable (Gemini) vs. saldo consumible (DeepSeek).

### 5.4 Seguridad y privacidad de datos
- Antes de enviar cualquier fragmento de datos reales (filas de clientes, ventas) a un LLM externo, evaluar si basta con enviar **metadatos, esquema o agregados** en vez de datos crudos.
- Las API keys deben guardarse cifradas o, como mínimo, fuera del control de versiones (variables de entorno, gestor de secretos local).
- Ofrecer al usuario una opción de "anonimizar antes de enviar" (enmascarar nombres, IDs, columnas sensibles) cuando se trabaje con datos de clientes reales.

### 5.5 Escalabilidad
Pensado inicialmente para un único usuario/analista; la arquitectura modular (orquestador separado del conector y de la KB) permite escalar a un pequeño equipo más adelante sin rediseño completo.

### 5.6 Usabilidad
Interacción en español, en lenguaje natural, sin exigir que el usuario escriba DAX o M directamente (aunque puede revisarlo y editarlo si quiere).

### 5.7 Mantenibilidad
Las reglas de negocio (umbrales del segmento Premium, reglas de recomendación) y la lista de documentos de la base de conocimiento deben poder configurarse en archivos de configuración (YAML/JSON), sin tocar el código del orquestador.

### 5.8 Portabilidad
Power BI Desktop solo existe para Windows, por lo que el **Nivel A** de conexión (3.2.5) exige Windows. El orquestador en sí (Python) puede desarrollarse de forma multiplataforma para no atarse innecesariamente.

### 5.9 Cumplimiento
Respetar los términos de servicio de Google AI Studio y de DeepSeek (uso aceptable, límites de tasa); no diseñar mecanismos para evadir límites de forma abusiva, solo para **aprovecharlos eficientemente**.

---

## 6. Interfaces externas

| Interfaz | Propósito | Requisito de licencia |
|---|---|---|
| Gemini API (Google AI Studio) | Generación/razonamiento primario | Gratis (con cuota), API key propia |
| DeepSeek API | Generación/razonamiento de respaldo | Crédito inicial gratis, luego pago por uso |
| Claude API (opcional) | Última instancia para tareas complejas | Requiere cuenta/API key propia del usuario |
| Power BI Desktop — puerto local de Analysis Services | Lectura/escritura en vivo del modelo (Nivel A) | Ninguna adicional (incluido en Power BI Desktop gratis) |
| Power BI Service — XMLA endpoint | Lectura/escritura sobre datasets publicados (Nivel B, futuro) | Premium / Premium-Per-User / Fabric |
| Archivo fuente (Excel/CSV/SQL) | Modo asistido (Nivel C) | Ninguna |

---

## 7. Flujo de decisión anti-fuga de tokens

```
Mensaje del usuario
        │
        ▼
¿Está fuera del alcance del Agente
(no tiene relación con datos/Power BI)?
        │
   Sí ──┴── No
   │          │
   ▼          ▼
Respuesta   ¿La pregunta ya está cubierta por
predeterminada  la caché semántica o por la base
(0 tokens)      de conocimiento (RAG local)?
                │
           Sí ──┴── No
           │          │
           ▼          ▼
      Respuesta    ¿Gemini tiene cuota
      local/RAG    disponible hoy (RPM/RPD)?
      (0 tokens)        │
                   Sí ──┴── No
                   │          │
                   ▼          ▼
              Llamar a    ¿DeepSeek tiene
              Gemini      saldo disponible?
                               │
                          Sí ──┴── No
                          │          │
                          ▼          ▼
                     Llamar a   ¿Hay proveedor de
                     DeepSeek   última instancia
                                configurado (p. ej. Claude)?
                                     │
                                Sí ──┴── No
                                │          │
                                ▼          ▼
                           Llamar a   Informar al usuario:
                           ese         "cuota agotada, disponible
                           proveedor   de nuevo a la medianoche /
                                       cuando recargues saldo"
        │
        ▼
Guardar la respuesta nueva en la caché semántica
(para no volver a pagar por la misma pregunta)
```

---

## 8. Base de conocimiento (RAG)

El contenido completo del documento fuente (24 lecciones del curso de Edutin Academy sobre análisis de datos en Power BI, ver Anexo A) debe indexarse como base de conocimiento inicial. Cada lección aporta tanto **teoría** (para el modo profesor, RF-19) como **patrones de código DAX de ejemplo** (para acelerar la generación de medidas y reglas, reduciendo lo que debe inventar el LLM y, con ello, el riesgo de error y el tamaño del prompt).

Se recomienda permitir ampliar esta base con documentación propia del usuario (manuales internos de su empresa, definiciones de negocio de "cliente premium", catálogos de producto, etc.), ya que cuanto más completa sea la KB, menos preguntas caerán en la rama "requiere LLM" del flujo de la sección 7.

---

## 9. Fases sugeridas de implementación

**Fase MVP**
- Chat local simple.
- Lectura del dataset fuente (Excel/CSV) con `pandas`.
- Generación de scripts DAX/M (modo asistido, Nivel C) para limpieza, tabla de fechas, relaciones y medidas básicas.
- Caché semántico simple (preguntas/respuestas ya resueltas).
- Router Gemini → DeepSeek con contador de uso básico.
- Base de conocimiento indexada (el documento del curso).

**Fase 1**
- Conexión en vivo al puerto local de Analysis Services de Power BI Desktop (Nivel A) para aplicar cambios automáticamente (relaciones, medidas, tabla de fechas) con confirmación previa (RF-27).
- Modelo RFM y segmentación "Premium" configurable.

**Fase 2**
- Motor de reglas de recomendación por segmento.
- Métricas de evaluación del sistema de recomendación.
- Apoyo semi-automático a la construcción de dashboards.
- Panel de consumo de cuota (RF-26) y modo profesor con quiz (RF-20).

**Fase 3 (futuro, opcional)**
- Soporte de Nivel B (XMLA endpoint) para quienes tengan licencia Premium/Fabric.
- Clustering (K-Means) para segmentación multivariable.

---

## 10. Riesgos y limitaciones conocidas
- La conexión de Nivel A solo funciona **mientras el archivo de Power BI Desktop está abierto** en la misma máquina; no sirve para automatizar sobre reportes ya publicados sin licencia Premium/Fabric (Nivel B).
- Los límites de cuota de Gemini y DeepSeek **cambian con frecuencia**; los números de la sección 5.3 deben revalidarse periódicamente contra la documentación oficial antes de fijar límites duros en el código.
- Enviar datos reales de clientes a LLMs de terceros tiene implicaciones de privacidad que deben mitigarse (5.4) antes de ir a producción con datos sensibles.
- El código DAX/M generado por un LLM puede contener errores; de ahí el requisito de revisión obligatoria antes de aplicar cambios (RF-27).
- El clustering vía R/Python dentro de Power Query tiene limitaciones de rendimiento y de instalación de dependencias en el equipo del usuario.

---

## 11. Glosario
Ver definiciones en la sección 1.3. Términos adicionales se irán agregando a medida que el proyecto avance.

---

## Anexo A — Índice de la base de conocimiento fuente
(24 lecciones detectadas en `ANALISIS_DE_DATOS_DE_POWER_BI.docx`, usadas como KB inicial)

1. Uso del análisis de datos en retail
2. Power BI como herramienta de análisis de datos
3. Reglas dinámicas con DAX en Power BI (primera introducción)
4. De la pregunta de negocio a la métrica en Power BI
5. El ciclo analítico en el análisis de datos
6. Clasificación de los datos: cuantitativos vs. cualitativos
7. Carga y revisión del dataset
8. Qué es el proceso ETL en análisis de datos
9. Problemas de calidad de datos
10. Limpieza de datos en Power Query
11. Medidas y columnas calculadas con DAX
12. Uso básico de DAX
13. Tipos de relaciones en modelos de datos
14. Creación de relaciones en Power BI
15. Qué es la segmentación basada en datos
16. Fundamentos del modelo RFM
17. Aplicación del RFM con DAX en Power BI
18. Qué es el clustering en análisis de datos
19. Visualización de segmentos en Power BI
20. Creación de dashboard de segmentos
21. Qué son los sistemas de recomendación
22. Diseño de reglas de recomendación
23. Implementación de reglas dinámicas con DAX
24. Diseño del motor de recomendación en Power BI
25. Métricas de evaluación del sistema
26. Construcción de métricas en Power BI
27. Dashboard final de análisis y personalización

*(Nota: el documento original repite dos veces el bloque "reglas dinámicas con DAX" y el de "problemas de calidad de datos"; se listan una sola vez aquí como contenido único de la KB.)*
