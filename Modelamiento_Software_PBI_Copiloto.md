# Documento de Modelamiento de Software
## Agente de IA para Análisis de Datos en Power BI — **PBI-Copiloto**

| Campo | Valor |
|---|---|
| Versión | 0.1 (borrador inicial — documento vivo) |
| Fecha | 2026-07-22 |
| Origen | Derivado de `SRS_Agente_PowerBI.md` (v0.1) y de la base de conocimiento `ANALISIS_DE_DATOS_DE_POWER_BI.docx` |
| Notación | UML representado en diagramas Mermaid (casos de uso, clases, secuencia, actividades, estados, componentes, despliegue) + modelo entidad-relación |
| Estado | Para revisión del usuario. Debe evolucionar junto con el SRS a medida que se tomen las decisiones abiertas de la sección 2.6 del SRS. |

---

## 1. Introducción

### 1.1 Propósito
Este documento traduce los requisitos funcionales y no funcionales definidos en el SRS a un **modelo de software**: qué actores interactúan con el sistema, qué clases y componentes lo conforman, cómo fluyen los mensajes entre ellos en el tiempo, y qué datos maneja. Sirve como puente entre "qué debe hacer el Agente" (SRS) y "cómo se construye" (implementación).

### 1.2 Alcance de este documento
Cubre el modelamiento estructural y de comportamiento del **MVP + Fase 1** descritos en la sección 9 del SRS (modo asistido Nivel C, conexión en vivo Nivel A, RFM, segmento Premium). El Nivel B (XMLA endpoint) y el clustering multivariable (Fase 3) se representan como extensiones futuras, marcadas explícitamente en los diagramas.

### 1.3 Relación con el SRS
Cada diagrama referencia los requisitos funcionales (RF-XX) que cubre. La sección 10 de este documento consolida esa trazabilidad en una sola matriz.

### 1.4 Notación utilizada
Los diagramas se expresan en sintaxis Mermaid, que se renderiza como diagrama dentro de visores compatibles con Markdown (incluyendo esta interfaz). Se usan las siguientes correspondencias con UML estándar:

| Diagrama UML | Sintaxis Mermaid usada |
|---|---|
| Casos de uso | `flowchart` con nodos ovalados (`([...])`) para casos de uso y nodos rectangulares para actores |
| Clases | `classDiagram` |
| Secuencia | `sequenceDiagram` |
| Actividades | `flowchart TD` con nodos de decisión (`{...}`) |
| Estados | `stateDiagram-v2` |
| Componentes | `flowchart` con `subgraph` representando cada componente/paquete |
| Despliegue | `flowchart` con `subgraph` representando nodos físicos/procesos |
| Entidad-relación | `erDiagram` |

---

## 2. Modelo de Casos de Uso

### 2.1 Actores identificados

| Actor | Tipo | Descripción |
|---|---|---|
| **Usuario** | Principal (humano) | Analista o estudiante de datos que opera el Agente en lenguaje natural (ver SRS 2.3) |
| **Power BI Desktop** | Sistema externo | Aplicación sobre la que el Agente lee/escribe el modelo de datos (Nivel A) o que el usuario abre manualmente para pegar scripts (Nivel C) |
| **Proveedor LLM** | Sistema externo | Gemini, DeepSeek o Claude (opcional) — generan texto/código cuando el Agente lo solicita |
| **Power BI Service (XMLA)** | Sistema externo (futuro) | Endpoint en la nube para datasets publicados, solo si hay licencia Premium/Fabric (Nivel B) |

### 2.2 Diagrama de casos de uso general

