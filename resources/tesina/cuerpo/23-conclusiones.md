# Conclusiones {.unnumbered}

## Contraste de las hipótesis {.unnumbered}

**H1 se confirma en ambas direcciones.** Los seis certificados emitidos por la implementación de referencia resultaron válidos ante el verificador propio, y un certificado propio resultó válido ante esa implementación, tanto invocada como biblioteca como ejecutada en un navegador. Una implementación que no comparte una línea de código con el ecosistema produce y consume sus mismos documentos.

La confirmación, sin embargo, no es el resultado. **La implementación no era interoperable al comenzar el experimento**, y cinco defectos lo impedían; tres de ellos eran invisibles para cualquier prueba interna, y uno era una vulnerabilidad. La hipótesis es cierta, pero lo que el trabajo aprendió está en lo que hizo falta para volverla cierta.

**H2 se confirma y se precisa en tres puntos.** En costo de gas las dos redes son equivalentes: la diferencia del cuatro por ciento se explica íntegramente por el conjunto de reglas de cada una. En previsibilidad, la red federada es superior, con un peor caso de una vez y media su valor típico frente a entre cuatro y doce veces. Y en modelo de acceso al gas son cualitativamente distintas, porque la red federada lo aprovisiona a las entidades registradas: el costo de adquisición para la institución es efectivamente nulo, que es lo que la hipótesis afirma.

Para emisión institucional, donde hay una persona esperando que un trámite concluya, la previsibilidad pesa más que la mediana. **Como red de anclaje, la Blockchain Federal Argentina no es solo viable: para este caso de uso es preferible.**

Esa conclusión arrastra una contrapartida que corresponde declarar junto a ella: un certificado anclado allí no es verificable hoy por una herramienta estándar, no por el certificado sino porque el verificador no puede consultar la red. **La disyuntiva es real: la Universidad elige entre una red que le conviene operativamente y una que sus contrapartes pueden verificar sin configuración previa.** La vía para eliminarla está identificada, es acotada, y no depende del proyecto.

**H3 se sostiene con dos calificaciones.** A favor: existe un registro de especificación anterior a la implementación, las decisiones de diseño quedaron escritas antes del código, la fase de verificación detectó siete hallazgos críticos en tres ciclos y auditó además el cumplimiento del propio método, y la cobertura de pruebas es sustantiva y ejecutable sin infraestructura.

En contra: **la precedencia no se puede demostrar con el historial del repositorio**, porque los artefactos ingresaron en bloque; **dos de los siete servicios no tienen pruebas**, y son los dos que no están en Python; y **el método no detecta defectos de integración entre servicios**, donde el trabajo registra su falla más costosa.

La formulación que la evidencia sostiene es más acotada que la original: el método conserva la trazabilidad de las decisiones de diseño y es eficaz para los defectos internos a cada cambio, **pero no sustituye la verificación de integración entre servicios**.

## Contribuciones {.unnumbered}

Conviene distinguir lo construido, lo medido y lo devuelto.

**Lo construido** es un sistema de siete servicios que emite, verifica y revoca credenciales académicas conforme a los estándares, con la capa de operación institucional que el ecosistema de referencia no provee, y con una implementación del mecanismo de revocación que el estándar especifica y nadie había implementado en ese ecosistema.

**Lo medido** es la comparación entre la Blockchain Federal Argentina y una red pública para este caso de uso, en costo, previsibilidad y disponibilidad, con el instrumento y los datos incluidos en la entrega. No se encontró antecedente publicado de esa comparación para credenciales académicas sobre esa red.

**Lo devuelto** es una contribución al proyecto de origen, incorporada por sus mantenedores: las correcciones que permiten que el emisor de referencia funcione con versiones actuales de su biblioteca de acceso a la red.

Hay además dos resultados que el trabajo no buscaba y que probablemente sean lo más transferible de todo.

El primero es una **clase de vulnerabilidad**: cuando dos implementaciones difieren en cómo tratan un término que no saben interpretar —una aborta, la otra lo descarta en silencio—, un campo puede quedar fuera de la prueba criptográfica sin que nada lo delate. En este caso afectaba al vínculo entre una credencial y su estado de revocación.

El segundo es **metodológico**, y aparece tres veces en la Parte III con tres disfraces. El emisor y el verificador propios compartían el malentendido que ocultaba el defecto; dos umbrales estaban calibrados contra la única cadena en la que el sistema había corrido; y el dato de prueba no era representativo del de producción. Los tres son lo mismo: **un sistema evaluado contra sus propios supuestos no puede descubrir cuáles son sus supuestos.** Ni la especificación previa lo resuelve, porque se escribe desde adentro, ni las pruebas automatizadas, porque sus datos se eligen desde adentro. Lo único que lo resolvió, las tres veces, fue el contacto con algo externo.

## Limitaciones {.unnumbered}

**El sistema no está en producción.** Corre sobre certificados autofirmados y un dominio local, y el objetivo de preparar el despliegue productivo se cumplió parcialmente: existen la guía, la separación de secretos y la configuración necesaria, pero no el despliegue sobre el dominio institucional con certificados de una autoridad reconocida.

**No se emitió ninguna credencial institucional.** Todos los certificados producidos provienen del desarrollo y de las campañas de medición. El sistema no fue puesto a prueba por su uso real, que es la prueba que ninguna de las tres hipótesis reemplaza.

**Las mediciones son sobre redes de prueba**, desde una sola ubicación y en una ventana acotada. La red federada se midió a través del nodo que opera la Universidad, no en su conjunto.

**La interoperabilidad quedó demostrada sobre una red pública, no sobre la federada**, por las tres barreras que la Parte III documenta.

**El corpus del análisis de proceso es chico**: tres ciclos completos, un solo autor, un solo proyecto. Las conclusiones no se extrapolan a otra escala ni a un equipo.

## Trabajo futuro {.unnumbered}

Cuatro tareas están identificadas con precisión y son acotadas.

**Las contribuciones pendientes al proyecto de origen.** Cuatro, de las cuales la más valiosa —permitir cabeceras personalizadas al consultar un nodo— no es específica de esta red y resuelve una carencia general de la biblioteca. Que una contribución previa de este trabajo haya sido incorporada en ocho días vuelve razonable esperar que corran la misma suerte, y es lo que eliminaría la disyuntiva que la conclusión sobre H2 declara.

**Las dos correcciones de portabilidad**, que expresen el tiempo de espera de confirmación y el umbral de saldo en unidades de la cadena en la que corren, y que dejen un lote no confirmado en reconciliación pendiente en lugar de descartarlo.

**La corrección del grafo de verificación**, retirando la dependencia de revocación de los pasos donde no corresponde, para que el informe de una credencial revocada conserve el diagnóstico sobre su integridad.

**Las pruebas de los dos servicios que no las tienen**, y la precarga de los vocabularios en la imagen del emisor, para que una emisión no dependa de que dos servidores externos respondan.

Más allá de esas cuatro, quedan planteadas la puesta en producción sobre el dominio institucional, la integración con los sistemas de gestión académica de la Universidad —que quedó explícitamente fuera del alcance— y la evaluación del flujo con una billetera de credenciales, que la primera fase ya había dejado anotada como pendiente.

Por último, una recomendación de método que el trabajo paga con evidencia propia: **los artefactos de especificación deben versionarse junto al código que especifican.** Una trazabilidad que un tercero no puede verificar sobre el repositorio no cumple su función, por completa que sea.
