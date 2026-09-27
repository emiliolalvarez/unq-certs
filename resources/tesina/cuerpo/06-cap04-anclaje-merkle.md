# Anclaje por lotes: árboles de Merkle y blockchain

El capítulo anterior estableció cómo obtener un hash estable de un certificado. Falta lo que ese hash resuelve: probar que el documento **existía y no ha cambiado desde entonces**. Un hash calculado por quien verifica no prueba nada por sí solo —hay que compararlo contra un valor de referencia, y la pregunta es dónde vive ese valor y quién responde por él—.

La respuesta de Blockcerts es ponerlo en un registro público e inmutable. Este capítulo explica cómo se hace sin pagar un registro por certificado, y —sobre todo— qué prueba y qué no prueba haberlo hecho.

## Por qué por lotes

Escribir en una red de anclaje cuesta. El costo tiene una componente fija por transacción, que domina cuando lo que se escribe es poco, y una variable según el tamaño del dato. Anclar treinta y dos bytes cuesta casi lo mismo que anclar nada: casi todo el precio es el hecho de emitir la transacción.

Una universidad que emite credenciales las emite en camadas: una cohorte, una fecha de colación. Anclar una transacción por certificado significaría pagar la componente fija tantas veces como certificados haya, para escribir cada vez una cantidad ínfima de datos. El costo crecería linealmente con el número de egresados sin que nada lo justifique.

Lo que hace falta es un mecanismo que permita **anclar una sola vez un valor que represente a todo el lote, y aun así poder probar después, para cada certificado individual, que pertenecía a ese lote**. Las dos mitades importan: sin la primera no hay ahorro, y sin la segunda el anclaje no sirve para nada, porque una persona presenta su credencial sola, no acompañada de las otras de su cohorte.

## Árboles de Merkle

Un árbol de Merkle resuelve exactamente eso. Se parte de los hashes de los documentos del lote, que son las hojas. Cada par de nodos se combina concatenándolos y hasheando el resultado, lo que produce el nivel siguiente. Se repite hasta quedar con un único valor: la **raíz**.

La propiedad que se explota es de una sola frase: **la raíz cambia si cambia cualquier hoja.** Alterar un certificado cambia su hash, que cambia el nodo que lo combina con su hermano, que cambia el nodo superior, y así hasta la raíz. No hay forma de modificar un documento del lote conservando la raíz, salvo encontrando una colisión en la función de hash.

De modo que anclar la raíz equivale a anclar el lote entero, con un valor de tamaño fijo con independencia de cuántos documentos lo compongan. Ese es el ahorro, y el capítulo 17 lo mide: el costo de anclaje resulta constante entre un lote de uno y uno de cien, y el costo por credencial decae en proporción inversa.

## La prueba de inclusión

Queda la segunda mitad. Para probar que un certificado estaba en el lote no hace falta el lote entero: basta con **el camino que lleva de su hoja hasta la raíz**, es decir, la lista de nodos hermanos que se necesitan para recomputarla.

Quien verifica parte del hash del certificado que tiene en la mano, lo combina sucesivamente con cada hermano del camino —respetando de qué lado va cada uno, porque concatenar en orden inverso da otro resultado— y llega a un valor. Si ese valor coincide con la raíz anclada, el certificado estaba en el lote.

El camino tiene tantos elementos como niveles el árbol, y el número de niveles crece con el **logaritmo** de la cantidad de hojas. Un lote de mil certificados produce caminos de diez pasos; uno de un millón, de veinte. Por eso la prueba que cada credencial lleva consigo es pequeña y prácticamente no crece con el tamaño del lote.

Hay un caso límite que conviene mencionar porque aparece en las mediciones: si el lote tiene un solo certificado, el árbol es una única hoja, el camino está vacío y la raíz coincide con el hash del documento.

## La forma de la prueba

La prueba que viaja dentro del certificado reúne cuatro cosas: el hash del documento, la raíz del lote, el camino que lleva de uno a otra, y el **ancla** —la referencia a la transacción donde la raíz quedó escrita, con la red y el identificador de cadena en que ocurrió—.

Todo eso se serializa en un formato binario compacto [@rfc8949] y se codifica en texto con un prefijo que declara la codificación empleada [@w3c-controller-document], de modo que el conjunto quepa en un único campo del documento JSON. El detalle byte a byte está en el anexo D; acá alcanza con saber que la prueba es autocontenida salvo por un dato: **para completar la verificación hay que consultar la red**.

Esa dependencia es la diferencia de fondo con las suites de firma convencionales, y el capítulo 17 muestra que no es una formalidad. El ancla declara en qué red vive la transacción, y quien verifica necesita poder consultar esa red. Si no puede, la verificación llega intacta hasta ahí y se corta.

## Qué garantiza y qué no garantiza el anclaje

Esta sección es deliberada y es la razón de ser del capítulo, porque lo que sigue se afirma con frecuencia de más.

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

Los dos primeros se comprueban sin conexión: prueban consistencia interna. Podrían ser consistentes y a la vez enteramente inventados, porque nada impide fabricar un documento, hashearlo y armarle un árbol. Lo que los dos siguientes agregan es **anterioridad y autoría**: que ese hash estaba escrito en un registro público desde una fecha determinada, y que quien firmó esa escritura controla la clave del emisor declarado.

Eso —y nada más que eso— es lo que el anclaje establece. Conviene enumerar lo que **no** establece, porque el resto del trabajo se apoya en estas negaciones:

**No prueba que lo afirmado sea cierto.** Una universidad puede anclar un título que no corresponde. La prueba establece que ella lo emitió, no que hiciera bien en emitirlo.

**No prueba que el emisor tuviera autoridad.** Cualquiera puede anclar un documento que dice ser una credencial académica. Que la firma sea válida no lo convierte en universidad. Reconocer al emisor como autoridad es una decisión del verificador, como se dijo en el capítulo 1.

**No prueba que la credencial siga vigente.** Esta es la más importante para lo que sigue. El anclaje establece que el documento existía y no cambió; es una afirmación sobre el pasado, y su fuerza viene precisamente de que nada puede alterarla. Pero una credencial puede anularse después de emitida, y el registro que prueba que existió no puede —ni debe— dejar de probarlo.

De esa última negación sale el problema del capítulo siguiente: **cómo revocar algo cuya prueba es, por diseño, inmutable**.
