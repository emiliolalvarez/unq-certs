# Credenciales verificables y el modelo W3C

Este capítulo establece qué es una credencial verificable y por qué el trabajo se sitúa en Blockcerts v3. No pretende ser una exposición completa del estándar: explica solamente lo que los capítulos siguientes necesitan.

Conviene advertir algo sobre lo que viene. Varios de los conceptos que siguen parecen detalles de formato y no lo son. La manera en que el documento declara su vocabulario, por ejemplo, determina qué partes de él quedan protegidas criptográficamente, y es la que explica la vulnerabilidad que encontró el capítulo 16.

## Del documento firmado al dato verificable

Una credencial académica en papel se verifica preguntándole a quien la emitió. Ese acto —el oficio, la consulta al registro, la legalización— tiene un costo, una demora, y una dependencia que rara vez se hace explícita: **la institución emisora queda como intermediaria permanente de su propia credencial**. Si no responde, si demora, o si deja de existir, la credencial pierde su capacidad de probar algo.

Digitalizar el papel no resuelve el problema, solo lo traslada. Un documento escaneado, o un PDF con firma digital, mejora la circulación y establece integridad y autoría, pero deja intacto lo demás: quien verifica sigue necesitando confiar en una autoridad de certificación externa y en su vigencia, y el documento sigue siendo opaco —una imagen de texto, o un texto sin estructura, del que un sistema no puede extraer *qué* se está afirmando—.

Una credencial verificable invierte el planteo. En lugar de un documento que representa una afirmación, es **la afirmación misma, expresada como dato estructurado y acompañada de una prueba criptográfica que cualquiera puede comprobar sin consultar al emisor**. Los tres términos importan. Que sea dato estructurado permite procesarla automáticamente. Que la prueba sea criptográfica permite comprobarla sin confiar en quien la presenta. Y que no requiera consultar al emisor es lo que rompe la dependencia permanente.

## El modelo de datos de W3C

El modelo de datos de credenciales verificables [@w3c-vc-data-model] estandariza esa idea en tres partes.

El **emisor** es quien afirma. En el modelo es un identificador, no un nombre: una cadena que puede resolverse para obtener el material criptográfico con el que se comprueba la firma. El capítulo siguiente se ocupa de cómo.

El **sujeto de la credencial** es aquello sobre lo cual se afirma, con sus atributos. En el caso de una credencial académica, la persona egresada y lo que se le otorgó: el título, la institución, la nota. El estándar no fija ese conjunto de campos, y esa apertura es deliberada —cada institución declara los suyos—.

La **prueba** es lo que permite comprobar que el documento no fue alterado y que lo emitió quien dice haberlo emitido. El estándar no fija un mecanismo único: define un lugar donde la prueba va y deja que cada suite criptográfica especifique su forma. Blockcerts ocupa ese lugar con una prueba anclada en una red, que es el asunto del capítulo 4.

El documento se expresa en JSON-LD, que es JSON con una declaración explícita de qué significa cada clave. Un JSON corriente define estructura: `{"name": "Juan Pérez"}` dice que hay una clave llamada `name`. JSON-LD agrega un **contexto** que mapea esa clave a una definición universal —por ejemplo, la noción de nombre de un vocabulario público— de modo que un sistema que nunca vio este certificado pueda interpretarlo sin acuerdo previo con quien lo emitió.

Esa es la función del campo `@context`, y conviene detenerse en ella porque su papel excede lo semántico. El contexto es también lo que determina **qué partes del documento entran en la prueba criptográfica**: los términos que el contexto no declara no se pueden interpretar y, en consecuencia, quedan fuera de lo que se firma. El capítulo 3 explica el mecanismo y el 16 muestra lo que ocurre cuando un término que importa queda afuera.

Una consecuencia de diseño que el sistema adopta y que conviene enunciar acá: **el contexto viaja en la plantilla del certificado y el emisor no lo modifica al firmar**. Quien define la plantilla define, con ella, el alcance de la prueba.

## El triángulo de confianza

El modelo distingue tres papeles: **emisor**, **tenedor** —quien recibe la credencial y la presenta— y **verificador**. La pregunta interesante no es qué hace cada uno sino qué tiene que confiar cada uno en quién.

El verificador **no necesita confiar en el tenedor**: la prueba criptográfica detecta cualquier alteración, de modo que una credencial manipulada no verifica. Tampoco **necesita comunicarse con el emisor** en el momento de verificar: todo lo necesario para comprobar la prueba está en el documento o es públicamente resoluble. Lo único que el verificador debe decidir es si **reconoce al emisor como autoridad** sobre lo que la credencial afirma, y esa es una decisión institucional, no técnica: que la firma sea válida prueba que la Universidad lo emitió, no que la Universidad tenga potestad para otorgar ese título.

De esa separación se sigue una precisión que el trabajo sostiene a lo largo de toda la Parte II. **La verificación criptográfica establece integridad, autoría y vigencia; no establece veracidad ni autoridad.** Confundirlas es el error más común al presentar esta clase de sistemas, y el capítulo 4 vuelve sobre él al delimitar qué garantiza el anclaje.

## Blockcerts como perfil de aplicación

El modelo de W3C es deliberadamente abierto: no fija el vocabulario del sujeto, ni la suite de prueba, ni cómo se representa la credencial. Esa apertura lo hace general y, por eso mismo, insuficiente para construir un sistema concreto: dos implementaciones pueden ser ambas conformes al estándar y aun así no entenderse.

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

Esa restricción es precisamente lo que hace posible la pregunta del capítulo 16. Si Blockcerts solo dijera «usen el modelo de W3C», dos implementaciones independientes no tendrían por qué interoperar. Como fija el formato del documento y el procedimiento de verificación, **la interoperabilidad entre implementaciones que no comparten una línea de código es una propiedad verificable**, y no un deseo.

Lo que Blockcerts decide por quien lo adopta merece enunciarse con la misma claridad, porque es el costo de la restricción: quedan fijados el mecanismo de integridad, la forma de la prueba y la dependencia de una red de anclaje. El capítulo 9 discute si ese conjunto de decisiones convenía al caso de la Universidad, y el 17 mide lo que la última de ellas cuesta.

## Blockcerts v3 frente a v2

El trabajo se sitúa en la versión 3, y la razón es de alineación con el estándar. Las versiones anteriores del formato eran anteriores al modelo de datos de W3C y usaban un vocabulario propio de insignias digitales; la versión 3 reformula el certificado **como una credencial verificable de W3C**, con la prueba Blockcerts alojada en el lugar que el estándar prevé para ella.

La consecuencia práctica es que un certificado v3 es interpretable por herramientas que no conocen Blockcerts —verán una credencial verificable con una prueba que no saben comprobar, lo cual es mucho más que no entender nada—, y que las decisiones del perfil quedan expresadas en términos del estándar y no en paralelo a él.

Dentro de la propia versión 3 existe una revisión menor del vocabulario, que actualiza referencias de contexto. El sistema admite ambas, y esa aparente trivialidad tiene consecuencias medibles: el capítulo 18 documenta un defecto que se manifestaba únicamente con la revisión más nueva, y que por eso ninguna prueba interna detectó.
