# Plan de desarrollo del informe final del Seminario Final

> Documento de trabajo. No forma parte de la entrega. Planifica la confección del informe final exigido por el Artículo 33 y el Anexo III de RCDCyT 228/17.
>
> Punto de partida: `resources/Propuesta_SeFi.md`.

---

## 1. Qué exige el reglamento

El **Anexo III** es obligatorio, a diferencia del Anexo II de la propuesta: *"En todos los casos deberá incluir"*. Once ítems.

El **Art. 37** convierte en obligatorios los ítems 7 y 8 —que el Anexo III marca como condicionales— porque el trabajo incluye código fuente, y agrega **"uso"** a instalación y configuración. El código fuente es parte de la entrega, no un anexo optativo.

Al haber declarado licencias libres (Art. 23), no aplica el Art. 39.

---

## 2. Inventario del material disponible

Estados: **A** existe y se reutiliza · **B** existe, hay que reescribirlo en registro académico · **C** hay que escribirlo · **D** hay que **medirlo o experimentarlo** antes de poder escribirlo.

| Ítem Anexo III | Fuente disponible | Estado |
|---|---|---|
| 1. Resumen | — | C |
| 2. Índices (contenido, figuras, tablas) | Se generan | C |
| 3. Introducción | §6 de la propuesta | B |
| 4. Desarrollo | Historial git (50 commits), 28 artefactos SDD, memorias engram, `AGENTS.md` | B |
| 5. Base teórica/conceptual | `docs/blockcerts-document-structure.md` (441), `docs/status-list-2021.md` (408), `docs/did-document-and-profile.md` (373), `MERKLE_PROOF.md` (292), §7 de la propuesta | B |
| 6. **Capítulos de resultados** | **Casi nada** | **D** |
| 7. Documentación de diseño de software | README §Arquitectura (253), §Diagramas de flujo (184), §API Definition (115), §Migraciones (46) | B |
| 8. Instalación, configuración y uso | README §Instalación (353), §Stack (66), §Testing (51) | B |
| 9. Conclusiones | — | C |
| 10. Referencias | §12 de la propuesta | A |
| 11. Anexos | Documentación técnica excedente | A/B |

**Lectura del inventario.** Los ítems 5, 7 y 8 —el volumen del documento— están sustancialmente escritos: hay que traducirlos de registro técnico a registro académico, no producirlos. El ítem 6 es el que no existe, y es precisamente el que el reglamento define como *"los datos que se construyeron en función de los objetivos planteados"*.

---

## 3. Los experimentos pendientes (categoría D)

Tienen tiempo de espera y condicionan el capítulo de resultados. **Empiezan primero.**

### E1 — Interoperabilidad cruzada (H1)

Verificar en ambos sentidos, con evidencia archivada:

- Un certificado emitido por `unq-cert-issuer` verificado por `cert-verifier-js` / `blockcerts-verifier` (los módulos upstream de la Fase 1).
- Un certificado emitido por el `cert-issuer` original verificado por `unq-cert-verifier`.

*Salida:* matriz emisor × verificador con resultado por paso, capturas y certificados de muestra como anexo.

### E2 — Viabilidad de BFA frente a Ethereum (H2)

El criterio de contrastación escrito en la propuesta pide contrastar **costo, latencia de confirmación y disponibilidad de consulta** entre BFA y Sepolia. Requiere emitir lotes equivalentes en ambas redes y medir.

*Salida:* tabla comparativa con tamaños de lote, tiempos de confirmación, costo por transacción y disponibilidad del RPC. Es el capítulo de resultados con mayor valor propio: nadie más lo publicó para credenciales académicas sobre BFA.

### E3 — Trazabilidad del proceso de desarrollo (H3)

El corpus existe pero no está analizado: 28 artefactos SDD, 50 commits, memorias engram, `AGENTS.md`, registro de convenciones.

*Salida:* trazado de decisiones de arquitectura desde su especificación hasta el código que la materializó, para una muestra de cambios estructurales. Cobertura de pruebas por servicio.

> **Advertencia de honestidad intelectual.** H3 afirma que el desarrollo asistido por agentes bajo dirección del desarrollador es viable. Si el análisis del corpus muestra fricciones, retrabajos o decisiones que se perdieron, eso **también es un resultado** y hay que reportarlo. Una hipótesis que solo puede confirmarse no es una hipótesis.

---

## 4. Estructura propuesta del documento

Mapeo contra los once ítems del Anexo III entre corchetes.

