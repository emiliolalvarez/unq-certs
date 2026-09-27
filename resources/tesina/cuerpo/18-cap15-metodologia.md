# Metodología: desarrollo asistido por agentes con especificación previa

Este capítulo describe cómo se construyó lo que los anteriores describen. Es el fundamento de la tercera hipótesis, y el capítulo 18 lo contrasta con el registro que el propio método dejó.

La distinción entre ambos capítulos importa: **acá se describe el método tal como se diseñó; allá se reporta qué produjo realmente**, incluidos los dos casos en que no funcionó.

## El problema

Un sistema de siete servicios, en tres lenguajes, con dos componentes de infraestructura y un protocolo criptográfico de por medio, desarrollado por una sola persona en tiempo parcial. El riesgo no es la cantidad de código: es la **coherencia**.

Se pierde de dos maneras distintas.

Se pierde **entre servicios**, cuando una decisión tomada en uno no llega al otro. El capítulo 18 documenta el caso más costoso del trabajo, que es exactamente eso: dos servicios con versiones distintas de la misma biblioteca de canonicalización, cada uno internamente correcto, incapaces de entenderse.

Y se pierde **en el tiempo**, cuando una decisión sigue vigente y su motivo ya no. Nadie recuerda, seis meses después, por qué un umbral vale lo que vale. El capítulo 17 encontró dos umbrales absolutos calibrados contra una sola cadena sin que nadie lo hubiera decidido explícitamente: no es que la decisión fuera mala, es que **no hubo decisión**, y por eso no había dónde revisarla.

Delegar la escritura de código en agentes agrava las dos. Producir código deja de ser el cuello de botella, y **cuando producir es barato, lo escaso pasa a ser saber por qué se produjo eso y no otra cosa**.

## El ciclo

El método que se adoptó responde a eso con una regla: **ningún cambio estructural empieza por el código**. Cada uno atraviesa una secuencia de fases, y cada fase produce un artefacto antes de habilitar la siguiente.

| Fase | Qué produce | Qué pregunta responde |
|:-----------|:--------------------------|:--------------------------------------------|
| Propuesta | Intención y alcance | Qué problema se resuelve y qué queda afuera |
| Diseño | Decisiones de arquitectura | Cómo, y qué alternativas se descartaron |
| Tareas | Lista ordenada de trabajo | En qué orden, y cuándo está terminado |
| Implementación | Código y pruebas | — |
| Verificación | Informe de hallazgos | ¿La implementación satisface la especificación? |
| Archivo | Cierre del ciclo | — |

: Las fases del ciclo de especificación previa y el artefacto que produce cada una.

```{=typst}
<tbl-ciclo>
```

Dos rasgos del ciclo son los que le dan sentido.

**La especificación antecede y queda escrita.** No es documentación producida después para explicar lo hecho: es la entrada de la implementación. Esa precedencia es la mitad del criterio de contrastación de la hipótesis, y el capítulo 18 muestra que demostrarla resultó más difícil de lo previsto.

**La verificación es una fase, no una revisión.** Contrasta la implementación contra su propia especificación y emite hallazgos clasificados por gravedad. Es la fase que impide que el ciclo sea un trámite: si la especificación fuera superficial, no encontraría nada, y el capítulo 18 reporta que encontró siete hallazgos críticos en tres ciclos.

## Los artefactos y su persistencia

Los artefactos se conservan de dos maneras que resultaron no ser equivalentes.

Se guardan **como archivos en el repositorio**, junto al código, y **en una memoria de sesiones** externa, que registra observaciones con su marca temporal de creación.

La duplicación parecía redundante y no lo era. El capítulo 18 documenta que los artefactos ingresaron al repositorio **en bloque**, después de las implementaciones que especifican, de modo que el historial de versiones —la fuente que cualquier evaluador consultaría primero— muestra la especificación como posterior al código. La memoria externa conserva el orden real, pero es un registro que vive fuera del repositorio y que un tercero no puede auditar del mismo modo.

La lección quedó registrada allá y conviene repetirla acá, donde se describe el método: **un artefacto de trazabilidad que no se versiona junto al código que especifica no cumple su función**, porque la trazabilidad que un tercero no puede verificar no es trazabilidad.

## Quién decide qué

La hipótesis condiciona su afirmación a que **las decisiones de diseño permanezcan a cargo del desarrollador**, y conviene ser preciso sobre dónde está esa línea, porque es lo que distingue este método de delegar sin más.

Lo que decide la persona es **el problema, el alcance, la arquitectura y el criterio de aceptación**: qué se construye, qué queda afuera, cómo se descompone, y cuándo está bien. Los artefactos de propuesta y de diseño son el lugar donde eso queda escrito, y son anteriores a cualquier código.

Lo que se delega es **la escritura**: el código que materializa esas decisiones y las pruebas que las ejercitan.

La frontera no es nítida en la práctica, y sería deshonesto presentarla como si lo fuera. Una implementación toma decisiones menores todo el tiempo, y algunas menores no lo son tanto —los dos umbrales absolutos del capítulo 17 entraron por ahí—. Lo que el método garantiza es que **las decisiones que se declararon estructurales quedaron escritas antes**; no garantiza que todo lo estructural se haya declarado como tal.

## Las convenciones y su registro

Un método basado en delegar exige que las convenciones estén escritas, porque no hay tradición oral: cada sesión de trabajo empieza sin memoria de las anteriores.

El proyecto las fija en archivos de reglas —uno general y uno por servicio— que declaran estructura, convenciones de código, cómo se prueba, cómo se construye y cómo se configura. Son la orientación que un agente recibe antes de tocar nada.

Ese mecanismo tiene una debilidad que el propio proyecto ilustra, y corresponde señalarla acá y no dejársela al capítulo siguiente: **el archivo de reglas general describe el sistema como cinco servicios cuando son siete, y encabeza su árbol de directorios con el nombre que el repositorio tenía antes.** Las reglas de codificación siguen siendo correctas, pero la descripción del sistema quedó desactualizada.

Es el mismo fenómeno que el capítulo 18 encuentra en el conteo de pruebas declarado, y tiene la misma explicación: **las pruebas se ejecutan y fallan si están mal; un archivo de reglas no se ejecuta y no falla nunca.** Un método que produce trazabilidad de decisiones no produce, por sí solo, documentación actualizada — ni siquiera la suya propia.
