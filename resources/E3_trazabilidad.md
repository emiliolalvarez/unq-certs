# E3 — Trazabilidad del proceso de desarrollo

> Experimento que sustenta el capítulo 18 (Parte III — Resultados) y contrasta la **H3** de la propuesta:
> *"Es posible construir y mantener un sistema de esta complejidad delegando en agentes de inteligencia artificial la generación repetitiva de código y de casos de prueba, siempre que las decisiones de diseño permanezcan a cargo del desarrollador y queden registradas en una especificación previa a la implementación."*
>
> Criterio de contrastación declarado: *"cada cambio estructural debe quedar registrado en un artefacto de especificación previo a su implementación, verificable contra el código resultante; y cada servicio debe conservar una batería de pruebas automatizadas ejecutable de forma independiente."*

El criterio tiene dos partes verificables por separado: **precedencia y correspondencia** de la especificación, y **cobertura de pruebas**.

---

## 1. Corpus disponible

| Fuente | Volumen |
|---|---|
| Ciclos SDD archivados | 3 cambios, con proposal / design / tasks / verify-report / archive-report |
| Especificaciones vigentes | 2 (`chain-identification`, `email-service`) |
| Documentos de diseño previos | 6 (`docs/superpowers/`) |
| Total de artefactos | **6.931 líneas** en `docs/openspec/` y `docs/superpowers/` |
| Reglas de proyecto para agentes | **8 archivos `AGENTS.md`, 817 líneas** — uno general (143) y uno por servicio —, más `.atl/skill-registry.md` |
| Historial de código | **342 commits**, de noviembre de 2025 a septiembre de 2026; **323** hasta junio de 2026, que es el desarrollo del sistema |
| Memoria de sesiones | Observaciones con marca temporal en Engram |

> **Corrección (2026-09-26).** Una versión anterior consignaba «50 commits» y un solo `AGENTS.md`. Recontado sobre el repositorio: 342 commits (`git rev-list --count HEAD`), repartidos en 18 · 60 · 3 · 49 · 90 · 103 · 1 · 18 por mes desde 2025-11, y ocho archivos de reglas. El corpus es casi siete veces mayor de lo que se había declarado.

---

## 2. Precedencia: ¿la especificación antecede al código?

### 2.1. El historial de git no puede probarlo

Los artefactos SDD ingresaron al repositorio **en bloque**, en el commit `move openspec items to docs folder` del 2026-06-14, mientras que las implementaciones correspondientes son del 11 y el 13 de junio. Con solo `git log`, la fecha de los artefactos es *posterior* a la del código que especifican.

**Esto no refuta la precedencia, pero impide demostrarla con la fuente que un evaluador consultaría primero.** Es una debilidad metodológica del registro, no del proceso.

### 2.2. Engram sí conserva el orden original

Las observaciones de Engram llevan marca temporal en el momento de su creación. Para el cambio `centralized-public-config` la cadena está completa:

| Hora | Obs. | Artefacto |
|---|---|---|
| 02:24:38 | #426 | **proposal** |
| 02:27:41 | #427 | **design** |
| 02:30:59 | #428 | **tasks** |
| 02:32:40 | #429 | implementación — fase 1 (plantillas) |
| 02:46:32 | #431 | corrección de 3 CRITICAL del verify |
| 02:47:52 | #432 | **archive-report** |

El orden es estricto: propuesta → diseño → tareas → implementación → verificación → archivo. **La especificación precede al código por 8 minutos**, y la secuencia completa se cierra en 23 minutos.

Para los otros dos cambios, Engram conserva el `archive-report` y el resumen de sesión, pero no todas las observaciones intermedias aparecen en búsqueda. **La evidencia de precedencia es completa en 1 de 3 cambios y parcial en los otros dos.**

### 2.3. Lectura honesta

El criterio de H3 pide que la especificación sea *"previa a su implementación, verificable contra el código resultante"*. Con la evidencia disponible:

- **Correspondencia especificación ↔ código**: verificable en los tres cambios, contrastando `spec.md` y `design.md` con el código actual.
- **Precedencia temporal**: demostrable en un caso, plausible pero no demostrada en los otros dos.

