# Revocación de credenciales inmutables: StatusList2021

El anclaje prueba que un documento existía y no cambió: es una afirmación sobre el pasado que nada puede alterar. Pero una institución necesita poder anular lo que emitió —un título otorgado por error, una credencial obtenida con documentación falsa—. La fuerza misma del anclaje es lo que se lo impide.

Este capítulo trata esa tensión y el mecanismo que la resuelve.

## La tensión

Enunciada de la manera obvia, la tensión es paradójica: el sistema hace los documentos inalterables y a la vez necesita alterarlos. Así planteada, la problemática no tendría solución.

Sin embargo, lo que el anclaje fija es **que el documento existía con un determinado contenido en una determinada fecha**, y eso debe seguir siendo cierto para siempre. De hecho conviene que lo sea: revocar un título no borra que fue otorgado. Lo que la institución necesita cambiar no es el documento sino **un hecho externo a él**: su vigencia.

Planteado así, la solución se vuelve evidente. **El estado de vigencia no debe estar en el documento, sino ser algo a lo que el documento apunta.** El documento dice, de manera inmutable, dónde se consulta su estado; el estado vive fuera y cambia.

Quedan entonces dos preguntas: dónde vive ese estado, y cómo se protege el vínculo entre el documento y su casilla.

## Enfoques posibles

Hay tres maneras de organizar ese estado externo, y se distinguen sobre todo por lo que le cuestan a la privacidad de quien presenta la credencial.

**Consultar al emisor.** El documento apunta a un servicio que responde si esa credencial sigue vigente. Es simple, y reintroduce exactamente el problema que el capítulo 1 planteaba: el emisor vuelve a ser intermediario permanente. Peor aún, **se entera de cada verificación**: sabe cuándo alguien presenta su título y ante quién, lo cual es información que no tiene por qué tener.

**Publicar la lista de revocados.** El emisor publica los identificadores anulados y quien verifica consulta esa lista. Elimina la consulta en línea, pero **revela a todo el mundo qué credenciales fueron anuladas y de quiénes**. Una lista de revocados de una universidad es un registro público de personas a las que se les quitó un título.

**Publicar el estado de todas.** El emisor publica un registro que cubre a todas las credenciales, vigentes y anuladas, y cada una apunta a su posición. Quien verifica descarga el registro entero y lee la posición que le interesa.

El tercero es el que adopta el estándar [@w3c-status-list], y su ventaja sobre el segundo es sutil pero decisiva: **quien verifica descarga el estado de todos para leer el de uno**. Lo que se descarga no es una lista de identificadores sino una secuencia de valores binarios, uno por credencial, sin ningún dato que permita reconocer a quién pertenece cada posición. El emisor no puede saber por cuál preguntaron, y quien observa la descarga tampoco.

## El mecanismo

La forma concreta es un mapa de bits. Cada credencial tiene asignada una posición; el bit en esa posición vale cero si está vigente y uno si fue anulada. El documento emitido declara dos datos: **en qué lista está y en qué posición**.

Un mapa de bits para muchas credenciales es un objeto grande solo en apariencia: ocupa un bit por credencial, así que ciento treinta y un mil credenciales entran en dieciséis kilobytes sin comprimir. Y como la abrumadora mayoría de los bits valen cero, se comprime a una fracción mínima de eso. Comprimido y codificado en texto, el registro completo viaja como una cadena dentro de un documento JSON.

Dos detalles de la implementación conviene anticipar acá, pero que se desarrollarán en detalle durante la Parte II:

**La posición es absoluta.** La asignación no depende del tamaño de la lista, de modo que ampliarla no desplaza ninguna posición ya asignada ni invalida nada emitido.

**No existe un documento de lista almacenado.** El mapa de bits es el formato de publicación, no el de almacenamiento: el estado se guarda de forma relacional y la lista se construye en cada consulta.

## Privacidad de rebaño y capacidad mínima

Que el emisor no sepa por cuál credencial preguntaron descansa en un supuesto que conviene hacer explícito: **que la lista sea grande**.

Si una lista tuviera diez posiciones y una institución emitiera diez credenciales, descargarla no ocultaría nada, porque quien observa sabe que quien la descargó tiene una de esas diez. La protección no viene de la descarga sino de **la cantidad de credenciales entre las que la de uno se confunde**. Se la llama privacidad de rebaño, por analogía con el animal que se esconde en la manada.

Por eso la especificación fija una **capacidad mínima**, y no la deja a criterio de quien implementa: una lista más corta que ese piso no protege a nadie, y publicarla daría una falsa sensación de privacidad. El piso es de 131.072 posiciones.

No es una recomendación: las herramientas del ecosistema **rechazan una lista más corta sin siquiera leerla**.

## La lista es ella misma una credencial verificable

Queda un problema que el mecanismo, tal como se describió, deja abierto. Si quien verifica descarga un registro de estado de una dirección web, **¿qué le impide a cualquiera servir un registro falso?**

La respuesta del estándar es que la lista **no es un archivo de datos sino una credencial verificable por derecho propio**: un documento con emisor, contenido y firma, que quien verifica comprueba antes de leer un solo bit. Si la firma no corresponde al emisor del certificado, la lista se descarta.

Esa decisión tiene dos consecuencias que el trabajo encontró de frente.

La primera es que **la lista necesita una suite de firma propia**, distinta de la que firma el certificado. La prueba de Merkle del capítulo 4 exige anclar en una red, y si la lista cambia con cada revocación, anclarla costaría una transacción por cada cambio. Hace falta, entonces, una suite de firma directa, sin anclaje.

Qué suite de firma elegir parece un detalle interno y no lo es. La sola presencia del campo de estado en un certificado hace que las herramientas del ecosistema verifiquen la firma de la lista completa antes de leer un solo bit, así que una suite que no reconozcan hace que **todos** los certificados sean rechazados.

La segunda consecuencia es que quien publica la lista debe habilitar que se la pueda leer desde otro sitio. Un verificador de terceros corre en el navegador de quien verifica, y ese navegador bloquea por defecto cualquier lectura hacia un origen distinto del propio, salvo que el servidor que responde la autorice explícitamente —la restricción que la web conoce como CORS—.

El planteo inicial hacía parecer imposible lo que este diseño consigue: **la institución puede anular una credencial sin pagar una transacción, sin enterarse de quién la verifica y sin publicar la lista de a quiénes se la anuló**, y el documento emitido sigue siendo exactamente el mismo que se ancló.