```mermaid
flowchart LR
    Usuario["🧑 Usuario<br/>(Analista/Estudiante)"]
    PBID["🖥️ Power BI Desktop"]
    LLM["☁️ Proveedor LLM<br/>(Gemini/DeepSeek/Claude)"]

    subgraph Sistema["PBI-Copiloto"]
        UC1(["Explorar y revisar<br/>el dataset"])
        UC2(["Limpiar datos<br/>(Power Query)"])
        UC3(["Crear tabla de fechas<br/>y relaciones"])
        UC4(["Generar medida DAX<br/>desde pregunta de negocio"])
        UC5(["Calcular segmentación<br/>RFM"])
        UC6(["Definir segmento<br/>'Premium' personalizado"])
        UC7(["Ejecutar clustering<br/>(opcional)"])
        UC8(["Generar reglas de<br/>recomendación por segmento"])
        UC9(["Calcular métricas de<br/>evaluación de recomendaciones"])
        UC10(["Proponer estructura<br/>de dashboard"])
        UC11(["Crear visualizaciones"])
        UC12(["Consultar modo profesor<br/>(conceptos del curso)"])
        UC13(["Generar quiz"])
        UC14(["Revisar y confirmar<br/>cambio antes de aplicar"])
        UC15(["Deshacer cambio aplicado"])
        UC16(["Consultar panel<br/>de consumo de cuota"])
        UC17(["Enrutar consulta al<br/>proveedor LLM más barato"])
    end

    Usuario --> UC1
    Usuario --> UC2
    Usuario --> UC3
    Usuario --> UC4
    Usuario --> UC5
    Usuario --> UC6
    Usuario --> UC7
    Usuario --> UC8
    Usuario --> UC9
    Usuario --> UC10
    Usuario --> UC11
    Usuario --> UC12
    Usuario --> UC13
    Usuario --> UC14
    Usuario --> UC15
    Usuario --> UC16

    UC4 -.->|incluye| UC17
    UC6 -.->|incluye| UC17
    UC8 -.->|incluye| UC17
    UC12 -.->|puede evitar| UC17

    UC1 --> PBID
    UC3 --> PBID
    UC4 --> PBID
    UC5 --> PBID
    UC6 --> PBID
    UC8 --> PBID
    UC11 --> PBID
    UC17 --> LLM
```

*Nota: las relaciones marcadas con línea punteada representan `<<include>>` (UC17 es invocado internamente por varios casos de uso que requieren razonamiento, según el flujo anti-fuga de tokens del SRS sección 7).*

### 2.3 Especificación de casos de uso clave

**CU-04 — Generar medida DAX desde pregunta de negocio** (RF-08, RF-09, RF-10, RF-27)

| Campo | Detalle |
|---|---|
| Actor principal | Usuario |
| Precondición | El dataset ya fue cargado y explorado (CU-01) |
| Flujo principal | 1. Usuario formula una pregunta de negocio en lenguaje natural.<br>2. El Agente clasifica el mensaje y recupera contexto de la base de conocimiento.<br>3. El Agente genera el código DAX (medida o columna calculada, según corresponda).<br>4. El Agente muestra el código y solicita confirmación (CU-14).<br>5. Tras confirmar, se aplica (Nivel A) o se entrega para copiar/pegar (Nivel C). |
| Flujo alterno | Si la pregunta ya está en la caché semántica, se responde sin generar código nuevo. |
| Postcondición | Existe una medida/columna nueva en el modelo, registrada en el historial de cambios. |

**CU-06 — Definir segmento "Premium" personalizado** (RF-12, RF-14)

| Campo | Detalle |
|---|---|
| Actor principal | Usuario |
| Precondición | El modelo RFM ya fue calculado (CU-05) |
| Flujo principal | 1. Usuario redefine el umbral en lenguaje natural (p. ej. "gastó más de $1000 y compró en los últimos 30 días").<br>2. El Motor de Reglas de Negocio traduce el criterio a una regla `SWITCH(TRUE(), …)`.<br>3. Se muestra la regla y se solicita confirmación (CU-14). |
| Postcondición | Columna calculada "Segmento Premium" actualizada según el nuevo criterio. |

**CU-14 — Revisar y confirmar cambio antes de aplicar** (RF-27)

| Campo | Detalle |
|---|---|
| Actor principal | Usuario |
| Descripción | Caso de uso transversal: todo cambio que el Agente proponga sobre el modelo real (medida, columna, relación, regla) pasa obligatoriamente por este paso antes de escribirse. |
| Postcondición alterna | Si el usuario rechaza, el cambio se descarta y no se registra en el historial como aplicado. |

