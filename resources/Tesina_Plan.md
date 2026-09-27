# Plan de desarrollo del informe final del Seminario Final

> Documento de trabajo. No forma parte de la entrega. Planifica la confección del informe final exigido por el Artículo 33 y el Anexo III de RCDCyT 228/17.
>
> Punto de partida: `resources/Propuesta_SeFi.md`.

---

## 0. Estado — actualizado 2026-09-26

| Fase | Estado |
|---|---|
| **0** · Cierre de la propuesta | ⏳ **Bloqueada** — esperando respuesta de Dirección sobre el Director |
| **1** · Experimentos y evidencia | ✅ **Completa** — E1, E2 y E3 cerrados y documentados |
| **2** · Estructura fina y plantilla | ✅ **Completa** — el documento compila en `resources/tesina/` |
| **5** · Parte III — Resultados | ✅ **Completa** — capítulos 16, 17 y 18 escritos |
| **3** · Parte I — Marco teórico-conceptual | ✅ **Completa** — los 6 capítulos escritos |
| **4** · Parte II — Desarrollo | ✅ **Completa** — los 9 capítulos escritos |
| **6** · Anexos A a E | ✅ **Completa** |
| **7** · Resumen, Introducción, Conclusiones | ✅ **Completa** |
| **8** · Forma y entrega | ✅ **Completa** — solo restan tres marcadores que no dependen de la escritura |

**Lo producido en la Fase 1**

| Experimento | Hipótesis | Resultado | Informe |
|---|---|---|---|
| **E1** · Interoperabilidad | H1 | **Confirmada en ambas direcciones.** Cinco defectos encontrados y corregidos, uno de ellos una vulnerabilidad | `E1_interoperabilidad.md` |
| **E2** · BFA frente a Sepolia | H2 | **Confirmada con matiz.** Costo equivalente, BFA más previsible; pero anclar en BFA cuesta interoperabilidad | `E2_protocolo.md` |
| **E3** · Trazabilidad del proceso | H3 | **Confirmada con dos calificaciones**: git no prueba precedencia, y el proceso no detecta defectos entre servicios | `E3_trazabilidad.md` |

Evidencia archivada y versionada: 8 CSV de mediciones, 6 reportes de verificación, 5 logs de campaña.

**Lo producido en la Fase 2**

El documento vive en `resources/tesina/` y compila a PDF con `./build.sh`. Quedaron resueltas la forma exigida por el Anexo III —A4, hojas numeradas, portada del modelo, índices de contenido, figuras y tablas—, la estructura fina de los 18 capítulos y los 5 anexos, el registro de escritura (`ESTILO.md`) y la bibliografía.

Cada sección sin escribir lleva una nota que dice qué va ahí y de dónde sale el material, de modo que el PDF muestra en todo momento lo escrito y lo que falta. El avance se mide contando esas notas:

```bash
grep -rho '^> \*\*Pendiente' resources/tesina/cuerpo | wc -l
```

Punto de partida: **122**. Hoy: **0**.

**El documento está terminado**: 104 páginas, 35.600 palabras, 18 capítulos, 5 anexos, 5 figuras y 26 tablas. Forma verificada contra el Anexo III, notas de los Anexos IV y V redactadas, licencias declaradas incorporadas, y la entrega inventariada en `resources/tesina/ENTREGA.md`.

**Todas las fases de escritura están cerradas.** Lo único que falta no depende de escribir: el nombre del Director, los cinco jurados con su CV, y las fechas.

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
Portada  [Forma, Anexo III]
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
  8.  Incompatibilidades encontradas y contribución al proyecto de origen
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

| Fase | Contenido | Depende de | Estado |
|---|---|---|---|
| **0** | Cierre de la propuesta: Director, presentación, resolución | Respuesta de Dirección | ⏳ bloqueada |
| **1** | **Experimentos E1, E2, E3** y archivo de evidencia | — | ✅ completa |
| **2** | Estructura fina, registro de escritura, plantilla del documento | — | ✅ completa |
| **5** | Parte III — Resultados | Fases 1 ✅ y 2 ✅ | ✅ completa |
| **3** | Parte I — Marco teórico-conceptual | Fase 2 ✅ | ▶️ siguiente |
| **4** | Parte II — Desarrollo | Fase 2 ✅ | ✅ completa |
| **6** | Anexos A y B (diseño, instalación/configuración/uso) | Fase 2 ✅ | ✅ completa |
| **7** | Resumen, Introducción, Conclusiones, Índices | Fases 3-6 ✅ | ✅ completa |
| **8** | Forma, PDF, entrega digital, nota de jurados | Fase 7 ✅ | ✅ completa |

Tres observaciones sobre el orden:

- **La Fase 1 no espera a la Fase 0.** Los experimentos pueden correrse mientras se define la dirección. Es el trabajo con mayor tiempo de espera.
- **Resumen, Introducción y Conclusiones se escriben al final**, aunque encabecen el documento. Antes de tener los resultados no se sabe qué se está introduciendo ni qué se concluye.
- **La Fase 5 se adelanta a las Fases 3 y 4** (decisión del 2026-09-26, que altera el orden original 3 → 4 → 5). Dos razones. La Parte III es lo único que no existía: en el inventario del §2 los ítems 5, 7 y 8 están en estado B —ya escritos, hay que traducirlos de registro técnico a académico— mientras que el ítem 6 era el único D, y es además lo que el reglamento define como el núcleo. Y el detalle de los experimentos está fresco: dentro de dos meses se reconstruye leyendo los informes, hoy se escribe de corrido. El marco teórico, por lo demás, se beneficia de saber ya qué hay que fundamentar.

---

## 6. Trabajo con tiempo de espera, en paralelo

