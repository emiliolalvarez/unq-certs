# Integridad documental: canonicalización y hashing

La prueba de una credencial verificable se apoya en un hash del documento: un valor corto que cambia si el documento cambia. Ese planteo, que parece elemental, esconde un problema que ocupa este capítulo entero. **Un hash se calcula sobre bytes, y un documento JSON no tiene una única representación en bytes.**

## El problema de la forma

Dos archivos pueden expresar exactamente lo mismo y no coincidir en un solo byte. El orden de las claves de un objeto JSON no es significativo, así que dos serializaciones que las ordenan distinto son equivalentes. Los espacios y saltos de línea tampoco lo son. Un número entero puede escribirse con o sin parte decimal. Una cadena puede escapar caracteres de más de una manera. Nada de eso cambia lo que el documento dice; todo eso cambia su hash.

La consecuencia es que **no se puede hashear el documento tal como llega**. Si el emisor lo serializa de una manera y el verificador de otra, los hashes difieren y la credencial se rechaza aunque nadie la haya tocado. Y hay un riesgo peor en la dirección contraria: si el procedimiento no está bien definido, alguien podría construir dos documentos que dicen cosas distintas y producen el mismo hash.

Hace falta, entonces, un procedimiento que lleve cualquier representación de un documento a **una forma canónica única**, y hashear esa forma. Lo que se necesita es preciso: dos documentos que significan lo mismo deben producir la misma serialización, y dos que significan cosas distintas, serializaciones distintas.

## Del JSON al grafo

La solución que adopta el modelo de W3C no canoniza el JSON: canoniza lo que el JSON **significa**.

El capítulo 1 introdujo el campo de contexto como el diccionario que traduce las claves cortas del documento a definiciones universales. Ese mecanismo permite convertir el documento en un conjunto de afirmaciones elementales, cada una de la forma *sujeto, propiedad, valor*: que esta credencial tiene por sujeto a tal persona, que esa persona tiene por nombre tal cadena. El resultado es un grafo, y el grafo ya no conserva nada de la forma original: ni el orden de las claves, ni el anidamiento, ni los espacios.

Pasar del texto al grafo hace el problema tratable. **Canonizar un grafo es más fácil que canonizar un texto**, porque un grafo no tiene orden que preservar: hay que darle uno, y cualquier regla determinista sirve mientras todos usen la misma.

Tiene además una consecuencia que conviene enunciar con toda claridad:

> **Lo que el contexto no declara, no llega al grafo.** Un término que el documento incluye pero que el contexto no sabe interpretar no produce ninguna afirmación, y por lo tanto **no entra en la forma canónica y no queda cubierto por el hash**.

Desde el diseño es coherente: no se puede firmar lo que no se puede interpretar. En la operación es una trampa, porque el término sigue estando en el documento a la vista de cualquiera que lo lea, y nada indica que quedó fuera de la prueba.

## El algoritmo de canonicalización

El procedimiento estandarizado para esta tarea [@w3c-rdf-canon] toma un grafo —en este caso, el que representa al documento— y produce una serialización textual determinista.

La dificultad real es otorgar un orden a algo que no lo tiene. A eso se suma un segundo problema: el grafo puede contener nodos sin identificador propio, y hay que asignarles uno de manera que no dependa del orden en que aparecieron al recorrerlo.

Lo que importa para este trabajo no son sus pasos sino la propiedad que garantiza: **dos representaciones cualesquiera del mismo grafo producen exactamente la misma salida, carácter por carácter**.

Es una exigencia fuerte. Que dos implementaciones independientes, en lenguajes distintos y sin una línea de código en común, produzcan el mismo hash para el mismo certificado no puede ser casualidad: solo ocurre si las dos siguen el procedimiento al pie de la letra.

Sobre esa serialización se aplicará una función de hash cuyo resultado será una cadena de treinta y dos bytes que se empleará como identidad criptográfica del documento.

## Qué queda dentro y qué queda fuera

El hash no cubre todo el documento, y conviene precisar la frontera.

Queda **fuera la prueba misma**, por una razón obvia: la prueba contiene el hash, y no puede contenerse a sí misma. El documento se hashea sin ella y la prueba se agrega después.

Queda fuera, también, **todo término que el contexto no declare**, porque no llega a producir ninguna afirmación en el grafo.

Y queda dentro **el contexto mismo**. Eso es lo que vuelve el asunto irreversible. El contexto participa de la interpretación, la interpretación determina la forma canónica, y la forma canónica determina el hash. El contexto que el documento llevaba al firmarse queda fijado ahí. Agregarle después un vocabulario que falta cambia el hash y, por lo tanto, invalida la prueba.

De ahí una regla de operación que conviene tener presente desde el marco conceptual:

> Todo cambio que altere la forma canónica de un certificado —el vocabulario de la plantilla, la versión de la biblioteca que canoniza, la clave del emisor— **tiene efecto retroactivo sobre lo ya emitido**: no lo modifica, pero deja de poder verificarse. Lo emitido no se repara; se reemite.

## El riesgo de divergencia entre implementaciones

Un algoritmo especificado no es un algoritmo implementado. Toda la construcción descansa en un supuesto: que implementaciones distintas del mismo procedimiento produzcan salidas idénticas. Eso es una afirmación empírica, no una consecuencia de la especificación.

El sistema está expuesto a ese riesgo de divergencia por partida doble. El emisor canoniza en Python y las herramientas del ecosistema lo hacen en JavaScript, así que la interoperabilidad depende de que las dos bibliotecas coincidan. Dentro del propio sistema, además, el emisor y el verificador son procesos distintos con dependencias propias, de modo que **también pueden divergir entre sí**.

La divergencia interna ocurrió durante el desarrollo. El emisor y el verificador usaban dos versiones distintas de la misma biblioteca de canonicalización, y esas dos versiones producían salidas distintas para el vocabulario que usan los certificados reales. Como consecuencia, toda credencial recién emitida fallaba la verificación.

La solución fue fijar el rango de versión de esa biblioteca, de modo que el emisor y el verificador quedaran alineados entre sí, y agregar una prueba que comprueba que los dos servicios producen hashes idénticos sobre el mismo documento.

Esa prueba es distinta de las demás: no verifica una propiedad de un servicio, sino **un acuerdo entre dos servicios**. Es la única prueba de la batería que falla si dos componentes que funcionan bien por separado dejan de entenderse.
