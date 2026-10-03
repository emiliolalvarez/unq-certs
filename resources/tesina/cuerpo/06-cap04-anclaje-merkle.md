# Anclaje por lotes: árboles de Merkle y blockchain

El capítulo anterior estableció cómo obtener un hash estable de un certificado. Falta lo que ese hash resuelve: probar que el documento **existía y no ha cambiado desde entonces**. Un hash calculado por quien verifica no prueba nada por sí solo. Hay que compararlo contra un valor de referencia, y la pregunta es dónde vive ese valor y quién responde por él.

La respuesta de Blockcerts es ponerlo en un registro público e inmutable. Este capítulo explica cómo se genera ese registro sin un costo individual por certificado, y qué elementos prueba y cuáles no.

## Por qué por lotes

Escribir en una red de anclaje cuesta. El costo de una transacción tiene dos partes: una fija, que se paga por el solo hecho de emitirla, y una variable, que depende del tamaño de los datos que lleva. Cuando esos datos son pocos —como en este caso, treinta y dos bytes— la parte fija es la que domina el costo total. Anclar treinta y dos bytes cuesta casi lo mismo que anclar nada: casi todo el precio es el hecho de emitir la transacción.

Una universidad no emite credenciales de a una: las emite por grupos, coincidiendo con una promoción o con una fecha de colación de grados. Anclar una transacción por cada certificado significaría pagar esa parte fija tantas veces como certificados haya, para escribir cada vez una cantidad ínfima de datos. El costo crecería en proporción directa al número de egresados, sin que nada lo justifique.

Hace falta, entonces, **anclar una sola vez un valor que represente a todo el lote y, aun así, poder probar después, para cada certificado en particular, que pertenecía a ese lote**. Ambos requerimientos importan: sin el primero no hay ahorro, y sin el segundo el anclaje carece de sentido, porque una persona presenta su credencial sola, no junto con las demás de su promoción.

## Árboles de Merkle

Un árbol de Merkle resuelve, al mismo tiempo, anclar un único valor por lote y poder probar después que un certificado pertenecía a él. Se parte de los hashes de los documentos del lote, que son las hojas. Cada par de nodos se combina concatenándolos y hasheando el resultado, lo que produce el nivel siguiente. Se repite hasta quedar con un único valor: la **raíz**.

La propiedad que se explota es de una sola frase: **la raíz cambia si cambia cualquier hoja.** Alterar un certificado cambia su hash, que cambia el nodo que lo combina con su hermano, que cambia el nodo superior, y así hasta la raíz. No hay forma de modificar un documento del lote conservando la raíz, salvo encontrando una colisión en la función de hash.

De modo que anclar la raíz equivale a anclar el lote entero, con un valor de tamaño fijo con independencia de cuántos documentos lo compongan. Ese es el ahorro: el costo de anclar no depende de cuántos certificados haya en el lote, de modo que el costo por credencial decae en proporción inversa a su tamaño.

## La prueba de inclusión

Queda el segundo requerimiento. Para probar que un certificado estaba en el lote no hace falta el lote entero: basta con **el camino que lleva de su hoja hasta la raíz**, es decir, la lista de nodos hermanos que se necesitan para recomputarla.

Quien verifica parte del hash del certificado que tiene en la mano y lo combina sucesivamente con cada hermano del camino, respetando de qué lado va cada uno —concatenar en orden inverso da otro resultado—. Si el valor al que llega coincide con la raíz anclada, el certificado estaba en el lote.

El camino tiene tantos elementos como niveles el árbol, y el número de niveles crece con el **logaritmo** de la cantidad de hojas. Un lote de mil certificados produce caminos de diez pasos; uno de un millón, de veinte. Por eso la prueba que cada credencial lleva consigo es pequeña y prácticamente no crece con el tamaño del lote.

Hay un caso límite que conviene mencionar: si el lote tiene un solo certificado, el árbol es una única hoja, el camino está vacío y la raíz coincide con el hash del documento.

## La forma de la prueba

La prueba que viaja dentro del certificado reúne cuatro cosas: el hash del documento, la raíz del lote, el camino que lleva de uno a otra, y el **ancla**. El ancla es la referencia a la transacción donde la raíz quedó escrita, con la red y el identificador de cadena en que ocurrió.

Todo eso se serializa en un formato binario compacto [@rfc8949] y se codifica en texto con un prefijo que declara la codificación empleada [@w3c-controller-document], de modo que el conjunto quepa en un único campo del documento JSON. El detalle byte a byte está en el anexo D; acá alcanza con saber que la prueba es autocontenida salvo por un dato: **para completar la verificación hay que consultar la red**.

Esa dependencia es la diferencia de fondo con las suites de firma convencionales, y no es una formalidad. El ancla declara en qué red vive la transacción, y quien verifica necesita poder consultar esa red. Si no puede, la verificación llega intacta hasta ahí y se corta.

## Qué garantiza y qué no garantiza el anclaje

Es habitual atribuirle al anclaje en una red más de lo que realmente garantiza. Esta sección precisa qué prueba exactamente y qué no.

Los pasos criptográficos de la verificación responden preguntas distintas, y solo algunos necesitan la red:

| Paso | Qué pregunta responde | ¿Necesita la red? |
|:------------------------|:--------------------------------------------|:------------------|
| Comparación de hashes | ¿El certificado fue alterado? | No |
| Prueba de inclusión | ¿Pertenecía al lote original? | No |
| Comprobación del ancla | ¿El lote quedó registrado públicamente? | **Sí** |
| Identidad del emisor | ¿Lo emitió quien dice haberlo emitido? | **Sí** |
| Vigencia | ¿Sigue vigente? | Según el caso |

: Qué establece cada paso de la verificación criptográfica y cuál depende de consultar la red de anclaje.

```{=typst}
<tbl-garantias-anclaje>
```

Los dos primeros se comprueban sin conexión: prueban consistencia interna. Pero esa consistencia podría ser perfectamente falsa, porque nada impide fabricar un documento, hashearlo y armarle un árbol completo.

La comprobación del ancla y la identidad del emisor agregan lo que falta: **anterioridad y autoría**. La primera prueba que ese hash estaba escrito en un registro público desde una fecha determinada; la segunda, que quien firmó esa escritura controla la clave del emisor declarado.

Eso es exactamente lo que el anclaje establece, ni más ni menos. Lo que **no** establece es igual de importante, y el resto del trabajo se apoya en estas tres negaciones.

**No prueba que lo afirmado sea cierto.** Una universidad puede anclar un título que no corresponde. La prueba establece que ella lo emitió, no que hiciera bien en emitirlo.

**No prueba que el emisor tuviera autoridad.** Cualquiera puede anclar un documento que dice ser una credencial académica. Que la firma sea válida no lo convierte en universidad. Reconocer al emisor como autoridad es una decisión del verificador, como se dijo en el capítulo 1.

**No prueba que la credencial siga vigente.** El anclaje establece que el documento existía y no cambió. Es una afirmación sobre el pasado, y su fuerza viene precisamente de que nada puede alterarla. Pero una credencial puede anularse después de emitida, y el registro que prueba que existió no puede dejar de probarlo, ni debería.

De esa última negación sale el problema del capítulo siguiente: **cómo revocar algo cuya prueba es, por diseño, inmutable**.