```
Portada  [Forma, Anexo III — consultar el error "Tecnicatura" con Dirección]
Resumen  [1]
Índices de contenido, figuras y tablas  [2]

Introducción  [3]
  Problemática · Importancia en el contexto actual · Objetivos

PARTE I — Marco teórico-conceptual  [5]
  1. Credenciales verificables y el modelo W3C
  2. Identidad del emisor: DID y did:web
  3. Integridad documental: canonicalización y hashing
  4. Anclaje por lotes: árboles de Merkle y blockchain
  5. Revocación de credenciales inmutables: StatusList2021
  6. Infraestructura de anclaje: Ethereum y Blockchain Federal Argentina

PARTE II — Desarrollo  [4]
  7.  El ecosistema Blockcerts original: puesta en marcha y containerización
  8.  Incompatibilidades encontradas y contribución upstream
  9.  Análisis crítico: por qué reimplementar
  10. Arquitectura de UNQ-Cert
  11. El pipeline de emisión
  12. El motor de verificación
  13. La implementación de la revocación
  14. La capa de operación institucional
  15. Metodología: desarrollo asistido por agentes con especificación previa

PARTE III — Resultados  [6]
  16. Interoperabilidad con el ecosistema Blockcerts        ← E1
  17. Anclaje en BFA: evaluación comparativa                ← E2
  18. Trazabilidad y sostenibilidad del proceso             ← E3

Conclusiones  [9]
Referencias bibliográficas  [10]

Anexos  [11]
  A. Documentación de diseño de software  [7 · Art. 37]
  B. Instalación, configuración y uso     [8 · Art. 37]
  C. Estructura del documento Blockcerts v3
  D. Formato de la prueba MerkleProof2019
  E. Certificados de muestra y evidencia de verificación
```

**Decisión de ubicación.** El Art. 37 permite que la documentación de diseño vaya *"en su cuerpo o en forma de anexos"*. La arquitectura conceptual va al cuerpo (cap. 10-14), porque es parte del argumento; la referencia detallada —endpoints, esquemas, migraciones— va a los anexos, para no interrumpir la lectura.

---

## 5. Fases de trabajo

| Fase | Contenido | Depende de |
|---|---|---|
| **0** | Cierre de la propuesta: Director, presentación, resolución | Respuesta de Dirección |
| **1** | **Experimentos E1, E2, E3** y archivo de evidencia | — (arranca ya) |
| **2** | Estructura fina, registro de escritura, plantilla del documento | — |
| **3** | Parte I — Marco teórico-conceptual | Fase 2 |
| **4** | Parte II — Desarrollo | Fase 2 |
| **5** | Parte III — Resultados | **Fase 1** |
| **6** | Anexos A y B (diseño, instalación/configuración/uso) | Fase 2 |
| **7** | Resumen, Introducción, Conclusiones, Índices | Fases 3-6 |
| **8** | Forma, PDF, entrega digital, nota de jurados | Fase 7 |

Dos observaciones sobre el orden:

- **La Fase 1 no espera a la Fase 0.** Los experimentos pueden correrse mientras se define la dirección. Es el trabajo con mayor tiempo de espera.
- **Resumen, Introducción y Conclusiones se escriben al final**, aunque encabecen el documento. Antes de tener los resultados no se sabe qué se está introduciendo ni qué se concluye.

---

## 6. Trabajo con tiempo de espera, en paralelo

- **Jurado (Art. 35).** Tres integrantes: dos de la UNQ —al menos uno de la Licenciatura en Informática— y uno externo de trayectoria reconocida. Ni el Director, ni el Codirector, ni la Directora de Carrera pueden integrarlo. Conviene ir pensando nombres desde ahora.
- **Portada.** El modelo del Anexo III dice *"Tecnicatura Universitaria en Programación Informática"*. Es un error de copiado en la resolución. Consultarlo con Dirección antes de imprimir.
- **Diagramas.** Los diagramas ASCII del repo sirven para leer en terminal, no para un documento impreso A4. Hay que rehacerlos como imágenes vectoriales.

---

## 7. Herramientas

| Herramienta | Uso | Cuándo |
|---|---|---|
| `archify` | Diagramas de arquitectura, secuencia del pipeline y grafo de pasos de verificación, exportables para impresión | Fases 3-6 |
| `cognitive-doc-design` | Progresión y legibilidad de los capítulos | Fase 2 |
| `skill-creator` | Skill propia del proyecto que fije registro, estructura de capítulo y origen de la evidencia | **Después** del primer capítulo, no antes |

La skill propia se difiere deliberadamente: crearla ahora sería codificar suposiciones sobre un patrón que todavía no observamos. Se destila del primer capítulo escrito.

---

## 8. Riesgos

| Riesgo | Mitigación |
|---|---|
| Que el documento derive en un manual del sistema | La Parte III es el ancla académica. Si un capítulo no aporta evidencia ni argumento, va a anexo |
| Que los experimentos no lleguen a tiempo | Son la Fase 1, antes que toda la escritura |
| Que H3 no se sostenga | Reportar el resultado negativo, que también es resultado |
| Que H1 y H2 parezcan contradecirse | No se contradicen: describen despliegues distintos. Anclar en BFA conviene operativamente pero hoy impide la verificación por herramientas estándar. Declarar la disyuntiva y la vía para eliminarla (contribuciones upstream identificadas) |
| Que el volumen técnico existente arrastre el registro | Los ítems 5, 7 y 8 son estado **B**: reescritura, no copiado |
| Que los plazos del Art. 11 corran antes de tiempo | Los 6-12 meses cuentan desde la resolución del Consejo, no desde la presentación |