**CU-17 — Enrutar consulta al proveedor LLM más barato** (RF-21 a RF-25)

| Campo | Detalle |
|---|---|
| Actor principal | Sistema (invocado internamente) |
| Descripción | Clasifica el mensaje entrante y decide si responde sin LLM, con caché/RAG local, o llamando a Gemini → DeepSeek → proveedor de última instancia, en ese orden. |
| Postcondición | Toda respuesta nueva generada por LLM queda disponible como candidata de caché (RF-25). |

---

## 3. Diagrama de Clases

### 3.1 Diagrama general

```mermaid
classDiagram
    class InterfazChat {
        +enviarMensaje(texto: String)
        +mostrarRespuesta(resp: Respuesta)
        +mostrarPanelConsumo() PanelConsumo
    }

    class Orquestador {
        -sesionActual: SesionChat
        +procesarMensaje(mensaje: String) Respuesta
        +generarPanelConsumo() PanelConsumo
    }

    class ClasificadorIntencion {
        +clasificar(mensaje: String) Categoria
    }

    class CacheSemantico {
        +buscar(embedding: Vector) RespuestaCache
        +guardar(pregunta: String, respuesta: String)
    }

    class BaseConocimientoRAG {
        +indexarDocumento(doc: Documento)
        +recuperarFragmentos(consulta: String) List~Fragmento~
    }

    class SelectorProveedorLLM {
        +proveedorDisponible() ProveedorLLM
    }

    class ProveedorLLM {
        <<interface>>
        +generar(prompt: String) String
    }

    class Gemini
    class DeepSeek
    class Claude

    class ContadorUso {
        +registrarUso(proveedor: String, tokensIn: int, tokensOut: int)
        +cuotaRestante(proveedor: String) int
        +reiniciarCicloDiario()
    }

    class ConectorPowerBI {
        <<interface>>
        +listarTablas() List~Tabla~
        +crearMedida(dax: String)
        +crearColumnaCalculada(dax: String)
        +crearRelacion(tablaA: Tabla, tablaB: Tabla, tipo: String)
        +crearTablaFechas()
    }

    class ConectorNivelA {
        +conectarPuertoLocal()
    }
    class ConectorNivelC {
        +generarInstruccionesPasoAPaso()
    }

    class GeneradorDAX {
        +generarMedida(pregunta: String, contexto: List~Fragmento~) CodigoDAX
        +generarColumnaCalculada(pregunta: String) CodigoDAX
    }

    class MotorReglasNegocio {
        +generarReglaSegmentoPremium(criterios: String) CodigoDAX
        +generarReglaRecomendacion(segmento: Segmento) CodigoDAX
    }

    class ModeloRFM {
        +calcularRecencia(cliente: Cliente)
        +calcularFrecuencia(cliente: Cliente)
        +calcularValorMonetario(cliente: Cliente)
        +clasificarSegmento(cliente: Cliente) Segmento
    }

    class HistorialCambios {
        +registrarCambio(cambio: CambioModelo)
        +deshacer(idCambio: int)
        +listarCambios() List~CambioModelo~
    }

    class CambioModelo {
        +id: int
        +tipo: String
        +codigoDAX: String
        +estado: String
        +fecha: DateTime
    }

    class Segmento {
        +nombre: String
        +reglas: String
    }

    class Cliente {
        +id: String
        +recencia: int
        +frecuencia: int
        +valorMonetario: Decimal
        +segmento: Segmento
    }

    InterfazChat --> Orquestador
    Orquestador --> ClasificadorIntencion
    Orquestador --> CacheSemantico
    Orquestador --> BaseConocimientoRAG
    Orquestador --> SelectorProveedorLLM
    Orquestador --> ContadorUso
    Orquestador --> GeneradorDAX
    Orquestador --> MotorReglasNegocio
    Orquestador --> ConectorPowerBI
    SelectorProveedorLLM --> ProveedorLLM
    ProveedorLLM <|.. Gemini
    ProveedorLLM <|.. DeepSeek
    ProveedorLLM <|.. Claude
    GeneradorDAX --> ProveedorLLM
    GeneradorDAX --> BaseConocimientoRAG
    MotorReglasNegocio --> ProveedorLLM
    MotorReglasNegocio --> ModeloRFM
    ModeloRFM --> Cliente
    Cliente --> Segmento
    ConectorPowerBI <|.. ConectorNivelA
    ConectorPowerBI <|.. ConectorNivelC
    ConectorPowerBI --> HistorialCambios
    HistorialCambios --> CambioModelo
```

