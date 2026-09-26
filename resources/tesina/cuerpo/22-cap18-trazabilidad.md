# Trazabilidad y sostenibilidad del proceso de desarrollo

Este capítulo contrasta la tercera hipótesis del trabajo:

> Es posible construir y mantener un sistema de esta complejidad delegando en agentes de inteligencia artificial la generación repetitiva de código y de casos de prueba, siempre que las decisiones de diseño permanezcan a cargo del desarrollador y queden registradas en una especificación previa a la implementación.

La hipótesis se sostiene, con dos calificaciones que el capítulo defiende en lugar de atenuar. La primera es que **la precedencia de la especificación no se puede demostrar con el historial del repositorio**, que es la fuente que un evaluador consultaría primero. La segunda es que **el proceso no detecta los defectos que cruzan servicios**, y el trabajo registra al respecto su falla más costosa.

Ninguna de las dos invalida la hipótesis. Las dos acotan lo que puede afirmarse a partir de ella, y eso es exactamente lo que este capítulo tiene que hacer: si H3 solo pudiera confirmarse, no sería una hipótesis.

## Diseño del análisis

El criterio de contrastación declarado en la propuesta pide que **cada cambio estructural quede registrado en un artefacto de especificación previo a su implementación, verificable contra el código resultante**, y que **cada servicio conserve una batería de pruebas automatizadas ejecutable de forma independiente**.

Son dos exigencias separables, y conviene separarlas porque se verifican de manera distinta. La primera se descompone a su vez en dos afirmaciones que suelen confundirse:

- **Correspondencia**: que exista una especificación y que el código la satisfaga. Se verifica leyendo ambos.
- **Precedencia**: que la especificación sea anterior al código. Se verifica con marcas temporales, y es la parte difícil.

Este capítulo difiere de los dos anteriores en un punto que conviene declarar de entrada: **no es un experimento, sino un análisis de corpus**. No hay grupo de control ni intervención; no se comparó este método contra otro. Lo que puede establecerse es si el registro que el método promete existe y qué permite verificar, no si el método es mejor que alguna alternativa. La hipótesis, por lo demás, tampoco afirma eso.

## El corpus

Todo el material se produjo durante el desarrollo, sin haber sido pensado como evidencia. Esa es una fortaleza —no hay selección posterior— y una debilidad —nadie lo organizó para ser leído—.

| Fuente | Volumen |
|:--------------------------------------------|:-------------------------------------|
| Historial de código | 342 commits, entre noviembre de 2025 y septiembre de 2026; 323 corresponden al desarrollo del sistema, hasta junio de 2026 |
| Artefactos de especificación | 28 documentos, 6.931 líneas |
| Ciclos completos archivados | 3, con propuesta, diseño, tareas, informe de verificación e informe de archivo |
| Especificaciones vigentes | 2 |
| Documentos de diseño previos al método | 6 |
| Reglas de proyecto para agentes | 8 archivos, 817 líneas: uno general y uno por servicio |
| Memoria de sesiones | Observaciones con marca temporal de creación |

: Corpus disponible para el análisis de trazabilidad, verificado sobre el repositorio.

```{=typst}
<tbl-corpus>
```

Los tres ciclos archivados corresponden a cambios estructurales: la identificación de cadena en el seguimiento de certificados, la extracción del servicio de correo a un servicio propio, y la centralización de la configuración pública. Los tres tocan varios servicios a la vez, que es lo que los hace estructurales y no locales.

## Precedencia: lo que el historial no puede probar

Los artefactos de especificación ingresaron al repositorio **en bloque**, en un único commit del 14 de junio de 2026 cuyo mensaje es `move openspec items to docs folder`. Las implementaciones que esos artefactos especifican son del 11 y del 13 de junio.

Con el historial del repositorio como única fuente, entonces, **la fecha de los artefactos es posterior a la del código que especifican.** No importa cuán detallada sea la especificación: el registro que un evaluador consultaría primero dice lo contrario de lo que la hipótesis afirma.