Que la secuencia completa insuma 23 minutos es en sí un dato sobre el método, y admite dos lecturas que conviene no confundir: evidencia de aceleración, o indicio de especificaciones superficiales. Lo dirime la calidad de los artefactos, no su marca temporal.

---

## 3. Eficacia de la fase de verificación

Hallazgos registrados en los tres `verify-report.md`:

| Cambio | CRITICAL | WARNING | SUGGESTION |
|---|---:|---:|---:|
| chain-id-certificate-tracking | 2 | 5 | 1 |
| extract-email-service | 3 | 1 | 1 |
| centralized-public-config | 2 | 1 | 1 |
| **Total** | **7** | **7** | **3** |

La fase de verificación **no es ceremonial**: detectó 7 defectos críticos en 3 cambios. Ejemplos de `extract-email-service`:

1. Archivos de test remanentes en `auth` —clase `TestEmailSettings`, 9 tests— que probaban código eliminado y fallaban con 404. Debían borrarse según la tarea 4.4.
2. Cinco archivos de test en `issuer` que referenciaban módulos eliminados y fallaban al recolectarse con `ImportError`. Tareas 5.1 y 5.2.
3. **Ausencia de la tabla de evidencia del ciclo TDD** en el registro de avance, pese a que el modo TDD estricto estaba activo.

Los dos primeros son trazables a tareas concretas que quedaron sin completar. **El tercero es más interesante: el proceso detectó que el proceso no se había seguido.** Esa capacidad de autoauditoría es un argumento a favor de H3 más fuerte que la mera existencia de los artefactos.

---

## 4. Limitación: un defecto que escapó al proceso

El cambio `centralized-public-config` se archivó a las **02:47:52** con veredicto *"PASS (after fix) — no CRITICAL issues remaining"*. **Cincuenta y cinco minutos después**, a las 03:42:33, se registró este defecto:

> Discrepancia de versión de `pyld` entre issuer (2.0.4) y verifier (3.0.0). **Todos los certificados recién emitidos fallaban la verificación** en el paso "Compare hashes", porque pyld 3.x y 2.x producen canonicalizaciones URDNA2015 distintas para el contexto `blockcerts/v3.1`.

Es el defecto más grave del período —inutilizaba la verificación de toda credencial nueva— y **atravesó el proceso completo sin ser detectado**. Dos razones concurrentes:

1. **La verificación SDD está acotada al cambio.** Revisa que la implementación satisfaga su especificación. Una incompatibilidad de versiones *entre dos servicios* no cae dentro del alcance de ninguna especificación individual.
2. **La batería de pruebas no podía detectarlo.** El certificado de prueba usaba `blockcerts/v3` sin `credentialStatus`, y **produce el mismo hash con ambas versiones de pyld**. Solo los certificados reales —`v3.1` + `credentialStatus` + `data-integrity/v2`— divergen. El fixture no era representativo del dato de producción.

### 4.1. La respuesta del proceso

El defecto se corrigió fijando `pyld>=2.0,<3.0` en el verificador, y se agregó una prueba de regresión: el commit `test: add cross-service canonicalization hash stability tests` verifica que ambos servicios produzcan hashes idénticos.

El ciclo completo —defecto escapa, se detecta en uso, se corrige, se agrega regresión que impide su reaparición— es un comportamiento sano. Pero **el punto que H3 debe reconocer es que escapó**.

---

## 5. Cobertura de pruebas

Conteo realizado sobre el código, no sobre la documentación:

Recontado el 2026-09-26:

| Servicio | Archivos | Tests |
|---|---:|---:|
| `unq-cert-issuer` | 19 | 110 |
| `unq-cert-verifier` | 6 | 69 |
| `unq-cert-tools` | 4 | 36 |
| `unq-cert-auth` | 2 | 35 |
| `unq-cert-email` | 6 | 22 |
| `unq-cert-microsite` | 0 | **0** |
| `unq-did-resolver` | 0 | **0** |
| `scripts/setup` (Go, no es un servicio) | — | 20 |
| **Total** | | **292** |

