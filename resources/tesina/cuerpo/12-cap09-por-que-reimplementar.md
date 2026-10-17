# Análisis crítico: por qué reimplementar

Este capítulo es la bisagra de esta segunda parte. Los capítulos anteriores describieron la puesta en marcha del ecosistema original y las incompatibilidades que hubo que resolver para completar un flujo de extremo a extremo. La pregunta que sigue es la que la propuesta formuló como segunda pregunta de desarrollo:

> Una vez comprendido el estándar en profundidad, ¿resulta más sostenible para la Universidad mantener un conjunto de módulos de terceros parcheados, o desarrollar una implementación propia que respete el mismo estándar?

Si el argumento de este capítulo no se sostiene, lo que sigue es un fork con funcionalidad agregada, no un desarrollo de un sistema completo. Conviene entonces exponer este argumento junto con su costo, y no solo con sus razones.

## Qué no ofrece el ecosistema original

El punto de partida no es una crítica al ecosistema Blockcerts, cuya funcionalidad cumple lo que se propone hacer. Hay una distinción de fondo: **una implementación de referencia** y **un sistema en operación** responden a objetivos diferentes y, por lo tanto, deben evaluarse con criterios distintos.

El ecosistema está compuesto por módulos independientes: uno genera credenciales sin firmar a partir de una plantilla y un listado, otro construye el árbol de Merkle, ancla y firma, y un tercero verifica en una interfaz web. Cada uno resuelve su parte correctamente. Lo que no existe entre ellos es **un sistema**.

**No hay integración.** Cada módulo tiene sus propias dependencias, su propia configuración y sus propios requisitos de entorno. En capítulos anteriores se documenta el costo de hacerlos convivir, y las incompatibilidades que hubo que corregir para que funcionaran sobre versiones actuales de sus dependencias. La comunicación entre módulos ocurre por directorios compartidos, mecanismo suficiente para una demostración y no para la implementación de un servicio.

**No hay capa de operación institucional.** No hay autenticación ni gestión de usuarios, no hay panel administrativo, no hay persistencia de lo emitido —el sistema no recuerda qué certificados existen— y no hay entrega del documento generado al titular. Para una universidad, esa capa no es un accesorio: es casi todo lo que su personal administrativo necesita administrar. El estándar y su implementación de referencia se ocupan del documento; la institución necesita ocuparse de todo el proceso que conlleva el trámite.

**No hay implementación de la revocación.** Esta es la ausencia más significativa, y conviene decirla con precisión porque es fácil confundir dos cosas. El estándar **sí** especifica el mecanismo: el formato de la lista de estado, cómo el documento apunta a su posición, cómo se comprueba. Lo que no existe es **la implementación**: la asignación de posiciones, la persistencia del estado, la publicación y firma de la lista. El capítulo 16 confirma esta ausencia empíricamente —los seis certificados emitidos por la herramienta original no declaran estado de revocación en absoluto—.

**El soporte de identidad descentralizada es parcial.** Durante la puesta en marcha se evidenció que la verificación no resolvía completamente la clave pública desde el documento DID, y que el flujo terminaba dependiendo de un campo del perfil del emisor (mecanismo no estándar). Conviene tener presente esta observación, ya que el capítulo 16 retomará el mismo problema desde otra perspectiva: lo que en la Fase 1 se identificó como una limitación de un verificador externo terminó manifestándose, tiempo después, como un problema de interoperabilidad en el sistema propio.

## Las alternativas

A partir de ese diagnóstico, se planteaban tres alternativas viables, cada una con sus propios costos y compromisos. Explicitar esas opciones y sus consecuencias permite entender la decisión como el resultado de una evaluación razonada, y no como una conclusión inevitable.

**Mantener forks parcheados.** Bifurcar cada módulo, aplicarle las correcciones necesarias y agregarle lo que falta. Es el camino más corto para llegar a algo que funcione, y tiene un costo que crece con el tiempo en lugar de disminuir: cada actualización upstream obliga a reconciliar, y cada parche local aumenta la distancia. La institución queda atada al ritmo de mantenimiento de proyectos externos sobre los que no decide, con módulos en dos lenguajes y varias cadenas de dependencias distintas.

**Adaptar por configuración.** Usar los módulos tal como están y construir alrededor la capa que falta. Evita el costo del fork, y choca con un límite concreto: buena parte de lo que hacía falta no es configurable. La revocación no está implementada, de modo que no hay parámetro que la habilite. La persistencia no existe. La integración entre módulos pasa por directorios compartidos, que no es una interfaz sobre la que se pueda construir un servicio.

**Reimplementar conservando el formato.** Escribir una implementación propia y homogénea que produzca y consuma exactamente los mismos documentos. Es el camino más largo, y el que carga con el riesgo evidente: **reimplementar un estándar es exponerse a cometer nuevamente los errores que la implementación de referencia ya había cometido y corregido.**