Esto no refuta la precedencia. Los artefactos existían antes —se produjeron en el flujo de trabajo, no se redactaron después— pero vivían fuera del repositorio hasta que se los movió adentro. Lo que el hecho establece es más acotado y más incómodo: **la precedencia ocurrió y no quedó probada.**

La memoria de sesiones sí conserva el orden original, porque sus observaciones llevan marca temporal en el momento de su creación. Para uno de los tres cambios la cadena está completa:

| Hora | Artefacto |
|:---------|:--------------------------------------|
| 02:24:38 | Propuesta |
| 02:27:41 | Diseño |
| 02:30:59 | Tareas |
| 02:32:40 | Implementación, primera fase |
| 02:46:32 | Corrección de tres hallazgos críticos de la verificación |
| 02:47:52 | Informe de archivo |

: Cadena temporal completa de un ciclo de especificación, según las marcas de creación de la memoria de sesiones.

```{=typst}
<tbl-cadena>
```

El orden es estricto y la especificación precede a la implementación por ocho minutos. Para los otros dos cambios se conserva el informe de archivo y el resumen de sesión, pero no todas las observaciones intermedias. **La precedencia queda demostrada en uno de tres casos y es plausible pero no demostrada en los otros dos.**

Que el ciclo completo insuma veintitrés minutos es en sí un dato sobre el método, y admite dos lecturas que no conviene confundir: evidencia de aceleración, o indicio de especificaciones superficiales. Lo dirime la calidad de los artefactos, no su marca temporal, y la sección siguiente aporta el argumento que inclina la balanza.

La lección metodológica es directa y vale más que el hallazgo: **los artefactos de especificación deben versionarse junto con el código que especifican**, en el mismo commit o en uno inmediatamente anterior. Un registro de trazabilidad que vive fuera del repositorio no es verificable por un tercero, y la trazabilidad que no puede verificar un tercero no cumple su función.

## La eficacia de la fase de verificación

Si las especificaciones fueran superficiales, la fase que contrasta implementación contra especificación no encontraría nada. Encontró siete hallazgos críticos en tres cambios.

| Cambio | Críticos |
|:-------------------------------------------|---------:|
| Identificación de cadena en el seguimiento | 2 |
| Extracción del servicio de correo | 3 |
| Centralización de la configuración | 2 |
| **Total** | **7** |

: Hallazgos críticos detectados por la fase de verificación en los tres ciclos archivados.

```{=typst}
<tbl-criticos>
```

Dos ejemplos del segundo cambio muestran de qué clase son. Quedaron en el servicio de autenticación archivos de prueba que ejercitaban código ya eliminado y fallaban con un 404; y quedaron en el emisor cinco archivos que referenciaban módulos eliminados y ni siquiera podían recolectarse. Ambos son trazables a tareas concretas que la implementación dejó sin completar. Son defectos reales, no observaciones de estilo.

El tercer hallazgo del mismo cambio es de otra naturaleza y es el más interesante del capítulo. La verificación consignó la **ausencia de la tabla de evidencia del ciclo de prueba previa** en el registro de avance, pese a que ese modo estaba activo, y calificó el cumplimiento del método en dos de seis comprobaciones.

Es decir: **el proceso detectó que el proceso no se había seguido.** Esa capacidad de autoauditoría es un argumento a favor de la hipótesis considerablemente más fuerte que la mera existencia de los artefactos, porque un registro que solo puede confirmar su propio cumplimiento no informa nada. Este falló contra sí mismo y lo dejó escrito.

## Cobertura de pruebas

La segunda mitad del criterio pide una batería de pruebas por servicio, ejecutable de forma independiente. El conteo se hizo sobre el código, no sobre la documentación.

