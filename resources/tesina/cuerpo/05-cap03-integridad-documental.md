# Integridad documental: canonicalización y hashing

La prueba de una credencial verificable se apoya en un hash del documento: un valor corto que cambia si el documento cambia. Ese planteo, que parece elemental, esconde un problema que ocupa este capítulo entero. **Un hash se calcula sobre bytes, y un documento JSON no tiene una única representación en bytes.**

## El problema de la forma

Dos archivos pueden expresar exactamente lo mismo y no coincidir en un solo byte. El orden de las claves de un objeto JSON no es significativo, de modo que dos serializaciones que las ordenan distinto son equivalentes. Los espacios y saltos de línea tampoco lo son. Un número entero puede escribirse con o sin parte decimal. Una cadena puede escapar caracteres de más de una manera. Nada de eso cambia lo que el documento dice; todo eso cambia su hash.

La consecuencia es que **no se puede hashear el documento tal como llega**. Si el emisor lo serializa de una manera y el verificador de otra, los hashes difieren y la credencial se rechaza aunque nadie la haya tocado. Y al revés, y peor: si el procedimiento no está bien definido, alguien podría construir dos documentos que dicen cosas distintas y producen el mismo hash.

Hace falta, entonces, un procedimiento que lleve cualquier representación de un documento a **una forma canónica única**, y hashear esa forma. La propiedad que se necesita es precisa: dos documentos que significan lo mismo deben producir la misma serialización, y dos que significan cosas distintas, serializaciones distintas.

## Del JSON al grafo

La solución que adopta el modelo de W3C no canoniza el JSON: canoniza lo que el JSON **significa**.

El capítulo 1 introdujo el campo de contexto como el diccionario que traduce las claves cortas del documento a definiciones universales. Ese mecanismo permite convertir el documento en un conjunto de afirmaciones elementales, cada una de la forma *sujeto, propiedad, valor* —que esta credencial tiene por sujeto a tal persona, que esa persona tiene por nombre tal cadena—. El resultado es un grafo, y el grafo ya no conserva nada de la forma original: ni el orden de las claves, ni el anidamiento, ni los espacios.

Ese cambio de nivel es lo que hace el problema tratable. **Canonizar un grafo es más fácil que canonizar un texto**, porque un grafo no tiene orden que preservar: hay que darle uno, y cualquier regla determinista sirve mientras todos usen la misma.

Tiene, además, una consecuencia que conviene enunciar acá con toda claridad porque el capítulo 16 la convierte en una vulnerabilidad:

> **Lo que el contexto no declara, no llega al grafo.** Un término que el documento incluye pero que el contexto no sabe interpretar no produce ninguna afirmación, y por lo tanto **no entra en la forma canónica y no queda cubierto por el hash**.

Visto desde el diseño, es coherente: no se puede firmar lo que no se puede interpretar. Visto desde la operación, es una trampa, porque el término sigue estando en el documento a la vista de cualquiera que lo lea, y nada en el documento indica que quedó fuera de la prueba.

## El algoritmo de canonicalización

El procedimiento estandarizado para esta tarea [@w3c-rdf-canon] toma el grafo y produce una serialización textual determinista. Su dificultad real es la que se acaba de mencionar —dar un orden a algo que no lo tiene— y se complica cuando el grafo contiene nodos sin identificador propio, que deben recibir uno de forma que no dependa de cómo se los encontró.

Lo que importa para este trabajo no son sus pasos sino la propiedad que garantiza: **dos representaciones cualesquiera del mismo grafo producen exactamente la misma salida, carácter por carácter**. Esa es una exigencia fuerte, y la magnitud de su exigencia es lo que hace del capítulo 16 una prueba concluyente: que una implementación en Python y otra en JavaScript, sin una línea de código en común, produzcan el mismo hash para el mismo certificado es una coincidencia que no puede ser casual.

Sobre esa serialización se aplica una función de hash, y el resultado de treinta y dos bytes es lo que el resto del sistema usa como identidad criptográfica del documento.

## Qué queda dentro y qué queda fuera

El hash no cubre todo el documento, y la frontera merece enunciarse porque tres de los resultados del trabajo viven en ella.

Queda **fuera** la prueba misma, por una razón obvia: la prueba contiene el hash, y no puede contenerse a sí misma. El documento se hashea sin ella y la prueba se agrega después.

Queda fuera, también, **todo término que el contexto no declare**, por lo dicho más arriba.

Y queda dentro, en cambio, **el contexto mismo**. Esto es lo que vuelve el asunto irreversible: como el contexto participa de la interpretación y esta determina la forma canónica, el contexto que el documento llevaba en el momento de firmarse queda fijado por el hash. Agregarle después un vocabulario que falta cambia el hash y, por lo tanto, invalida la prueba.

De ahí una regla de operación que el trabajo encontró primero como problema y que conviene tener presente desde el marco conceptual:

> Todo cambio que altere la forma canónica de un certificado —el vocabulario de la plantilla, la versión de la biblioteca que canoniza, la clave del emisor— **tiene efecto retroactivo sobre lo ya emitido**: no lo modifica, pero deja de poder verificarse. Lo emitido no se repara; se reemite.

## El riesgo de divergencia entre implementaciones

Un algoritmo especificado no es un algoritmo implementado. Toda la construcción descansa en que implementaciones distintas del mismo procedimiento produzcan salidas idénticas, y eso es una afirmación empírica, no una consecuencia de la especificación.

El sistema está expuesto a ese riesgo por partida doble. El emisor canoniza en Python y las herramientas del ecosistema lo hacen en JavaScript, de modo que la interoperabilidad depende de que las dos bibliotecas coincidan. Y dentro del propio sistema, el emisor y el verificador son procesos distintos con dependencias propias, de modo que **también pueden divergir entre sí**.

Lo segundo ocurrió. El capítulo 18 documenta el caso: dos versiones de la misma biblioteca, una en cada servicio, producían canonicalizaciones distintas para el vocabulario que usan los certificados reales, y toda credencial recién emitida fallaba la verificación. La respuesta fue fijar el rango de versión y agregar una prueba que comprueba que ambos servicios produzcan hashes idénticos sobre el mismo documento.

Vale señalar por qué esa prueba es de una clase distinta de las demás. No verifica una propiedad de un servicio, sino **un acuerdo entre dos**. Es la única de la batería que falla si dos componentes que funcionan bien por separado dejan de entenderse, y es exactamente el tipo de defecto que el capítulo 18 identifica como el punto ciego del método de desarrollo empleado.
