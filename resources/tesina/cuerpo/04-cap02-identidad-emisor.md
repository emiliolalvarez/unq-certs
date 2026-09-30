# Identidad del emisor: DID y did:web

El capítulo anterior estableció que el verificador debe poder comprobar la firma sin comunicarse con el emisor. Eso exige que la identidad del emisor sea **resoluble**: que a partir de lo que dice el certificado se pueda llegar, de forma pública y verificable, a la clave con la que se contrasta la firma. Este capítulo trata de cómo.

## Identificadores descentralizados

Un identificador descentralizado es una cadena que puede resolverse a un documento que describe quién controla esa identidad y con qué claves. La pregunta razonable es qué agrega respecto de una URL, que también se resuelve a un documento.

Agrega tres cosas. La primera es que **el identificador es independiente del mecanismo de resolución**: la misma identidad puede resolverse por medios distintos según el método que declare, sin que cambie el identificador que quedó escrito en el certificado. La segunda es que el documento resultante tiene una **estructura estandarizada** [@w3c-did-core], de modo que un verificador sabe dónde buscar las claves y qué significa cada una sin conocer al emisor. Y la tercera, consecuencia de las anteriores, es que **la identidad puede sobrevivir al cambio de su infraestructura**.

Conviene no exagerar la palabra «descentralizado», porque promete más de lo que este trabajo entrega. **Un identificador de esta clase no es descentralizado por sí mismo**: lo será en la medida en que lo sea el método con el que se resuelve. El que aquí se usa, `did:web`, se apoya en el sistema de nombres de dominio y en las autoridades de certificación de la web, que son infraestructura centralizada.

Lo que sí se gana es independencia respecto de ese mecanismo. Todos los métodos comparten la misma sintaxis y el mismo procedimiento de resolución, de modo que **lo que consume el identificador no necesita saber cuál se usó**: el verificador pide que se resuelva y recibe un documento con la estructura de siempre. Si más adelante conviene cambiar de método, cambia el identificador y cambia cómo se resuelve, pero no hay que rehacer nada de lo que lo usa.

## El método did:web

El método `did:web` resuelve un identificador por HTTPS, mediante una regla de transformación directa: el dominio que el identificador declara se convierte en una dirección web en una ruta fija y conocida, de la que se obtiene el documento.

La virtud del método es que **no requiere infraestructura nueva**. Quien ya controla un dominio institucional y puede publicar un archivo, puede emitir credenciales verificables. Para una universidad pública esto no es un detalle: elimina la necesidad de registrar la identidad en un sistema externo, de sostener un nodo, o de adquirir y custodiar un activo.

El costo es el correlato exacto de la virtud. La identidad del emisor **queda atada al control del dominio**: si la institución pierde el dominio, o si alguien lo obtiene, la capacidad de probar quién emitió una credencial se ve comprometida. La confianza se delega, en última instancia, en el sistema de nombres y en las autoridades de certificación de la web.

## El documento DID y el perfil del emisor

El sistema publica **dos** documentos, y la distinción entre ellos es importante porque uno es crítico y el otro no lo es.

El **documento DID** declara la identidad y su material criptográfico. Contiene los métodos de verificación —cada uno con una clave pública en formato estándar— y, por separado, la lista de claves **autorizadas a firmar credenciales**. Esa separación no es redundante: una clave puede estar declarada y no autorizada, y el verificador comprueba ambas cosas. Que la clave exista prueba que pertenece a la identidad; que esté en la lista de autorización prueba que el emisor la habilitó para este uso.

El **perfil del emisor** describe a la institución: nombre, sitio, contacto, logotipo. No interviene en la comprobación criptográfica. Sirve para que quien verifica vea quién emitió la credencial, en lugar de un identificador opaco. El documento DID lo referencia como un servicio, de modo que el perfil se alcanza desde la identidad y no hace falta conocerlo de antemano.