### 3.2 Descripción de clases principales

| Clase | Responsabilidad | RF relacionados |
|---|---|---|
| `Orquestador` | Punto central: recibe el mensaje, coordina clasificación, caché, RAG, generación y aplicación de cambios | RF-21 a RF-26 |
| `ClasificadorIntencion` | Determina si el mensaje está fuera de alcance, cubierto por caché/RAG, o requiere LLM | RF-21 |
| `CacheSemantico` | Almacena preguntas/respuestas indexadas por embeddings para evitar llamadas repetidas al LLM | RF-25 |
| `BaseConocimientoRAG` | Indexa y recupera fragmentos del curso (y documentación adicional del usuario) | RF-19, sección 8 SRS |
| `SelectorProveedorLLM` / `ProveedorLLM` | Decide y abstrae qué proveedor (Gemini/DeepSeek/Claude) atiende la solicitud | RF-23, RF-24 |
| `ContadorUso` | Lleva la cuenta de solicitudes/tokens por proveedor y día | RF-24, RF-26 |
| `ConectorPowerBI` (+ `ConectorNivelA`/`ConectorNivelC`) | Abstrae la escritura sobre el modelo de Power BI, con implementación distinta según el nivel disponible | RF-01, RF-05, RF-06, RF-18 |
| `GeneradorDAX` | Traduce preguntas de negocio a medidas/columnas DAX ejecutables | RF-08, RF-09 |
| `MotorReglasNegocio` | Genera reglas `SWITCH`/`IF` para segmentos y recomendaciones | RF-12, RF-14, RF-15 |
| `ModeloRFM` | Calcula Recencia/Frecuencia/Valor Monetario y clasifica clientes | RF-11 |
| `HistorialCambios` / `CambioModelo` | Registra cada cambio aplicado y permite deshacerlo | RF-27, RF-28 |

---

## 4. Diagramas de Secuencia

### 4.1 SEC-01 — Enrutamiento anti-fuga de tokens (RF-21 a RF-25)

```mermaid
sequenceDiagram
    actor Usuario
    participant Chat as Interfaz de Chat
    participant Orq as Orquestador
    participant Clas as Clasificador de Intención
    participant Cache as Caché Semántico
    participant Contador as Contador de Uso
    participant Gemini
    participant DeepSeek

    Usuario->>Chat: Escribe mensaje
    Chat->>Orq: procesarMensaje(mensaje)
    Orq->>Clas: clasificar(mensaje)
    Clas-->>Orq: categoría

    alt Fuera de alcance
        Orq-->>Chat: respuesta predeterminada (0 tokens)
    else Cubierto por caché/RAG
        Orq->>Cache: buscar(embedding)
        Cache-->>Orq: respuesta cacheada
        Orq-->>Chat: respuesta local (0 tokens)
    else Requiere LLM
        Orq->>Contador: ¿cuota disponible en Gemini?
        alt Gemini con cuota
            Orq->>Gemini: generar(prompt)
            Gemini-->>Orq: respuesta
        else Gemini agotado
            Orq->>Contador: ¿saldo disponible en DeepSeek?
            Orq->>DeepSeek: generar(prompt)
            DeepSeek-->>Orq: respuesta
        end
        Orq->>Cache: guardar(pregunta, respuesta)
        Orq->>Contador: registrarUso(proveedor, tokens)
        Orq-->>Chat: respuesta generada
    end
    Chat-->>Usuario: Muestra respuesta
```

### 4.2 SEC-02 — Generación y aplicación de una medida DAX con confirmación (RF-08, RF-27, RF-28)

