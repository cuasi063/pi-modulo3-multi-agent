# PI Modulo 3 - Sistema Multiagente (LangChain + Langfuse)

Proyecto de enrutamiento inteligente para consultas de clientes en **español** con tres dominios:
- `hr` (Recursos Humanos)
- `tech` (Soporte Tecnico)
- `finance` (Finanzas)

Incluye:
- Agente orquestador con clasificacion de intencion.
- Enrutamiento condicional a 3 agentes RAG especializados.
- Respuestas fundamentadas en colecciones documentales por dominio.
- Trazabilidad en Langfuse.
- Bonus: evaluator que registra score de calidad (1-10) en Langfuse.

## Estructura

```text
PI_Modulo3/
  data/
    hr_docs/
    tech_docs/
    finance_docs/
  outputs/
  scripts/
    fetch_spanish_docs.py
    build_vectorstores.py
    run_test_queries.py
  src/
    agents/
      orchestrator.py
      hr_agent.py
      tech_agent.py
      finance_agent.py
      base_rag_agent.py
    config.py
    data_pipeline.py
    evaluator.py
    multi_agent_system.py
    schemas.py
  test_queries.json
  requirements.txt
  .env.example
```

## Instalacion

1. Crear y activar entorno virtual.
2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

3. Crear archivo `.env` desde `.env.example` y completar claves.

## Ejecucion (orden recomendado en VS Code)
### Paso 0: Verificar estructura minima del entregable

```bash
python scripts/check_project_status.py
```

Salida esperada:
- Todos los checks de archivos requeridos en `[OK]`.
- Conteo de documentos por dominio y cantidad de consultas de prueba.

### Paso 1: Descargar documentos en español

```bash
python scripts/fetch_spanish_docs.py
```

Salida esperada:
- Mensajes `[OK]` por documento descargado.
- Archivo `outputs/source_index.json` con fuentes.

### Paso 2: Construir vector stores y chunks

```bash
python scripts/build_vectorstores.py
```

Salida esperada:
- JSON con `num_docs` y `num_chunks` por dominio.
- Cada dominio debe quedar con **>= 50 chunks**.

### Paso 3: Ejecutar consultas de prueba y guardar corridas

```bash
python scripts/run_test_queries.py
```

Salida esperada:
- Resumen con `total_runs`, `routing_hits` y `routing_accuracy`.
- Archivo `outputs/execution_runs.json` con minimo 10 ejecuciones.

## Formato de pruebas

`test_queries.json` contiene consultas en español con intención esperada.

`outputs/execution_runs.json` registra cada corrida con:
- `query`
- `expected_intent`
- `predicted_intent`
- `final_answer`
- `retrieved_docs`
- `langfuse_trace_id`
- `score_1_to_10`

## Integracion con Langfuse

Si `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_HOST` estan configurados:
- Se crea traza por ejecucion.
- Se registran eventos de routing y retrieval.
- El evaluator registra score 1-10 (bonus).

## Limitaciones conocidas

- La calidad depende de la calidad y cobertura de los documentos descargados.
- El score del evaluator es automatico (LLM-as-judge), no reemplaza revision humana.
- Sin claves validas de OpenAI/Langfuse no se pueden ejecutar respuestas reales ni trazas remotas.

