# Credenciales verificables y el modelo W3C

Este capítulo establece qué es una credencial verificable y por qué el trabajo se sitúa en Blockcerts v3. No pretende ser una exposición completa del estándar: explica solamente lo que los capítulos siguientes necesitan.

## Del documento firmado al dato verificable

Una credencial académica en papel se verifica preguntándole a quien la emitió. El oficio, la consulta al registro y la legalización cuestan trabajo y tiempo, pero el problema de fondo es otro: **la institución emisora queda como intermediaria permanente de su propia credencial**. Si no responde, si demora, o si deja de existir, la credencial pierde su capacidad de probar algo.

Digitalizar el papel no resuelve ese problema, solo lo traslada. Un documento escaneado, o un PDF con firma digital, mejora la circulación y establece integridad y autoría. Pero quien verifica sigue necesitando confiar en una autoridad de certificación externa, y el documento sigue siendo opaco: una imagen de texto, o un texto sin estructura, del que un sistema no puede extraer *qué* se está afirmando.

Una credencial verificable invierte el planteo. En lugar de un documento que representa una afirmación, es **la afirmación misma, expresada como dato estructurado y acompañada de una prueba criptográfica que cualquiera puede comprobar sin consultar al emisor**.

Esa definición tiene tres partes y cada una resuelve algo distinto. Que sea **dato estructurado** permite procesarla automáticamente. Que la prueba sea **criptográfica** permite comprobarla sin confiar en quien la presenta. Y que no haya que **consultar al emisor** es lo que rompe la dependencia permanente.

## El modelo de datos de W3C

El modelo de datos de credenciales verificables [@w3c-vc-data-model] estandariza esa idea en tres partes.

El **emisor** es quien afirma. En el modelo es un identificador, no un nombre: una cadena que puede resolverse para obtener el material criptográfico con el que se comprueba la firma. El capítulo siguiente se ocupa de cómo.

El **sujeto de la credencial** es aquello sobre lo cual se afirma, con sus atributos. En una credencial académica, la persona egresada y lo que se le otorgó: el título, la institución, la nota. El estándar no fija ese conjunto de campos a propósito, para que cada institución declare los suyos.

La **prueba** permite comprobar que el documento no fue alterado y que lo emitió quien dice haberlo emitido. El estándar tampoco fija un mecanismo único: define un lugar donde la prueba va, y deja que cada suite criptográfica especifique su forma. Blockcerts ocupa ese lugar con una prueba anclada en una red, que es el asunto del capítulo 4.

El documento se expresa en JSON-LD, que es JSON con una declaración explícita de qué significa cada clave. Un JSON corriente define estructura: `{"name": "Juan Pérez"}` dice que hay una clave llamada `name`. JSON-LD agrega un **contexto** que mapea esa clave a una definición universal —por ejemplo, la noción de nombre de un vocabulario público—, de modo que un sistema que nunca vio este certificado pueda interpretarlo sin acuerdo previo con quien lo emitió.

El campo `@context` cumple esa función, y su papel excede lo semántico. **El contexto determina qué partes del documento entran en la prueba criptográfica.** Un término que el contexto no declara no se puede interpretar y, por lo tanto, queda fuera de lo que se firma. El capítulo 3 explica el mecanismo.

De ahí se sigue una decisión que el sistema adopta: **el contexto viaja en la plantilla del certificado, y el emisor no lo modifica al firmar**. Quien define la plantilla define, con ella, el alcance de la prueba.

## El triángulo de confianza

El modelo distingue tres papeles: el **emisor**, el **tenedor** —quien recibe la credencial y la presenta— y el **verificador**. Lo que importa no es qué hace cada uno, sino en quién tiene que confiar.

El verificador **no necesita confiar en el tenedor**: la prueba criptográfica detecta cualquier alteración, de modo que una credencial manipulada no verifica.

Tampoco **necesita comunicarse con el emisor** al verificar. Todo lo necesario para comprobar la prueba está en el documento, o es públicamente resoluble.

Lo único que el verificador debe decidir es si **reconoce al emisor como autoridad** sobre lo que la credencial afirma, y esa es una decisión institucional, no técnica. Que la firma sea válida prueba que la Universidad emitió el documento, no que la Universidad tenga potestad para otorgar ese título.

De esa separación se sigue una precisión que el trabajo sostiene de punta a punta. **La verificación criptográfica prueba que el documento no fue alterado, que lo emitió quien dice haberlo emitido y que sigue vigente. No prueba que lo que afirma sea cierto, ni que quien lo emitió tuviera potestad para emitirlo.** Confundir una cosa con la otra es el error más común al presentar esta clase de sistemas, y el capítulo 4 vuelve sobre él al delimitar qué garantiza el anclaje.

## Blockcerts como perfil de aplicación

El modelo de W3C es deliberadamente abierto: no fija el vocabulario del sujeto, ni la suite de prueba, ni cómo se representa la credencial. Esa apertura lo hace general y, por eso mismo, insuficiente para construir un sistema concreto. Dos implementaciones pueden ser ambas conformes al estándar y aun así no entenderse.

**Blockcerts no compite con el modelo: lo restringe.** Es un perfil de aplicación que fija las decisiones que el estándar deja abiertas y agrega lo propio:

| Lo que fija | Consecuencia |
|:------------------------------------|:------------------------------------------------|
| La suite de prueba: una prueba de Merkle anclada en una red | La verificación de integridad queda atada a un registro externo e inmutable |
| El tipo del documento, que se declara junto al del estándar | Un verificador reconoce que hay más que comprobar |
| Un vocabulario propio para la representación visual del certificado | El documento lleva consigo cómo mostrarse |
| Un campo antirreplicación en la entrada de la canonicalización | Dos credenciales de idéntico contenido producen hashes distintos |

: Lo que el perfil Blockcerts fija sobre el modelo abierto de W3C.

```{=typst}
<tbl-blockcerts-perfil>
```

Si Blockcerts solo dijera «usen el modelo de W3C», dos implementaciones independientes no tendrían por qué interoperar. Como fija el formato del documento y el procedimiento de verificación, **la interoperabilidad entre implementaciones que no comparten una línea de código pasa a ser algo que se puede comprobar**, y no un deseo.

Restringir el modelo tiene un costo, y conviene decirlo con la misma claridad: quien adopta Blockcerts acepta un mecanismo de integridad, una forma de prueba y la dependencia de una red de anclaje.

## Blockcerts v3 frente a v2

El trabajo se sitúa en la versión 3 porque es la que se alinea con el estándar. Las versiones anteriores del formato son anteriores al modelo de datos de W3C y usan un vocabulario propio de insignias digitales. La versión 3 reformula el certificado **como una credencial verificable de W3C**, con la prueba Blockcerts alojada en el lugar que el estándar prevé para ella.

Alinearse con el estándar trae dos consecuencias prácticas.

Una herramienta que no conoce Blockcerts puede leer igual un certificado v3: reconoce una credencial verificable, encuentra los datos del emisor y del sujeto, y ve una prueba de un tipo que no sabe comprobar. Puede entonces decir qué documento tiene delante y qué le falta para verificarlo, en lugar de rechazarlo como un formato desconocido.

Y las decisiones propias de Blockcerts quedan escritas con el vocabulario del estándar, en vez de formar un vocabulario paralelo que haya que aprender aparte.

Dentro de la propia versión 3 existe una revisión menor que actualiza referencias de contexto. El sistema admite las dos.
