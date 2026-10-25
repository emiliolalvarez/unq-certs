# El pipeline de emisión

El proceso de emisión es el recorrido que va de una planilla de egresados a un conjunto de credenciales firmadas, ancladas y entregadas. Este capítulo describe las etapas que lo componen y cómo se articulan mediante un contexto compartido, que se actualiza progresivamente a medida que avanza el proceso. Cada etapa incorpora nueva información o completa una operación necesaria, sin revertir las acciones ya realizadas.

![Las trece acciones del pipeline, agrupadas por consumo de tiempo, según las mediciones realizadas.](figuras/pipeline-emision.svg){width=100%}

```{=typst}
<fig-pipeline>
```

La figura ya adelanta el resultado que conviene tener presente al leer lo que sigue: **el trabajo propio del sistema es una fracción mínima del tiempo de una emisión**. Todo lo que se describe en las dos primeras secciones ocupa, en régimen, menos del dos por ciento.

## De la plantilla al certificado sin firmar

Una plantilla es un certificado completo con marcadores en los lugares donde van los datos de cada persona. El servicio de generación la copia por cada destinatario, sustituye los marcadores y valida el resultado contra el esquema del formato.

Dos decisiones de este tramo tienen consecuencias que aparecen mucho más adelante.

La primera es que **la plantilla declara, de forma definitiva, qué términos van a formar parte de la prueba criptográfica, y ni la generación ni la firma modifican esa declaración**. Esta declaración se define mediante el campo `@context` del documento, cuyo funcionamiento se presentó en capítulos anteriores. La responsabilidad de definirlo recae en quien diseña la plantilla, ya que es quien determina qué términos forman parte del contenido protegido por la prueba criptográfica, y no en el sistema que la procesa.

Esta decisión, aunque adecuada desde el punto de vista del diseño, introduce un riesgo: si la plantilla omite la definición de algún término, el sistema puede continuar procesando el documento sin detectar esa omisión. Como se verá más adelante, esta situación no constituye únicamente un problema de conformidad con el estándar, sino que puede tener consecuencias directas sobre la seguridad. En particular, la ausencia de una definición de vocabulario permitió que determinados datos quedaran fuera de la protección criptográfica, dando lugar a una vulnerabilidad que fue identificada en una etapa posterior del trabajo.

La segunda es que la validación contra el esquema comprueba **estructura**, no interoperabilidad. Un certificado puede satisfacer el esquema y ser rechazado por una herramienta ajena (por ejemplo, por usar una suite de firma que el esquema no prohíbe pero que ese verificador no reconoce, o una lista de revocación más corta que el mínimo que exige), que es exactamente lo que ocurrió durante el desarrollo.

## Encolado y consumo por lotes

La generación publica los certificados sin firmar en una cola; el emisor los consume. El consumidor acumula mensajes hasta llenar un lote o hasta agotar un tiempo de espera, lo que ocurra primero.

Esos dos parámetros gobiernan el compromiso central del sistema: **un lote más grande abarata cada credencial, pero demora más en cerrarse**; uno más chico responde antes, pero cuesta más por unidad. Medido en la práctica, el costo por credencial decae en proporción inversa al tamaño del lote, y el tiempo de espera resulta ser un problema de configuración, no de la red.

Ese segundo punto se descubrió midiendo, y vale registrarlo. Una emisión de un solo certificado con la configuración por defecto tardaba treinta y cuatro segundos, de los cuales treinta eran el consumidor esperando mensajes que nunca iban a llegar. **Lo que parecía latencia de la red era un tiempo de espera mal dimensionado para el caso de uso**, y no se habría detectado sin instrumentar la emisión desde afuera.

## Del lote a la cadena

Con el lote reunido, el emisor canoniza cada documento, lo hashea, y construye con los hashes el árbol de Merkle. La implementación del árbol es propia y breve, deliberadamente. Es un algoritmo de pocas líneas, y depender de una biblioteca para él habría agregado una dependencia sin reducir nada que valga la pena.

Luego comprueba el saldo de la cuenta emisora, arma la transacción de anclaje —la cuenta emisora envía una transacción a sí misma, con la raíz del árbol de Merkle por contenido—, la firma, la difunde y espera la confirmación.

Tres observaciones sobre este tramo, las tres surgidas de medirlo.

**La comprobación de saldo no es portable entre cadenas.** Lo que en una red equivale a varios anclajes de margen, en otra no alcanza para uno.

**La espera de confirmación también.** El problema real es que el sistema confunde dos cosas distintas: «todavía no sé si la transacción se confirmó» y «la transacción falló». Como el envío ya ocurrió antes de iniciar la espera, al agotarse el plazo **la escritura en la cadena puede haber ocurrido igual, y no hay forma de deshacerla**. Al tratar ese «no sé» como un «falló», el sistema descarta los certificados y los manda a reintentar, pero el anclaje original queda pagado y grabado para siempre en la cadena, sin ningún certificado que lo reclame.

**El sistema no usa las funciones de alto nivel de la biblioteca de red para armar y firmar la transacción.** Construye el diccionario de la transacción a mano, y usa la biblioteca solo para las operaciones mínimas de bajo nivel: consultar saldo, firmar y enviar. La decisión evita la clase de incompatibilidad documentada en capítulos anteriores —la migración de interfaz que rompió el emisor original— a cambio de escribir a mano lo que las funciones de alto nivel harían.

## La inserción de la prueba

Confirmada la transacción, el emisor genera para cada certificado su camino de inclusión, lo reúne con la raíz, el hash y la referencia a la transacción, lo codifica y lo inserta en el documento.

Recién entonces el certificado está completo, y a partir de ahí **es inmutable en el sentido fuerte**: cualquier modificación posterior, incluso una que parezca inocua, lo invalida.

## La entrega

La última etapa del proceso corresponde a la publicación y entrega de las credenciales, y es la que permite que la persona egresada acceda al resultado de la emisión. Una vez generada y firmada, la credencial se almacena y queda disponible a través de una dirección pública. A continuación, se genera un certificado en formato PDF que incorpora un código QR vinculado a esa dirección, y se encola el envío de una notificación al titular.

Es importante distinguir entre la credencial digital y su representación en PDF. **El PDF no constituye la credencial en sí misma**, sino una representación visual e imprimible de ella. La credencial es el documento digital firmado criptográficamente, cuyo contenido y autenticidad pueden verificarse mediante los mecanismos definidos por el estándar. El código QR permite acceder a ese documento y establece un vínculo entre el certificado que una persona puede consultar o imprimir y la credencial que un sistema informático puede verificar.

El PDF ofrece un formato familiar para las personas egresadas y compatible con las prácticas habituales de las instituciones educativas, pero no forma parte de los mecanismos esenciales del modelo de credenciales verificables, cuya validez depende del documento digital y de su prueba criptográfica, no de su representación imprimible.