| Servicio | Archivos de prueba | Pruebas |
|:---------------------|-------------------:|--------:|
| `unq-cert-issuer` | 19 | 110 |
| `unq-cert-verifier` | 6 | 69 |
| `unq-cert-tools` | 4 | 36 |
| `unq-cert-auth` | 2 | 35 |
| `unq-cert-email` | 6 | 22 |
| `unq-cert-microsite` | 0 | **0** |
| `unq-did-resolver` | 0 | **0** |
| Asistente de instalación | — | 20 |
| **Total** | | **292** |

: Pruebas automatizadas por servicio, contadas sobre el código al 26 de septiembre de 2026.

```{=typst}
<tbl-cobertura>
```

**El criterio se cumple en cinco de los siete servicios de aplicación.** Dos no tienen ninguna prueba automatizada: el resolvedor de identidad, cuya documentación consigna una comprobación sintáctica que no es una prueba, y el microsite, que es la interfaz de operación.

La coincidencia entre esos dos merece señalarse, porque no es casual: **son exactamente los dos componentes escritos en JavaScript y TypeScript.** Los cinco servicios en Python tienen batería de pruebas; los dos que no están en Python no tienen ninguna. La disciplina de prueba se sostuvo donde el conjunto de herramientas era uniforme y se interrumpió exactamente donde cambió. Es un resultado sobre el método, no sobre los lenguajes: el método se apoyó en convenciones que estaban fijadas para una parte del sistema y no para la otra.

### Deriva documental

El README declara setenta y nueve pruebas para el emisor y cuarenta y nueve para el verificador. Los valores reales son ciento diez y sesenta y nueve. La documentación quedó rezagada respecto del código, y lo hizo en la dirección menos dañina —subdeclarando— pero el punto no es la magnitud del desvío.

El punto es qué distingue a una cifra de la otra. **Las pruebas se ejecutan y fallan si están mal; la documentación no se ejecuta y no falla nunca.** Que el conteo declarado haya derivado y el real no, es consecuencia de que uno está automatizado y verificado y el otro no lo está. Un método que produce trazabilidad de decisiones no produce por sí solo documentación actualizada, y conviene no confundir una cosa con la otra.

Un detalle menor lo ilustra: el total creció catorce pruebas después de cerrado este análisis, y las catorce provienen de las correcciones del capítulo 16. La disciplina sigue viva; el registro escrito de cuántas hay, no.

## El defecto que atravesó el proceso completo

El cambio de centralización de la configuración se archivó a las 02:47:52 con veredicto aprobatorio y sin hallazgos críticos pendientes. **Cincuenta y cinco minutos después** se registró el defecto más costoso de todo el período.

Las versiones de la biblioteca de canonicalización diferían entre el emisor y el verificador. Las dos ramas de versión producen canonicalizaciones URDNA2015 distintas para el vocabulario que usan los certificados reales, de modo que **toda credencial recién emitida fallaba la verificación** en el paso de comparación de hashes.

El defecto atravesó especificación, implementación, pruebas y verificación sin ser detectado, por dos razones que concurren y que conviene no fundir en una sola.

**La verificación del método está acotada al cambio.** Comprueba que la implementación satisfaga su especificación. Una incompatibilidad de versiones *entre dos servicios* no cae dentro del alcance de ninguna especificación individual, y por lo tanto no hay ciclo que pueda detectarla. No es una falla de ejecución del método: es una propiedad de su alcance.

**La batería de pruebas tampoco podía detectarlo.** El certificado que usaban las pruebas declaraba un vocabulario anterior y no incluía estado de revocación, y **produce el mismo hash con ambas versiones de la biblioteca**. Solo los certificados reales divergen. El dato de prueba no era representativo del dato de producción, y una prueba que corre sobre un caso no representativo puede aprobar indefinidamente sin decir nada sobre el sistema.

La respuesta posterior fue la correcta: se fijó el rango de versión y se agregó una prueba de regresión que comprueba que ambos servicios produzcan hashes idénticos. El ciclo completo —el defecto escapa, se detecta en uso, se corrige, se agrega la regresión que impide su reaparición— es un comportamiento sano y conviene reconocerlo. **Pero lo que la hipótesis debe admitir es que escapó.**

