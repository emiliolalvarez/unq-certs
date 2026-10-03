# Identidad del emisor: DID y did:web

El capítulo anterior estableció que el verificador debe poder comprobar la firma sin comunicarse con el emisor. Eso exige que la identidad del emisor sea **resoluble**: que a partir de lo que dice el certificado se pueda llegar, de forma pública y verificable, a la clave con la que se contrasta la firma. Este capítulo trata de cómo.

## Identificadores descentralizados

Un identificador descentralizado es una cadena que puede resolverse a un documento que describe quién controla esa identidad y con qué claves. La pregunta razonable es qué agrega respecto de una URL, que también se resuelve a un documento.

Agrega dos cosas, y de ellas se sigue una tercera.

**El identificador es independiente del mecanismo de resolución.** La misma identidad puede resolverse por medios distintos según el método que declare, sin que cambie el identificador escrito en el certificado.

**El documento resultante tiene una estructura estandarizada** [@w3c-did-core], de modo que un verificador sabe dónde buscar las claves y qué significa cada una sin conocer al emisor.

De esas dos propiedades se sigue que **la identidad puede sobrevivir al cambio de su infraestructura**.

Conviene no exagerar la palabra «descentralizado», porque promete más de lo que este trabajo entrega. **Un identificador de esta clase no es descentralizado por sí mismo**: lo será en la medida en que lo sea el método con el que se resuelve. El que aquí se usa, `did:web`, se apoya en el sistema de nombres de dominio y en las autoridades de certificación de la web, que son infraestructura centralizada.

Lo que sí se gana es independencia respecto de ese mecanismo. Todos los métodos comparten la misma sintaxis y el mismo procedimiento de resolución, así que **lo que consume el identificador no necesita saber cuál se usó**: el verificador pide que se resuelva y recibe un documento con la estructura de siempre. Si más adelante conviene cambiar de método, cambia el identificador y cambia cómo se resuelve, pero no hay que rehacer nada de lo que lo usa.

## El método did:web

El método `did:web` resuelve un identificador por HTTPS, mediante una regla de transformación directa: el dominio que el identificador declara se convierte en una dirección web, en una ruta fija y conocida, de la que se obtiene el documento.

La virtud del método es que **no requiere infraestructura nueva**. Quien ya controla un dominio institucional y puede publicar un archivo, puede emitir credenciales verificables. Para una universidad pública eso elimina tres cosas de golpe: registrar la identidad en un sistema externo, sostener un nodo, y adquirir y custodiar un activo.

La identidad del emisor, a cambio, **queda atada al control del dominio**. Si la institución pierde el dominio, o si alguien lo obtiene, la capacidad de probar quién emitió una credencial se ve comprometida. La confianza se delega, en última instancia, en el sistema de nombres y en las autoridades de certificación de la web.

## El documento DID y el perfil del emisor

El sistema publica **dos** documentos. La distinción entre ellos importa porque uno es crítico y el otro no.

El **documento DID** declara la identidad y su material criptográfico. Contiene los métodos de verificación, cada uno con una clave pública en formato estándar, y por separado la lista de claves **autorizadas a firmar credenciales**. Esa separación no es redundante: una clave puede estar declarada y no autorizada, y el verificador comprueba las dos cosas. Que la clave exista prueba que pertenece a la identidad; que esté en la lista de autorización prueba que el emisor la habilitó para este uso.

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

La última fila merece atención. Cambiar la clave del documento DID no altera los certificados ya emitidos, pero hace que dejen de verificar, porque la firma que llevan se contrasta contra una clave que ya no está publicada.

Hay además una salvedad sobre el perfil del emisor, que matiza eso de que no interviene en la comprobación criptográfica. El perfil es decorativo **para este sistema**, que obtiene la clave del documento DID y nunca lo consulta. No lo es para las herramientas del ecosistema Blockcerts, que sí leen de él la clave pública del emisor. De modo que el perfil debe declarar un campo que el verificador propio jamás usa, y omitirlo no produce ningún síntoma local.

## Resolución

La resolución convierte un identificador en un documento. Para `did:web` la regla es simple, pero el estándar prevé muchos métodos, y un verificador que quisiera admitirlos todos tendría que implementarlos todos. El patrón habitual es delegar esa tarea en un **resolvedor**: un componente que recibe un identificador de cualquier método admitido y devuelve el documento en un formato uniforme [@universal-resolver].

El sistema incorpora un resolvedor propio en lugar de usar uno público, por tres razones.

**No depender de un servicio de terceros** en la ruta crítica de la verificación, que es justamente lo que el modelo pretende evitar.

**Poder restringir qué dominios se resuelven**, de modo que el verificador institucional no acepte identidades arbitrarias.

Y una razón operativa: en un despliegue en contenedores, el nombre que el certificado declara no es el que resuelve dentro de la red interna. El resolvedor traduce entre ambos.

## Por qué did:web y no otro método

La alternativa natural es un método anclado en una red, donde el documento DID vive en un registro distribuido en lugar de en un servidor. Un método anclado elimina la dependencia del dominio y de las autoridades de certificación, que es la debilidad de `did:web`.

Elegí `did:web` de todos modos, por tres razones que conviene declarar con su costo.

**La institución ya tiene el dominio, y no tiene ni quiere tener un nodo.** Un método anclado exige sostener infraestructura, o depender de quien la sostenga, y en varios casos adquirir un activo para operar. `did:web` no exige nada que la Universidad no tenga.

**El dominio institucional ya es la base de confianza existente.** Una credencial que afirma venir de la Universidad y se resuelve contra el dominio de la Universidad usa la misma señal de autenticidad que el resto de su presencia pública, sin agregar una raíz de confianza nueva que haya que explicar.

**La migración queda abierta.** Cambiar de método cambia el identificador, así que no alcanza a las credenciales ya emitidas: estas seguirían resolviéndose por el método anterior mientras el dominio se mantenga. La migración no es gratuita, pero tampoco es un camino sin retorno para lo que se emita de ahí en más.

El costo asumido es concreto: **la verificabilidad de las credenciales de la Universidad depende de que la Universidad conserve el control de su dominio**. Para una institución pública con décadas de continuidad es un supuesto razonable. Para una entidad de vida incierta no lo sería, y la elección debería ser otra.