| | Documento DID | Perfil del emisor |
|:----------------------|:--------------------------------|:---------------------------|
| Papel en la verificación | Crítico | Presentación |
| Qué contiene | Claves públicas y su autorización | Datos institucionales |
| Efecto de modificarlo | Cambiar la clave invalida la verificación de lo ya emitido | Ninguno sobre la validez |

: Los dos documentos de identidad del emisor y su papel en la verificación.

```{=typst}
<tbl-dos-documentos>
```

La última fila es una de las manifestaciones de una propiedad más general —que ciertos cambios no alcanzan a lo ya emitido— que recorre todo el trabajo y que el capítulo 16 encuentra en su forma más costosa.

Hay una salvedad sobre el perfil del emisor que este trabajo aprendió midiendo y que conviene anticipar acá, porque contradice lo que se acaba de decir. El perfil es decorativo **para este sistema**, que obtiene la clave del documento DID. No lo es para las herramientas del ecosistema, que leen la clave del perfil. Omitir de él un campo que el propio verificador nunca consulta parecía una simplificación inocua y resultó ser uno de los cinco defectos de interoperabilidad del capítulo 16. La redundancia que sobra dentro de un sistema suele ser lo que permite que otro lo lea.

## Resolución

La resolución convierte un identificador en un documento. Para `did:web` la regla es simple, pero el estándar prevé muchos métodos, y un verificador que quisiera admitirlos todos debería implementarlos todos. El patrón habitual es delegar esa tarea en un **resolvedor**: un componente que recibe un identificador de cualquier método admitido y devuelve el documento en un formato uniforme [@universal-resolver].

El sistema incorpora un resolvedor propio en lugar de usar uno público, por tres razones. La primera es **no depender de un servicio de terceros** en la ruta crítica de la verificación, que es justamente lo que el modelo pretende evitar. La segunda es poder **restringir qué dominios se resuelven**, de modo que el verificador institucional no acepte identidades arbitrarias. Y la tercera es operativa: en un despliegue en contenedores el nombre que el certificado declara no es el que resuelve dentro de la red interna, y el resolvedor traduce entre ambos.

Esa tercera razón tiene una consecuencia metodológica que el capítulo 16 explota: como la dirección del resolvedor es un parámetro de configuración, fue posible poner a prueba el verificador del ecosistema apuntándolo al resolvedor propio, y sostener con legitimidad que el objeto bajo prueba seguía siendo el verificador.

## Por qué did:web y no otro método

La alternativa natural es un método anclado en una red, donde el documento DID vive en un registro distribuido en lugar de en un servidor. Eso elimina la dependencia del dominio y de las autoridades de certificación, que es exactamente la debilidad señalada más arriba.

Elegí `did:web` de todos modos, por tres razones que conviene declarar con su costo.

**La institución ya tiene el dominio, y no tiene ni quiere tener un nodo.** El método anclado exige sostener infraestructura, o depender de quien la sostenga, y en varios casos adquirir un activo para operar. `did:web` no exige nada que la Universidad no tenga.

**El dominio institucional ya es la base de confianza existente.** Una credencial que afirma venir de la Universidad y se resuelve contra el dominio de la Universidad usa la misma señal de autenticidad que el resto de su presencia pública. No agrega una raíz de confianza nueva que haya que explicar.

**La migración queda abierta.** Un cambio de método cambia el identificador y, por lo tanto, no alcanza a las credenciales ya emitidas: estas seguirían resolviéndose por el método anterior mientras el dominio se mantenga. Es una limitación real y hay que decirla —la migración no es gratuita— pero no es un camino sin retorno para lo que se emita de ahí en más.

El costo asumido, entonces, es concreto: **la verificabilidad de las credenciales de la Universidad depende de que la Universidad conserve el control de su dominio**. Para una institución pública con décadas de continuidad, es un supuesto razonable. Para una entidad de vida incierta, no lo sería, y la elección debería ser otra.