```mermaid
sequenceDiagram
    actor Usuario
    participant Chat as Interfaz de Chat
    participant Orq as Orquestador
    participant RAG as Base de Conocimiento
    participant Gen as Generador DAX
    participant LLM as Proveedor LLM
    participant Conn as Conector Power BI
    participant Hist as Historial de Cambios
    participant PBI as Power BI Desktop

    Usuario->>Chat: "Quiero una medida de ventas totales por categoría"
    Chat->>Orq: procesarMensaje(...)
    Orq->>RAG: recuperarFragmentos(consulta)
    RAG-->>Orq: fragmentos relevantes
    Orq->>Gen: generarMedida(pregunta, fragmentos)
    Gen->>LLM: generar(prompt + contexto)
    LLM-->>Gen: código DAX propuesto
    Gen-->>Orq: medida DAX propuesta
    Orq-->>Chat: Muestra código + solicita confirmación
    Chat-->>Usuario: ¿Aplicar este cambio?
    Usuario->>Chat: Confirmar
    Chat->>Conn: aplicarMedida(dax)

    alt Nivel A (conexión en vivo)
        Conn->>PBI: TMSL — CREATE MEASURE
        PBI-->>Conn: OK
    else Nivel C (modo asistido)
        Conn-->>Chat: Instrucciones paso a paso para pegar el DAX
    end

    Conn->>Hist: registrarCambio(medida, estado=Aplicado)
    Conn-->>Chat: Confirmación de aplicación
    Chat-->>Usuario: "Medida creada correctamente"
```

### 4.3 SEC-03 — Segmentación RFM y definición del segmento Premium (RF-11, RF-12, RF-14)

```mermaid
sequenceDiagram
    actor Usuario
    participant Chat as Interfaz de Chat
    participant Orq as Orquestador
    participant RFM as Modelo RFM
    participant Motor as Motor de Reglas de Negocio
    participant LLM as Proveedor LLM
    participant Conn as Conector Power BI

    Usuario->>Chat: "Segmenta a mis clientes premium: gastó más de $1000 y compró en los últimos 30 días"
    Chat->>Orq: procesarMensaje(...)
    Orq->>RFM: calcularRecencia/Frecuencia/ValorMonetario(clientes)
    RFM-->>Orq: valores RFM por cliente
    Orq->>Motor: generarReglaSegmentoPremium(criterios)
    Motor->>LLM: traducir criterios a SWITCH(TRUE(), ...)
    LLM-->>Motor: regla DAX
    Motor-->>Orq: columna calculada "Segmento Premium"
    Orq-->>Chat: Muestra regla + solicita confirmación
    Chat-->>Usuario: ¿Aplicar segmentación?
    Usuario->>Chat: Confirmar
    Chat->>Conn: crearColumnaCalculada(regla)
    Conn-->>Chat: Segmentación aplicada
```

### 4.4 SEC-04 — Motor de reglas de recomendación por segmento (RF-15, RF-16)

```mermaid
sequenceDiagram
    actor Usuario
    participant Chat as Interfaz de Chat
    participant Orq as Orquestador
    participant Motor as Motor de Reglas de Negocio
    participant Conn as Conector Power BI

    Usuario->>Chat: "Genera reglas de recomendación por segmento"
    Chat->>Orq: procesarMensaje(...)
    Orq->>Motor: generarReglaRecomendacion(segmentos existentes)
    Motor-->>Orq: reglas SWITCH por segmento<br/>(Premium → productos premium, etc.)
    Orq-->>Chat: Muestra reglas + solicita confirmación
    Usuario->>Chat: Confirmar
    Chat->>Conn: crearColumnaCalculada(reglaRecomendacion)
    Conn-->>Chat: Reglas aplicadas
    Chat-->>Usuario: "Reglas de recomendación creadas"
```

---

## 5. Diagramas de Actividades

### 5.1 ACT-01 — Flujo de decisión anti-fuga de tokens (RF-21 a RF-25)