- **Jurado (Art. 35 y Anexo IV).** El jurado lo integran tres personas: dos de la UNQ —al menos una de la Licenciatura en Informática— y una externa, profesional, investigadora o docente de trayectoria reconocida y especialista en el tema. Ni el Director, ni el Codirector, ni la Directora de Carrera pueden integrarlo. **La nota del Anexo IV pide además dos suplentes y el CV de las cinco personas**, y va firmada por el estudiante y avalada por el Director y el Codirector. Son cinco nombres y cinco CV a conseguir, no tres: conviene empezar ya.
- ~~**Portada.**~~ Resuelto: el modelo del Anexo III dice *"Tecnicatura Universitaria en Programación Informática"*, que es un error de copiado en la resolución —la RCDCyT 228/17 es el reglamento del Seminario Final de la **Licenciatura en Informática**, según su propio título y sus notas modelo—. La portada lleva la carrera real.
- ~~**Diagramas.**~~ Hechos: `scripts/arquitectura_figuras.py` genera los tres de la Parte II y `scripts/e2_figuras.py` los dos del capítulo 17, todos vectoriales y derivados de la fuente.

---

## 6 bis. Pendientes abiertos

Registro único. Lo que estaba disperso entre memorias, mensajes de commit y conversación.

### Bloqueantes para la entrega

| # | Pendiente | Depende de | Impacto si no se resuelve |
|---|---|---|---|
| 1 | **Director del Seminario** | Respuesta de Dirección de Carrera | La propuesta no se presenta; el plazo del Art. 11 no empieza a correr |
| 2 | Completar los dos marcadores de la propuesta (nombre del Director, fecha) y regenerar el PDF | (1) | — |
| 3 | **Cinco nombres de jurado, con CV de cada uno** | — | La nota del Anexo IV ya está redactada y los espera |

### Consecuencia de las correcciones de E1

| # | Asunto | Detalle |
|---|---|---|
| 4 | **Reemitir todo lo emitido antes de las correcciones** | Esos certificados llevan el defecto de la revocación fuera del hash: `credentialStatus` quedó fuera del hash anclado y su estado de revocación es alterable sin romper la prueba de integridad. **No es reparable** —el hash está anclado—, así que reemitir es la única corrección; la cantidad no cambia la conclusión. En este caso la reemisión no tiene costo, porque todos los afectados son de prueba: no hubo emisión institucional. Lo que hay que comunicar antes de emitir en producción es la clasificación de cambios de `docs/cambios-y-certificados-emitidos.md`. Una versión anterior del plan decía «~3.500» y lo planteaba como una decisión institucional; la cifra no tenía respaldo y la reemisión no es opcional. |

### Deuda técnica conocida

| # | Pendiente | Origen |
|---|---|---|
| 5 | **Corrección 2 del verificador**: quitar `"Check revocation"` de los 10 pasos que hoy lo declaran como dependencia (`verifier.py:85-95`) | E1. Diferido por decisión de diseño: con la semántica SKIP incorporada, la dependencia se satisface igual. Es limpieza, no defecto |
| 6 | Sin migración automatizada para la capacidad de las listas de revocación | Se ejecutó un `UPDATE` manual para llevar la lista 1 de 100.000 a 131.072 bits. Documentado en `resources/patches/INSTRUCCIONES.md` |
| 7 | Sin proceso de limpieza para slots de revocación huérfanos | Descubierto al revisar el modelo de revocación |
| 8 | **Dos** servicios sin pruebas: `unq-did-resolver` y `unq-cert-microsite` —los dos que no están en Python— | E3 |
| 9 | Deriva documental: el README declara 221 pruebas, el conteo real supera 278 | E3 |

### Contribuciones aguas arriba — una incorporada, cuatro identificadas

| # | Contribución | Repositorio | Estado |
|---|---|---|---|
| ✅ | Compatibilidad con `web3.py` en `connectors.py` — [PR #354](https://github.com/blockchain-certificates/cert-issuer/pull/354) | `cert-issuer` | **Incorporado.** Abierto 2026-04-05, mergeado 2026-04-13. Cumple el entregable declarado de la Fase 1 |
| 10 | Acceso por atributo a la transacción firmada, en `signer.py` — quedó fuera del PR #354 y se sigue parcheando localmente | `cert-issuer` | Identificada |
| 11 | Cabeceras HTTP personalizadas en el consultor RPC — la más valiosa y **no específica de BFA**: sin ella ningún nodo con autenticación es consultable | `cert-verifier-js` | Identificada |
| 12 | Registrar BFA en el enum `SupportedChains` | `cert-verifier-js` | Identificada |
| 13 | Soporte de BFA en el emisor | `cert-issuer` | Identificada |

> El entregable de la Fase 1 —«Pull Request de compatibilidad enviado al proyecto upstream»— **está cumplido**, y además aceptado.
>
> Eso convierte a las otras cuatro en algo más que buenas intenciones: hay antecedente de que este trabajo propone y el proyecto incorpora, en ocho días. La (11) es la de mayor valor general.

### Higiene

| # | Pendiente |
|---|---|
| 13 | Rotar la clave de API de Infura (quedó expuesta en conversación) |
| 14 | `config.yml` quedó apuntando a Sepolia para las pruebas de interoperabilidad. El respaldo de BFA está en `resources/e1/backup/config.yml.bak` |

---

## 7. Herramientas

| Herramienta | Uso | Cuándo |
|---|---|---|
| `archify` | Diagramas de arquitectura, secuencia del pipeline y grafo de pasos de verificación, exportables para impresión | Fases 3-6 |
| `cognitive-doc-design` | Progresión y legibilidad de los capítulos | Fases 3-6 |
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
