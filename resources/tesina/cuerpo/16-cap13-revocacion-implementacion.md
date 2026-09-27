# La implementación de la revocación

El capítulo 5 estableció el mecanismo: el estado de vigencia vive fuera del documento, el documento apunta a su posición, y la lista de estado es ella misma una credencial firmada. Este capítulo trata cómo se implementó, y arranca con una precisión que conviene sostener de punta a punta:

> **No existe un documento de lista almacenado.** El mapa de bits es el formato de publicación, no el de almacenamiento. El estado vive en la base de datos de forma relacional y la lista se construye y se firma en cada consulta.

Es una distinción que se pierde fácil al leer la especificación, que habla de la lista como un objeto, y tiene consecuencias prácticas en todo lo que sigue.

## Dónde vive el estado

El estado de revocación son filas: una por credencial, con su posición asignada, su estado y —si fue anulada— cuándo y por qué motivo. Las listas, por su parte, son otra tabla con su capacidad y un número de versión.

Esa forma tiene tres ventajas sobre almacenar el mapa de bits.

**Se puede consultar.** Saber qué credenciales están revocadas, desde cuándo y por qué es una pregunta administrativa corriente, y sobre un mapa de bits comprimido no se responde.

**Se puede auditar.** Una revocación deja rastro con su fecha y su motivo. Un bit no.

**No hay dos fuentes de verdad.** Si el mapa se almacenara, habría que mantenerlo sincronizado con el estado que lo origina, y toda sincronización es una oportunidad de divergencia.

El costo es que la lista hay que construirla en cada consulta, y la sección correspondiente muestra que es despreciable.

## La asignación de posiciones

Cuando se emite una credencial se le reserva una posición, tomando el bloqueo correspondiente sobre la lista para que dos emisiones simultáneas no reciban la misma.

Dos propiedades de esa asignación importan.

**La posición es absoluta.** No se deriva del tamaño de la lista ni de ningún otro parámetro: es un número que, una vez asignado, significa siempre lo mismo. De ahí se sigue algo que no es evidente y que este trabajo tuvo que verificar antes de creerlo: **ampliar la capacidad de una lista no desplaza ninguna posición y no invalida nada ya emitido**. Cuando el capítulo 16 obligó a llevar la capacidad al mínimo que exige la especificación, la ampliación fue una operación sobre la base de datos y los certificados existentes siguieron apuntando donde apuntaban.

**La reserva ocurre antes de firmar.** La acción que prepara el estado de revocación es la **primera** del pipeline, anterior a la canonicalización. Eso es deliberado y es el punto de diseño más importante del capítulo: como el bloque de estado ya está en el documento cuando se canoniza, **entra en el hash y termina anclado**, y el par formado por la dirección de la lista y la posición queda tan inmutable como el certificado mismo. Ni siquiera el emisor puede alterarlo después.

Esa era la intención. El capítulo 16 documenta que durante mucho tiempo no se cumplió: el bloque estaba en el documento y en el orden correcto, pero el vocabulario que lo define no estaba declarado en la plantilla, de modo que la canonicalización lo descartaba en silencio y el hash no lo cubría. **La acción estaba en el lugar correcto del pipeline y aun así no lograba su objetivo.** Hay ahora una prueba que fija esa garantía comprobando que los términos entren efectivamente en el hash, y no solo que el orden de las acciones sea el previsto.

## Revocar

Revocar es marcar la fila con su fecha y su motivo, e incrementar la versión de la lista. No hay transacción en la red, no hay documento que reescribir, y el certificado emitido no se toca —es, de hecho, intocable—.

Conviene apreciar lo que el diseño logra acá, porque el planteo del capítulo 5 lo hacía parecer imposible: **la institución anula una credencial con una escritura en su propia base de datos, sin pagar nada, sin enterarse de quién verifica y sin publicar a quiénes se la anuló.**

## Construir la lista en cada consulta

Cuando alguien pide la lista, el emisor lee qué posiciones están revocadas, arma el mapa de bits, lo comprime, lo codifica, construye con eso una credencial verificable, la firma y la devuelve.

El costo de hacerlo en cada pedido es bajo: una lista de la capacidad mínima ocupa dieciséis kilobytes sin comprimir, y comprime a una fracción mínima porque casi todos sus bits son cero. No hay caché, y la ausencia de caché es una decisión y no una omisión: **una lista de revocación servida desde caché puede informar que una credencial revocada sigue vigente**, que es precisamente el error que el mecanismo existe para evitar.

## Publicar

La lista se publica en una dirección pública, sin autenticación, porque quien la consume no es la institución sino cualquiera que verifique.

Ese «cualquiera» es más exigente de lo que parece, y el capítulo 16 lo documenta con dos de sus cinco defectos. Un verificador de terceros corre **en el navegador de quien verifica**, en un origen distinto, y el navegador bloquea la lectura si la respuesta no la autoriza explícitamente. Y antes de eso, **la sola presencia del campo de estado en un certificado dispara la verificación completa de la lista**: se descarga, se instancia como credencial y se le corre la verificación entera antes de leer un solo bit. Una lista que falle cualquiera de esas comprobaciones hace que **todos** los certificados que la referencian sean rechazados.

## La migración de la suite de firma

La lista se firma hoy con una suite estándar de firma directa sobre la misma curva y la misma clave que el emisor usa para firmar transacciones.

No siempre fue así, y el motivo del cambio merece registrarse porque no fue una mejora sino una corrección. La elección original se había justificado frente a la suite del certificado —correctamente: la lista cambia con cada revocación y anclarla costaría una transacción por cambio—, pero **sin evaluar la suite estándar que cumplía el mismo requisito y además era interoperable**. El error no estuvo en la comparación sino en el conjunto de alternativas que se comparó, y solo se hizo visible al ejecutar contra una implementación ajena.

El detalle de qué se firma sigue el esquema habitual: el documento se parte en dos —las opciones de la prueba por un lado, el contenido por el otro—, cada mitad se canoniza y se hashea por separado, y la firma cubre la concatenación de ambos hashes. La suite es el tipo de la prueba, sin envoltorio, y la firma viaja en su propio campo.

El resultado de esa migración es el que cierra el círculo en el capítulo 16: la implementación de referencia **validó la firma de nuestra lista de revocación**, que es la comprobación que más importa de las que hace, porque es la única en la que un sistema ajeno acepta algo que este sistema produjo por su cuenta.