```mermaid
flowchart TD
    Start([Inicio: mensaje del usuario]) --> D1{¿Fuera de alcance?}
    D1 -- Sí --> A1[Responder con mensaje<br/>predeterminado — 0 tokens]
    D1 -- No --> D2{¿Cubierto por caché<br/>semántica o RAG local?}
    D2 -- Sí --> A2[Responder desde caché/RAG<br/>— 0 tokens]
    D2 -- No --> D3{¿Gemini tiene<br/>cuota disponible?}
    D3 -- Sí --> A3[Llamar a Gemini]
    D3 -- No --> D4{¿DeepSeek tiene<br/>saldo disponible?}
    D4 -- Sí --> A4[Llamar a DeepSeek]
    D4 -- No --> D5{¿Hay proveedor de<br/>última instancia configurado?}
    D5 -- Sí --> A5[Llamar a ese proveedor]
    D5 -- No --> A6[Informar cuota agotada<br/>y esperar reinicio/recarga]
    A3 --> A7[Guardar respuesta<br/>en caché semántica]
    A4 --> A7
    A5 --> A7
    A7 --> End([Fin])
    A1 --> End
    A2 --> End
    A6 --> End
```

### 5.2 ACT-02 — Ciclo de revisión y aplicación de cambios (RF-27, RF-28)

```mermaid
flowchart TD
    Start([El Agente propone un<br/>cambio DAX/M]) --> Show[Mostrar código generado<br/>al usuario]
    Show --> Review{Usuario revisa<br/>el código}
    Review -- Aprueba --> Level{¿Qué nivel de conexión<br/>está disponible?}
    Review -- Rechaza --> Discard[Descartar propuesta]
    Level -- Nivel A --> Apply[Aplicar automáticamente<br/>vía TOM/AMO]
    Level -- Nivel C --> Instructions[Entregar instrucciones<br/>paso a paso]
    Apply --> Log[Registrar en el<br/>historial de cambios]
    Instructions --> Log
    Log --> End([Fin])
    Discard --> End
```

---

## 6. Diagrama de Estados

### 6.1 Ciclo de vida de un "Cambio propuesto al modelo" (RF-27, RF-28)

```mermaid
stateDiagram-v2
    [*] --> Propuesto: Agente genera código DAX/M
    Propuesto --> EnRevision: Se muestra al usuario
    EnRevision --> Rechazado: Usuario rechaza
    EnRevision --> Confirmado: Usuario confirma
    Confirmado --> Aplicado: Conector escribe el cambio
    Aplicado --> Deshecho: Usuario solicita deshacer
    Deshecho --> [*]
    Rechazado --> [*]
    Aplicado --> [*]
```

---

## 7. Diagrama de Componentes

```mermaid
flowchart TB
    subgraph UI["Interfaz de Chat"]
        Chat[Chat conversacional]
        Panel[Panel de consumo de cuota]
    end

    subgraph Core["Orquestador / Router"]
        Orq[Orquestador]
        Clas[Clasificador de Intención]
        Sel[Selector de Proveedor LLM]
        Cont[Contador de Uso]
    end

    subgraph Know["Conocimiento"]
        Cache[Caché Semántico]
        RAG[Base de Conocimiento RAG]
    end

    subgraph Gen["Generación"]
        DAXGen[Generador DAX/M]
        Motor[Motor de Reglas de Negocio]
        RFM[Modelo RFM]
    end

    subgraph LLMs["Proveedores LLM externos"]
        Gemini[(Gemini API)]
        DeepSeek[(DeepSeek API)]
        ClaudeAPI[(Claude API — opcional)]
    end

    subgraph Conn["Conector Power BI"]
        NivelA[Nivel A: TOM/AMO en vivo]
        NivelB[Nivel B: XMLA endpoint — futuro]
        NivelC[Nivel C: Modo asistido]
        Hist[Historial de Cambios]
    end

    Chat --> Orq
    Panel --> Cont
    Orq --> Clas
    Orq --> Sel
    Orq --> Cont
    Orq --> Cache
    Orq --> RAG
    Orq --> DAXGen
    Orq --> Motor
    Sel --> Gemini
    Sel --> DeepSeek
    Sel --> ClaudeAPI
    DAXGen --> RAG
    DAXGen --> Sel
    Motor --> RFM
    Motor --> Sel
    Orq --> NivelA
    Orq --> NivelC
    NivelA --> Hist
    NivelC --> Hist
    NivelA -.->|extensión futura| NivelB
```

