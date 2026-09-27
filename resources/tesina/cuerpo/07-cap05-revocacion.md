# Revocación de credenciales inmutables: StatusList2021

El capítulo anterior cerró con una negación: el anclaje prueba que un documento existía y no cambió, y eso es una afirmación sobre el pasado que nada puede alterar. Pero una institución necesita poder anular lo que emitió —un título otorgado por error, una credencial obtenida con documentación falsa— y la fuerza misma del anclaje es lo que se lo impide.

Este capítulo trata esa tensión y el mecanismo que la resuelve.

## La tensión

Conviene enunciarla con precisión, porque su forma aparente es paradójica y su forma real no lo es.

La versión aparente: el sistema hace los documentos inalterables y a la vez necesita alterarlos. Así planteado no tiene solución.

La versión real: lo que el anclaje fija es **que el documento existía con ese contenido en esa fecha**. Eso debe seguir siendo cierto para siempre, y de hecho conviene que lo sea —revocar un título no borra que fue otorgado—. Lo que la institución necesita cambiar no es el documento sino **un hecho externo a él**: si sigue vigente.

Planteado así, la solución se vuelve evidente: **el estado de vigencia no debe estar en el documento, sino ser algo a lo que el documento apunta**. El documento dice, de manera inmutable, dónde se consulta su estado; el estado vive fuera y cambia.

Esa es la estructura de la solución, y trae dos preguntas: dónde vive el estado, y cómo se protege el vínculo entre el documento y su casilla. La segunda es la que el capítulo 16 encontró rota.

## Enfoques posibles

Hay tres maneras de organizar ese estado externo, y se distinguen sobre todo por lo que le cuestan a la privacidad de quien presenta la credencial.

**Consultar al emisor.** El documento apunta a un servicio que responde si esa credencial sigue vigente. Es simple, y reintroduce exactamente el problema que el capítulo 1 planteaba: el emisor vuelve a ser intermediario permanente. Peor aún, **se entera de cada verificación**: sabe cuándo alguien presenta su título y ante quién, lo cual es información que no tiene por qué tener.

**Publicar la lista de revocados.** El emisor publica los identificadores anulados y quien verifica consulta esa lista. Elimina la consulta en línea, pero **revela a todo el mundo qué credenciales fueron anuladas y de quiénes**. Una lista de revocados de una universidad es un registro público de personas a las que se les quitó un título.

**Publicar el estado de todas.** El emisor publica un registro que cubre a todas las credenciales, vigentes y anuladas, y cada una apunta a su posición. Quien verifica descarga el registro entero y lee la posición que le interesa.

El tercero es el que adopta el estándar [@w3c-status-list], y su ventaja sobre el segundo es de una sutileza que conviene no pasar por alto: **quien verifica descarga el estado de todos para leer el de uno**, de modo que el emisor no puede saber por cuál preguntaron, y quien observa la descarga tampoco.

## El mecanismo

La forma concreta es un mapa de bits. Cada credencial tiene asignada una posición; el bit en esa posición vale cero si está vigente y uno si fue anulada. El documento emitido declara dos datos: **en qué lista está y en qué posición**.

Un mapa de bits para muchas credenciales es un objeto grande solo en apariencia. Ocupa un bit por credencial —ciento treinta y un mil credenciales entran en dieciséis kilobytes sin comprimir—, y como la abrumadora mayoría de los bits valen cero, se comprime a una fracción mínima de eso. Comprimido y codificado en texto, el registro completo viaja como una cadena dentro de un documento JSON.

Dos detalles de la implementación merecen mencionarse acá porque el capítulo 13 los retoma. El primero es que **la posición es absoluta**: la asignación no depende del tamaño de la lista, de modo que ampliarla no desplaza ninguna posición ya asignada y no invalida nada emitido. El segundo es que **no existe un documento de lista almacenado**: el mapa de bits es el formato de publicación, no el de almacenamiento; el estado se guarda de forma relacional y la lista se construye en cada consulta.

## Privacidad de rebaño y capacidad mínima

La protección descrita más arriba descansa en un supuesto que conviene hacer explícito: **que la lista sea grande**.

Si una lista tuviera diez posiciones y una institución emitiera diez credenciales, descargarla no ocultaría nada: quien observa sabe que quien la descargó tiene una de esas diez. La protección no viene de la descarga sino de **la cantidad de credenciales entre las que la de uno se confunde** —lo que se llama privacidad de rebaño, por analogía con el animal que se esconde en la manada—.

Por eso la especificación fija una **capacidad mínima**, y no la deja a criterio de quien implementa: una lista más corta que ese piso no protege a nadie, y publicarla daría una falsa sensación de privacidad. El piso es de 131.072 posiciones.

Es una exigencia que se hace cumplir, además de declararse. El capítulo 16 documenta que las herramientas del ecosistema **rechazan una lista más corta sin siquiera leerla**, y que este sistema tenía una capacidad por debajo del piso, con lo cual ninguno de sus certificados era verificable por un tercero.

## La lista es ella misma una credencial verificable

Queda un problema que el mecanismo, tal como se describió, deja abierto. Si quien verifica descarga un registro de estado de una dirección web, **¿qué le impide a cualquiera servir un registro falso?**

La respuesta del estándar es que la lista **no es un archivo de datos sino una credencial verificable por derecho propio**: un documento con emisor, contenido y firma, que quien verifica comprueba antes de leer un solo bit. Si la firma no corresponde al emisor del certificado, la lista se descarta.

Esa decisión tiene dos consecuencias que el trabajo encontró de frente.

La primera es que **la lista necesita una suite de firma**, y no puede usar la misma que el certificado. La prueba de Merkle del capítulo 4 exige anclar en una red, y la lista cambia con cada revocación: anclarla costaría una transacción por cada cambio. Hace falta una firma directa, sin anclaje. Cuál elegir parece un detalle interno y no lo es: el capítulo 16 muestra que elegir una suite que el ecosistema no reconoce hace que **todos** los certificados sean rechazados, porque la sola presencia del campo de estado dispara la verificación completa de la lista.

La segunda es que la lista debe ser **alcanzable** por quien verifica, que no es el emisor ni está en su red. Suena trivial hasta que se advierte que un verificador de terceros se ejecuta en el navegador de quien verifica, sujeto a las restricciones que el navegador impone a las lecturas entre orígenes distintos. Ese fue el quinto defecto del capítulo 16, y el único que no se manifiesta fuera de un navegador.

Conviene cerrar señalando lo que este diseño logra y que el planteo inicial hacía parecer imposible: **la institución puede anular una credencial sin pagar una transacción, sin enterarse de quién la verifica y sin publicar la lista de a quiénes se la anuló**, y el documento emitido sigue siendo exactamente el mismo que se ancló.
