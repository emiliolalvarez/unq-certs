# Certificados de muestra y evidencia de verificación

> Acervo de evidencia sobre el que se apoya la Parte III. Toda afirmación cuantitativa de esos capítulos remite a alguno de estos archivos.

El Artículo 37 del reglamento hace del código fuente parte de la entrega digital, no un anexo optativo. Este anexo indica qué se entrega además del código y dónde encontrarlo.

## Evidencia de interoperabilidad

Sostiene el capítulo 16.

| Artefacto | Qué documenta |
|:----------------------------------------|:-----------------------------------------------------|
| `upstream_por_nuestro_verificador.json` | Primer resultado: el verificador propio rechaza un certificado ajeno legítimo |
| `upstream_skip.json` | Resultado tras incorporar la semántica de omisión |
| `upstream_tras_correccion.json` | Resultado contra el servicio ya desplegado |
| `upstream_prueba_fiel.json` | Verificación sin salvedades, con el entorno reconstruido |
| `backup/` | Configuración y documentos de identidad respaldados antes de reconstruir el entorno, y restaurados al terminar |

: Informes de verificación de la dirección A, en `resources/e1/`.

```{=typst}
<tbl-e-e1>
```

Los cuatro informes son la misma verificación en cuatro estados sucesivos del sistema, y conviene leerlos en ese orden: muestran el recorrido desde el rechazo inicial hasta la verificación completa.

Los certificados de la dirección B —el anterior y el posterior a las correcciones, que el capítulo 16 contrasta— se identifican en el cuerpo por su identificador y están anclados en una red pública de prueba, de modo que **cualquiera puede consultar su transacción de anclaje sin acceso a infraestructura propia**.

## Evidencia de anclaje y medición

Sostiene el capítulo 17.

| Artefacto | Qué contiene |
|:--------------------------------|:---------------------------------------------------|
| `mediciones.csv` | Campaña completa sobre la red federada: 20 corridas |
| `mediciones_sepolia.csv` | Campaña sobre la red pública, primer proveedor |
| `mediciones_sepolia_infura.csv` | Campaña sobre la red pública, segundo proveedor |
| `disponibilidad.csv` | 200 consultas consecutivas al nodo institucional |
| `prueba_gas.csv`, `prueba_sepolia.csv`, `prueba_infura.csv` | Pruebas de humo previas a cada campaña |
| `validacion.csv` | Validación del instrumento de medición |
| `campana_*.log` | Registro de ejecución de cada campaña |
| `config_bfa.yml.bak` | Configuración exacta bajo la que se midió |

: Mediciones y registros, en `resources/e2/`.

```{=typst}
<tbl-e-e2>
```

Cada fila de los archivos de medición registra la red, el identificador de cadena, el tamaño de lote, la repetición, el gas consumido, el precio efectivo, los tres tiempos que el capítulo 17 distingue, **los dos parámetros del consumidor** y la revisión del código con la que se midió.

Los dos parámetros del consumidor están ahí por el defecto de instrumentación que el capítulo 17 relata: sin ellos no se puede distinguir el tiempo de la red del tiempo de espera de la cola, y una campaña entera quedaría sin interpretación posible. Registrar la revisión del código responde a lo mismo: una medición sin la versión de lo medido no es reproducible.

| Artefacto | Qué documenta |
|:----------------------------------|:---------------------------------------------|
| `bfa_verificacion.json` | Ciclo completo sobre la red federada: válido, quince pasos |
| `bfa_verificacion_revocado.json` | El mismo certificado tras revocarlo: inválido |

: Verificación de extremo a extremo, en `resources/e2/verificaciones/`.

```{=typst}
<tbl-e-verificaciones>
```

Ese par es el que cierra el criterio de contrastación de la segunda hipótesis, que exige completar el ciclo de emisión, anclaje, consulta y verificación. El segundo archivo documenta además el comportamiento del grafo de verificación ante una credencial revocada, que es donde el capítulo 12 localiza su deuda conocida.

## Corpus del proceso de desarrollo

Sostiene el capítulo 18, y no es un directorio sino el repositorio mismo: 342 commits, 28 artefactos de especificación repartidos en tres ciclos completos y dos especificaciones vigentes, los archivos de reglas de proyecto, y las baterías de prueba de cada servicio.

Se entrega con el código, y de hecho **es** el código: el argumento del capítulo 18 es precisamente que la trazabilidad debe poder verificarse sobre el repositorio y no sobre un registro externo.

## Las figuras

Las cinco figuras del informe **no se dibujaron a mano**: las generan dos programas incluidos en el código, que las derivan de los archivos de medición y de la descripción del sistema. Ninguna tiene un número escrito directamente.

Eso las hace reproducibles y verificables: quien quiera comprobar una figura puede regenerarla desde los mismos datos, y una remedición las redibuja sin intervención.