---

## 8. Diagrama de Despliegue

```mermaid
flowchart TB
    subgraph Windows["Equipo del usuario (Windows)"]
        subgraph PBID["Proceso: Power BI Desktop"]
            AS[(Analysis Services local<br/>puerto dinámico)]
        end
        subgraph Agent["Proceso: PBI-Copiloto — Python"]
            OrqD[Orquestador]
            CacheD[(Caché Semántico local)]
            VDB[(Base vectorial local<br/>Chroma / FAISS)]
            ContD[(Contador de Uso local)]
        end
        Files[(Archivo fuente<br/>Excel / CSV / SQL)]
    end

    subgraph Cloud["Servicios en la nube"]
        GeminiSrv[[Gemini API<br/>Google AI Studio]]
        DeepSeekSrv[[DeepSeek API]]
        ClaudeSrv[[Claude API — opcional]]
        PBIService[[Power BI Service<br/>XMLA endpoint — futuro]]
    end

    OrqD <-->|TOM/AMO vía puerto local| AS
    OrqD --> CacheD
    OrqD --> VDB
    OrqD --> ContD
    OrqD -->|modo asistido| Files
    OrqD -->|HTTPS REST| GeminiSrv
    OrqD -->|HTTPS REST| DeepSeekSrv
    OrqD -.->|HTTPS REST, opcional| ClaudeSrv
    AS -.->|Fase 3, requiere Premium/Fabric| PBIService
```

*Nota: la restricción de plataforma (Windows) aplica solo al proceso de Power BI Desktop y a la conexión Nivel A (ver SRS 5.8); el proceso del Agente en sí es multiplataforma.*

---

## 9. Modelo de Datos

### 9.1 Modelo de datos de dominio — esquema estrella de Power BI (Retail)

Este es el modelo sobre el que opera el Agente cuando ejecuta RF-05, RF-06 y RF-11 (tabla de fechas, relaciones, RFM), tal como lo describe la base de conocimiento del curso.

```mermaid
erDiagram
    DIM_CLIENTE ||--o{ FACT_VENTAS : realiza
    DIM_PRODUCTO ||--o{ FACT_VENTAS : incluye
    DIM_FECHA ||--o{ FACT_VENTAS : ocurre_en

    DIM_CLIENTE {
        string id_cliente PK
        string nombre
        string ciudad
        string tipo_cliente
        int recencia
        int frecuencia
        decimal valor_monetario
        string segmento_rfm
        string segmento_premium
    }

    DIM_PRODUCTO {
        string id_producto PK
        string nombre
        string categoria
        decimal precio
        decimal margen
    }

    DIM_FECHA {
        date fecha PK
        int anio
        int mes
        string nombre_mes
        int trimestre
    }

    FACT_VENTAS {
        string id_venta PK
        string id_cliente FK
        string id_producto FK
        date fecha FK
        int cantidad
        decimal total
        string metodo_pago
        string recomendacion_asignada
    }
```

### 9.2 Modelo de datos interno del Agente (persistencia propia)

Este modelo soporta la caché semántica, la base de conocimiento indexada, el contador de uso y el historial de cambios (RF-24, RF-25, RF-27, RF-28).