## Los criterios

Elegí el tercer camino, y las razones fueron tres.

**Control del ciclo de vida.** Una credencial académica tiene una vida útil que se mide en décadas. El sistema que la emite tiene que poder evolucionar, auditarse y adaptarse a los procesos administrativos de la institución durante ese plazo. Con módulos de terceros parcheados, cada una de esas tres capacidades depende de decisiones ajenas. Con una implementación propia, dependen de la Universidad.

**Homogeneidad** —grado de uniformidad y coherencia de los componentes que integran el sistema—. Un sistema en dos lenguajes, con múltiples cadenas de dependencias y sin interfaces entre módulos, es difícil de operar y mucho más difícil de transferir. Que la institución pueda sostener el sistema después de este trabajo es una condición, no un deseo, y la homogeneidad es lo que la hace plausible.

**El estándar es el contrato, no el código.** Este es el criterio que ordena a los otros dos, y merece enunciarse como decisión:

> **Compatibilidad a nivel de documento; independencia a nivel de código.**

El valor que la Universidad necesita preservar no es la implementación de referencia sino la **interoperabilidad**: que una credencial emitida hoy pueda verificarse mañana con herramientas que no sabemos cuáles serán. Eso lo garantiza el formato del documento y el protocolo de verificación, no compartir código. Y al revés: compartir código no garantiza interoperabilidad —el capítulo 16 muestra que se puede partir del mismo estándar y no interoperar—.

## El costo de la decisión y cómo se abordó

La decisión de desarrollar una implementación propia plantea una objeción fundamental: si el estándar constituye el contrato de interoperabilidad, ¿cómo se garantiza su cumplimiento? Una implementación puede ajustarse aparentemente a las especificaciones y, sin embargo, contener desviaciones que resulten imposibles de detectar mediante pruebas realizadas exclusivamente sobre el propio sistema.

Este riesgo no fue meramente teórico. Como se documenta en el capítulo 16, al iniciar el experimento de interoperabilidad se identificaron cinco defectos que impedían la comunicación correcta con una implementación externa. Uno de ellos, además, constituía una vulnerabilidad de seguridad. Ninguno de estos problemas había sido detectado durante las pruebas internas.

Esta experiencia pone de manifiesto una responsabilidad inherente a la decisión de reimplementar un estándar: no basta con producir resultados correctos dentro del propio entorno; es necesario demostrar que esos resultados son compatibles con implementaciones desarrolladas de manera independiente. A diferencia de la reutilización de una implementación de referencia, el desarrollo propio exige asumir explícitamente la validación del cumplimiento del estándar.

El experimento presentado en el capítulo 16 responde precisamente a esa necesidad. Su propósito no se limita a comprobar el funcionamiento del sistema, sino que busca aportar evidencia independiente de su interoperabilidad y, con ello, validar una de las premisas fundamentales de la decisión arquitectónica.

Los resultados de esa validación permiten sostener la decisión adoptada, pero también reconocer sus limitaciones durante el proceso de desarrollo. Hasta la realización del experimento y la corrección de los defectos identificados, la interoperabilidad constituía una expectativa razonable, aunque todavía no demostrada. Esta distinción es importante: la ausencia de errores observables en las pruebas internas no equivalía a una garantía de cumplimiento del estándar.

## Qué se conserva del original

Reimplementar no es empezar de cero, y precisar qué se conserva evita una lectura exagerada de la decisión.

Se conserva **el formato del documento**, íntegramente: la estructura, el vocabulario, la forma de la prueba, la codificación del valor de prueba. Un certificado emitido por este sistema es indistinguible en estructura de uno emitido por la herramienta original, salvo por los campos que esta no implementa.

Se conserva **el protocolo de verificación**: la misma secuencia de comprobaciones, los mismos criterios, la misma manera de resolver la identidad del emisor.

Se conserva, sobre todo, **lo aprendido de la implementación de referencia**. El orden de este trabajo no es casual: primero se puso en funcionamiento el ecosistema original y se completó con él un flujo íntegro, y recién después se reimplementó. Entender el estándar desde su implementación de referencia —incluidas decisiones que no están en ninguna especificación y que solo se revelan al ejecutarla, como la dependencia de un campo no estándar del perfil del emisor (capítulo 7) o el tipo de dato exigido para enviar una transacción firmada (capítulo 8)— fue lo que hizo posible reimplementarlo.

Lo que **no** se conserva es el código, y con él se dejan las dependencias, las incompatibilidades y el ritmo de mantenimiento ajenos.

Esa conservación deliberada del formato es, además, lo que vuelve formulable la primera hipótesis del trabajo. Si se hubiera reimplementado apartándose del estándar, la pregunta del capítulo 16 —si dos implementaciones sin una línea de código en común producen documentos mutuamente verificables— no tendría sentido siquiera plantearla.