**El criterio se cumple en 5 de los 7 servicios de aplicación.** Son siete los servicios de `docker-compose.yml` sin contar la base y la cola: resolver, tools, issuer, auth, microsite, email y verifier.

Dos no tienen ninguna prueba automatizada. `unq-did-resolver` consigna en su documentación `node --check src/index.js`, que es una verificación sintáctica y no una prueba. `unq-cert-microsite` es la interfaz de operación: 17 componentes `.tsx` y 8 módulos `.ts`, sin cobertura.

**Son exactamente los dos componentes en JavaScript y TypeScript.** Los cinco en Python tienen batería de pruebas; los dos que no están en Python no tienen ninguna. La disciplina se sostuvo donde el conjunto de herramientas era uniforme y se interrumpió donde cambió.

> **Corrección (2026-09-26).** Una versión anterior afirmaba «6 de 7 servicios» y señalaba a `unq-did-resolver` como el único incumplimiento. El conteo incluía `scripts/setup` —que es una herramienta de instalación, no un servicio— y **omitía el microsite**, que tampoco tiene pruebas. El total de 278 correspondía a la fecha del análisis; las 14 pruebas de diferencia provienen de las correcciones de interoperabilidad de E1.

### 5.1. Deriva documental

El README declara 79 pruebas para `issuer` y 49 para `verifier`; el conteo real da 110 y 69. La documentación quedó rezagada respecto del código —en la dirección menos dañina, subdeclarando— pero evidencia que **el mantenimiento de la documentación no está automatizado ni verificado**, a diferencia de las pruebas.

---

## 6. Conclusión para H3

La hipótesis se sostiene **con dos calificaciones explícitas**.

**Lo que la evidencia respalda:**

1. Existe un registro de especificación previo a la implementación, con cadena temporal verificable en al menos un cambio completo y artefactos contrastables contra el código en los tres.
2. Las decisiones de diseño permanecieron a cargo del desarrollador: los artefactos de propuesta y diseño anteceden a la implementación y son los que la determinan.
3. La fase de verificación tiene eficacia real —7 defectos críticos detectados— e incluye autoauditoría del propio cumplimiento del método.
4. La cobertura de pruebas existe y es sustantiva: 292 pruebas automatizadas ejecutables sin infraestructura.

**Lo que la evidencia limita:**

1. **La precedencia temporal no es demostrable con git**, porque los artefactos se incorporaron en bloque. Depende de Engram, que es un registro externo al repositorio. Para una entrega evaluable, los artefactos deberían versionarse junto con el código que especifican.
2. **El proceso no detecta defectos de integración entre servicios.** El caso `pyld` muestra que un cambio puede pasar especificación, implementación, pruebas y verificación, y aun así romper una funcionalidad central del sistema. La verificación acotada al cambio no sustituye pruebas de integración de extremo a extremo.
3. **Dos servicios de siete carecen de pruebas** —y son los dos que no están en Python—, de modo que la segunda mitad del criterio se cumple parcialmente.

**Formulación ajustada, sostenible con esta evidencia:**

> El desarrollo asistido por agentes bajo dirección del desarrollador, con especificación previa y pruebas automatizadas, permite construir y mantener un sistema de esta complejidad conservando la trazabilidad de las decisiones de diseño. El método es eficaz para los defectos internos a cada cambio, pero **no sustituye la verificación de integración entre servicios**, donde el trabajo registra su falla más costosa.

---

## 7. Amenazas a la validez

| Amenaza | Tratamiento |
|---|---|
| El corpus es del propio autor, que también evalúa el método | Se reportan los fallos del proceso —7 CRITICAL y el caso `pyld`— con el mismo detalle que los aciertos |
| Tres cambios son una muestra chica | Se declara. Las conclusiones se limitan a lo observado, sin extrapolar a proyectos de otra escala |
| Los tiempos de Engram provienen del mismo sistema que produjo los artefactos | Son marcas de creación, no autorreportes. Se contrastan con las fechas de los commits de implementación |
| "Trazabilidad" no equivale a "calidad de diseño" | El experimento verifica trazabilidad y cobertura, que es lo que el criterio declara. La calidad del diseño no es medible con este instrumento y no se afirma |