## Amenazas a la validez

| Amenaza | Tratamiento |
|:------------------------------------------|:-------------------------------------------------|
| El corpus es del propio autor, que además evalúa el método que empleó | Se reportan los fallos del proceso —los siete hallazgos críticos, el caso de las versiones divergentes, los dos servicios sin pruebas— con el mismo detalle que los aciertos. Los dos resultados negativos del capítulo son los que más espacio ocupan |
| Tres ciclos son una muestra chica | Se declara. Las conclusiones se limitan a lo observado y no se extrapolan a proyectos de otra escala ni a otros equipos |
| Las marcas temporales provienen del mismo sistema que produjo los artefactos | Son marcas de creación, no autorreportes, y se contrastan con las fechas de los commits de implementación |
| Trazabilidad no equivale a calidad de diseño | El análisis verifica trazabilidad y cobertura, que es lo que el criterio declara. La calidad del diseño no es medible con este instrumento y no se afirma |
| No hay comparación contra un método alternativo | Es un análisis de corpus, no un experimento. No se afirma que el método sea mejor que otro, sino que produce el registro que la hipótesis le atribuye |

: Amenazas a la validez del análisis de trazabilidad y su tratamiento.

```{=typst}
<tbl-amenazas-e3>
```

## Discusión

La evidencia respalda cuatro afirmaciones. Existe un registro de especificación anterior a la implementación, con cadena temporal verificable en al menos un ciclo completo y artefactos contrastables contra el código en los tres. Las decisiones de diseño permanecieron a cargo del desarrollador: los artefactos de propuesta y diseño anteceden a la implementación y son los que la determinan. La fase de verificación tiene eficacia real, y además audita el cumplimiento del propio método. Y la cobertura de pruebas es sustantiva y ejecutable sin infraestructura.

La evidencia limita otras tres. La precedencia no es demostrable con el historial del repositorio. Dos de los siete servicios carecen de pruebas. Y el método no detecta defectos de integración entre servicios.

De ahí la formulación ajustada que el trabajo puede sostener:

> El desarrollo asistido por agentes bajo dirección del desarrollador, con especificación previa y pruebas automatizadas, permite construir y mantener un sistema de esta complejidad conservando la trazabilidad de las decisiones de diseño. El método es eficaz para los defectos internos a cada cambio, pero no sustituye la verificación de integración entre servicios, donde el trabajo registra su falla más costosa.

Queda una observación que excede a este capítulo y que los tres de esta parte permiten formular junta, porque es el mismo mecanismo visto tres veces.

En el capítulo 16, el emisor y el verificador propios descartaban los mismos términos durante la canonicalización, de modo que sus hashes coincidían y el defecto era invisible desde adentro. En el capítulo 17, dos umbrales absolutos estaban calibrados —sin que nadie lo hubiera decidido— contra las propiedades de la única cadena en la que el sistema había corrido. Y acá, el dato de prueba no era representativo del dato de producción, así que la prueba aprobaba sin ejercitar el caso que importaba.

Los tres son la misma falla con tres disfraces: **un sistema evaluado contra sus propios supuestos no puede descubrir cuáles son sus supuestos.** La especificación previa no lo resuelve, porque la especificación se escribe desde adentro. Las pruebas automatizadas tampoco, porque los datos de prueba se eligen desde adentro. Lo único que lo resolvió, en los tres casos, fue el contacto con algo externo: una implementación ajena, una segunda red, el uso real.

Es una conclusión modesta y probablemente conocida, pero este trabajo la sostiene con tres instancias medidas en lugar de con una intuición. Y tiene una consecuencia práctica para el método que la hipótesis defiende: un proceso de desarrollo asistido por agentes, que acelera notablemente la producción de código y de pruebas internamente consistentes, **necesita puntos de contacto externos deliberados** —no como buena práctica opcional, sino porque su propia velocidad amplifica exactamente el tipo de defecto que no puede ver.
