# Estructura del documento Blockcerts v3

> Referencia del formato que los capítulos 1 y 3 tratan conceptualmente. Acá va campo por campo.

Un certificado es un documento JSON-LD. Los campos se agrupan en cuatro conjuntos según cuándo aparecen y qué papel cumplen.

## Identidad y semántica del documento

| Campo | Contenido | Presente en |
|:---------------|:--------------------------------------------------|:-------------|
| `@context` | Los vocabularios que dan significado a las claves | Plantilla |
| `type` | Tipos semánticos: el del estándar y el del perfil | Plantilla |
| `id` | Identificador único de la credencial | Al generar |
| `issuer` | Identificador descentralizado del emisor | Plantilla |
| `name` | Nombre legible de la credencial | Plantilla |

: Campos de identidad y semántica.

```{=typst}
<tbl-c-identidad>
```

El campo de contexto es el más importante del documento, y no por su contenido sino por su función: como establece el capítulo 3, **determina qué partes del documento quedan cubiertas por la prueba**. Debe declarar el vocabulario base del estándar, los términos propios de la institución, el vocabulario de la prueba, el de la lista de estado y el del perfil Blockcerts. La omisión del cuarto fue la vulnerabilidad del capítulo 16.

## Contenido de la afirmación

| Campo | Contenido |
|:--------------------|:---------------------------------------------------------|
| `credentialSubject` | Objeto con los datos de la persona y lo que se le otorga |
| `issuanceDate` | Fecha de emisión |
| `validFrom` | Fecha desde la cual es válida, si difiere |
| `expirationDate` | Fecha de vencimiento, si la tiene |

: Campos de contenido y vigencia temporal.

```{=typst}
<tbl-c-contenido>
```

Los campos del sujeto **no son fijos**: cada institución declara los suyos en la plantilla y los mapea a vocabularios públicos en el contexto. El único obligatorio es el identificador del destinatario. Para una credencial académica suelen declararse el nombre, la institución de egreso, el título otorgado y la nota.

## Estado de revocación

| Campo | Contenido |
|:-------------------------|:-------------------------------------------|
| `type` | Tipo de la entrada de estado |
| `statusPurpose` | Propósito, que acá es siempre la revocación |
| `statusListIndex` | Posición asignada dentro de la lista |
| `statusListCredential` | Dirección de la lista |

: Campos del bloque `credentialStatus`, presente solo en certificados emitidos.

```{=typst}
<tbl-c-estado>
```

Este bloque se escribe **antes** de canonizar, según explica el capítulo 13, de modo que la pareja formada por la dirección de la lista y la posición quede cubierta por el hash y anclada. Es opcional en el modelo de W3C: una credencial que no lo declara no es revocable, que es un estado válido y no un error —la distinción que el capítulo 12 tuvo que incorporar—.

## La prueba

| Campo | Contenido |
|:---------------------|:----------------------------------------------------|
| `type` | Tipo de prueba de integridad de datos |
| `cryptosuite` | La suite: prueba de Merkle |
| `proofPurpose` | Propósito: aserción |
| `created` | Momento de creación de la prueba |
| `proofValue` | La prueba serializada y codificada |
| `verificationMethod` | Identificador y fragmento de la clave usada |

: Campos del bloque `proof`, que el emisor agrega y la plantilla no lleva.

```{=typst}
<tbl-c-prueba>
```

El bloque de prueba queda **fuera** del hash por una razón obvia: lo contiene. El detalle de lo que el valor de prueba lleva adentro está en el anexo D.

## Representación visual

El documento incluye además un bloque con una representación en HTML, que es lo que las interfaces muestran. No participa de ninguna comprobación criptográfica más allá de estar, como todo lo demás, cubierto por el hash.

## Validación estructural

El proyecto valida los documentos generados contra un esquema propio antes de firmarlos. El esquema exige el identificador, el tipo, el emisor, la fecha de emisión, el sujeto y la prueba, y admite campos adicionales, porque el conjunto de atributos del sujeto es abierto por diseño.

La validación previa a la firma se ejecuta con la exigencia de la prueba relajada, ya que el documento todavía no la tiene.

Conviene insistir en el límite de esta comprobación, que el capítulo 11 señala: **el esquema valida estructura, no interoperabilidad**. Un documento puede satisfacerlo íntegramente y ser rechazado por una herramienta ajena, que es exactamente lo que ocurrió durante casi todo el desarrollo.