```mermaid
erDiagram
    SESION_CHAT ||--o{ MENSAJE : contiene
    MENSAJE }o--|| CACHE_SEMANTICO : puede_coincidir_con
    DOCUMENTO_KB ||--o{ FRAGMENTO_KB : se_divide_en
    SESION_CHAT ||--o{ CAMBIO_MODELO : origina
    CAMBIO_MODELO ||--o{ HISTORIAL_CAMBIOS : registrado_en

    SESION_CHAT {
        int id PK
        datetime fecha_inicio
        string usuario
    }

    MENSAJE {
        int id PK
        int sesion_id FK
        string texto
        string categoria
        string proveedor_usado
        int tokens_usados
        datetime timestamp
    }

    CACHE_SEMANTICO {
        int id PK
        vector embedding
        string pregunta
        string respuesta
        int veces_reutilizado
        datetime fecha_creacion
    }

    DOCUMENTO_KB {
        int id PK
        string titulo
        string fuente
        datetime fecha_indexado
    }

    FRAGMENTO_KB {
        int id PK
        int documento_id FK
        string texto
        vector embedding
        int numero_leccion
    }

    CONTADOR_USO {
        int id PK
        string proveedor
        date fecha
        int solicitudes
        int tokens_entrada
        int tokens_salida
    }

    CAMBIO_MODELO {
        int id PK
        int sesion_id FK
        string tipo_cambio
        string codigo_generado
        string estado
        datetime fecha
    }

    HISTORIAL_CAMBIOS {
        int id PK
        int cambio_id FK
        string accion
        datetime fecha
    }
```

---

## 10. Matriz de trazabilidad (RF → elemento del modelo)

| RF | Descripción breve | Casos de uso | Clases / componentes | Diagramas de comportamiento |
|---|---|---|---|---|
| RF-01, RF-02 | Conectarse al dataset, detectar tipos y faltantes | CU-01 | `ConectorPowerBI` | — |
| RF-03, RF-04 | Detectar y limpiar problemas de calidad | CU-02 | `ConectorPowerBI`, `GeneradorDAX` (M) | — |
| RF-05, RF-06, RF-07 | Tabla de fechas y relaciones | CU-03 | `ConectorPowerBI` | — |
| RF-08, RF-09, RF-10 | Medidas/columnas DAX desde lenguaje natural | CU-04 | `GeneradorDAX`, `BaseConocimientoRAG` | SEC-02, ACT-02 |
| RF-11 | Modelo RFM | CU-05 | `ModeloRFM` | SEC-03 |
| RF-12, RF-14 | Segmento Premium configurable | CU-06 | `MotorReglasNegocio`, `ModeloRFM` | SEC-03 |
| RF-13 | Clustering opcional | CU-07 | *(fuera del modelo actual — extensión Fase 3)* | — |
| RF-15 | Reglas de recomendación por segmento | CU-08 | `MotorReglasNegocio` | SEC-04 |
| RF-16 | Métricas de evaluación de recomendaciones | CU-09 | `ModeloRFM`, dominio `FACT_VENTAS` | — |
| RF-17, RF-18 | Estructura y creación de dashboard | CU-10, CU-11 | `ConectorPowerBI` | — |
| RF-19, RF-20 | Modo profesor y quiz | CU-12, CU-13 | `BaseConocimientoRAG` | SEC-01 (rama caché/RAG) |
| RF-21 a RF-25 | Enrutamiento anti-fuga de tokens | CU-17 | `Orquestador`, `ClasificadorIntencion`, `CacheSemantico`, `SelectorProveedorLLM`, `ContadorUso` | SEC-01, ACT-01 |
| RF-26 | Panel de consumo | CU-16 | `ContadorUso` | — |
| RF-27 | Revisar y confirmar antes de aplicar | CU-14 | `HistorialCambios`, `CambioModelo` | SEC-02, ACT-02, Estados (6.1) |
| RF-28 | Deshacer cambio | CU-15 | `HistorialCambios` | Estados (6.1) |

---

## 11. Conclusiones y próximos pasos

Este modelo cubre de forma consistente el MVP y la Fase 1 del SRS. Quedan pendientes, a medida que avance el proyecto:

- **Refinar el diagrama de clases** una vez se decida el lenguaje/framework de implementación (el SRS propone Python, sección 3.2.1).
- **Detallar el Nivel B (XMLA)** cuando se aborde la Fase 3.
- **Modelar el subsistema de clustering (K-Means)** cuando se implemente RF-13, incluyendo su propio diagrama de actividades (ejecución de script Python/R dentro o fuera de Power Query).
- **Actualizar la matriz de trazabilidad** cada vez que el SRS incorpore nuevos requisitos, para mantener ambos documentos sincronizados como "documentos vivos".
