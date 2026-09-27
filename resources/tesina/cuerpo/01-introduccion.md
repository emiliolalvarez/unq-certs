# Introducción {.unnumbered}

## Problemática {.unnumbered}

Una credencial académica en papel se verifica preguntándole a quien la emitió. Ese acto —el oficio, la consulta al registro, la legalización— tiene tres costos que rara vez se enuncian juntos.

El primero es **económico y administrativo**: cada verificación consume trabajo de personal de la institución, que debe localizar el antecedente y responder.

El segundo es **de tiempo**: quien necesita la verificación —un empleador, otra universidad, un organismo público— espera. En un trámite de admisión o de contratación, esa espera puede decidir el resultado.

El tercero es el menos visible y el más estructural: **la institución emisora queda como intermediaria permanente de su propia credencial**. Un título de hace veinte años solo prueba lo que dice mientras exista alguien que pueda confirmarlo. Si la institución no responde, si demora, si cambia sus sistemas o si deja de existir, la credencial pierde su capacidad de probar.

Digitalizar el papel no resuelve nada de eso: lo traslada. Un documento escaneado, o un archivo con firma digital, mejora la circulación y establece integridad y autoría, pero deja intacto el tercer costo —sigue haciendo falta confiar en una autoridad externa y en su vigencia— y agrega uno propio: el documento sigue siendo opaco para un sistema, que puede comprobar que nadie lo alteró pero no puede leer **qué** afirma.

El problema, formulado con precisión, no es cómo digitalizar un título. Es **cómo emitir una credencial que pueda verificarse sin consultar a quien la emitió**.

## Importancia en el contexto actual {.unnumbered}

Tres circunstancias vuelven el problema más apremiante de lo que era.

**La movilidad.** La circulación de estudiantes y profesionales entre instituciones y países crece, y con ella la cantidad de verificaciones que cruzan fronteras administrativas y lingüísticas. Un mecanismo que depende de que dos instituciones se comuniquen no escala a ese volumen.

**El fraude documental.** Las herramientas para falsificar un documento impreso o un archivo son hoy accesibles a cualquiera. La defensa tradicional —que el papel sea difícil de imitar— dejó de ser una defensa, y lo que queda es la consulta a la fuente, con los costos ya descritos.

**La infraestructura pública disponible.** Existe en la Argentina una red de registro sostenida por organismos públicos, universidades y entidades privadas, con un caso de uso de títulos académicos ya en funcionamiento. Para una universidad pública eso cambia los términos de la decisión: anclar credenciales deja de exigir participar de un mercado de criptoactivos y pasa a ser un trámite con una contraparte institucional.

A eso se suma un estado de madurez de los estándares que no existía hace pocos años. El modelo de credenciales verificables de W3C es hoy una recomendación, y Blockcerts, un perfil de aplicación con implementaciones de referencia. **Emitir credenciales verificables ya no exige inventar un formato**, y esa es probablemente la diferencia más importante: un certificado emitido bajo estos estándares puede verificarse con herramientas que no sabemos cuáles serán, con independencia de la continuidad del sistema que lo emitió.

## Objetivos {.unnumbered}

El objetivo general del trabajo fue **diseñar e implementar un sistema integrado de emisión, verificación y revocación de credenciales académicas digitales para la Universidad Nacional de Quilmes**, en dos fases: poner en funcionamiento y estabilizar el ecosistema Blockcerts original, y desarrollar a partir de esa experiencia una implementación propia que conserve la compatibilidad con los estándares y use la Blockchain Federal Argentina como red de anclaje.

Los objetivos específicos de la primera fase fueron containerizar el ecosistema original con versiones fijadas, poner en funcionamiento la generación, la emisión y el anclaje resolviendo las incompatibilidades con versiones actuales de sus dependencias —y contribuyendo los parches al proyecto de origen—, desplegar el verificador web configurado para la red de anclaje efectiva, e implementar un resolvedor de identidades descentralizadas.

Los de la segunda fase fueron implementar los siete servicios del sistema propio —generación, emisión y anclaje, verificación, portal de operación, autenticación, envío de credenciales y resolución de identidad—, junto con un asistente de configuración, el mecanismo de revocación, la validación del anclaje sobre la red federada con su comparación frente a una red pública, y la preparación del despliegue productivo.

El trabajo se organizó además alrededor de tres hipótesis, que la Parte III contrasta:

**H1.** Es posible desarrollar una implementación propia que no reutilice el código del ecosistema y que, sin embargo, produzca credenciales verificables por herramientas de terceros.

**H2.** La Blockchain Federal Argentina es una red de anclaje viable para credenciales académicas de una universidad pública, equivalente en garantías a una red pública y sin costo de adquisición de gas para la institución.

**H3.** Es posible construir y mantener un sistema de esta complejidad delegando en agentes la escritura de código y de pruebas, siempre que las decisiones de diseño permanezcan a cargo del desarrollador y queden registradas antes de implementarse.

## Organización del documento {.unnumbered}

El informe se organiza en tres partes y cinco anexos.

La **Parte I** establece el marco conceptual, con un criterio de recorte declarado: entra solamente lo que las otras dos partes usan. Sus seis capítulos forman una cadena, donde cada uno abre sobre lo que el anterior dejó sin resolver.

La **Parte II** describe el desarrollo. Empieza por la puesta en marcha del ecosistema original y las incompatibilidades que hubo que corregir; sigue con el capítulo que justifica reimplementar, que es la bisagra de la parte; y describe después la arquitectura, los tres componentes centrales, la capa de operación y el método de trabajo empleado.

La **Parte III** presenta los resultados. Sus tres capítulos comparten estructura —diseño, material y método, resultados, amenazas a la validez y discusión— para que se lean como experimentos y no como relatos, y cada uno contrasta una de las hipótesis.

Los **anexos** contienen la documentación de diseño y las instrucciones de instalación, configuración y uso que el reglamento exige cuando el trabajo incluye código fuente, la referencia detallada del formato del documento y de la prueba, y el inventario de la evidencia sobre la que la Parte III se apoya.

Una advertencia de lectura. Las tres partes están escritas para leerse en orden, pero **la Parte III fue la primera que se escribió**, y las otras dos llevan sus marcas: varias secciones del marco conceptual existen porque un resultado las volvió necesarias, y la Parte II declara en más de un lugar qué se hizo mal antes de hacerlo bien. Es deliberado. Un informe que solo describe el estado final del sistema oculta precisamente lo que el trabajo aprendió.
