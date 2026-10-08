# El ecosistema Blockcerts original: puesta en marcha y containerización

Esta segunda parte inicia donde empezó todo el trabajo: no escribiendo código propio, sino poniendo a funcionar el ajeno. La primera pregunta de desarrollo de la propuesta lo plantea así:

> ¿Es posible poner en funcionamiento el ecosistema Blockcerts original sobre versiones actuales de sus dependencias, y completar con él un flujo íntegro de generación, emisión y verificación de una credencial académica?

La puesta en marcha de la suite de herramientas originales de Blockcerts como primera medida es una decisión metodológica y no una casualidad. Entender un estándar desde su especificación deja fuera todo lo que la especificación no dice y la implementación de referencia sí decide —y es mucho—. Reimplementar antes de haber ejecutado el original habría sido reimplementar un documento, no un sistema.

## Los componentes

El ecosistema se compone de módulos independientes, mantenidos por separado [@blockcerts], cada uno con su propio ciclo de vida:

| Módulo | Lenguaje | Qué hace |
|:--------------------------|:-----------|:------------------------------------------------------|
| `cert-tools` | Python | Genera credenciales sin firmar a partir de una plantilla y un listado de destinatarios |
| `cert-issuer` | Python | Canoniza, hashea, construye el árbol, ancla la raíz en la red e inserta la prueba en cada credencial |
| `cert-verifier-js` | JavaScript | Biblioteca de verificación |
| `blockcerts-verifier` | JavaScript | Interfaz web que usa la biblioteca anterior |

: Los módulos del ecosistema Blockcerts y su función en el flujo.

```{=typst}
<tbl-modulos-upstream>
```

La comunicación entre los dos primeros ocurre por el sistema de archivos: uno escribe credenciales sin firmar en un directorio y el otro las lee de ahí. Este mecanismo es suficiente para una herramienta de línea de comandos, pero por sí solo no alcanza para que el conjunto de herramientas constituya un sistema.

A esos cuatro módulos iniciales se sumó luego un quinto, un «resolvedor» de identidad, cuando se configuró **`did:web`** como método de verificación. Este último módulo no forma parte del ecosistema Blockcerts, pero fue necesario para que la verificación pudiera resolver la identidad del emisor utilizando uno de los mecanismos más estandarizados de la actualidad.

Conviene señalar que este tramo del trabajo no partió de cero. Continuaba una implementación iniciada por personal de la propia Universidad, y su objetivo era consolidarla hasta obtener un flujo completo.

## Puesta en marcha

El obstáculo principal no fue conceptual sino de dependencias, y el capítulo siguiente lo trata en detalle: los módulos no funcionaban sobre versiones actuales de las bibliotecas de las que dependen. El desarrollo de cada módulo sigue su propio ritmo, y ese ritmo no está sincronizado con el de sus dependencias.

Hubo, además, un inconveniente detectado en una etapa temprana, sobre el cual se tuvo que tomar acción. Dockerizar los módulos sobre versiones actuales de Python y sus dependencias expuso incompatibilidades en el código de esos módulos, y las primeras correcciones —mucho antes de enviar ningún parche upstream— se aplicaban durante la construcción de cada imagen: se clonaba el repositorio sobre su rama principal y se le aplicaba una transformación sencilla sobre el código, como un reemplazo textual con herramientas de línea de comando como «sed».

Ese parche apuntaba a un texto exacto en un archivo exacto de la rama principal. **Si alguien más modificaba ese mismo archivo, el parche dejaba de encontrar lo que esperaba y se rompía**, sin que nadie de este lado hubiera cambiado nada.

La corrección fue **fijar cada repositorio a un commit determinado**, de modo que el entorno quedara congelado y reproducible, y los parches tuvieran un blanco estable sobre el cual aplicarse. Es una práctica elemental, y la razón por la que vale mencionarla es que el trabajo la adoptó después de necesitarla, no antes.

## Containerización

Todo el conjunto se llevó a contenedores, con una definición de composición que levanta los servicios y un volumen compartido para el traspaso de credenciales entre la generación y la emisión.

El objetivo no era el despliegue sino la **reproducibilidad**. Un ecosistema de módulos con dependencias incompatibles y requisitos de entorno propios es, sin contenedores, una configuración que existe en una sola máquina y que nadie puede reconstruir —ni siquiera quien la construyó, seis meses después—. Con contenedores, las dependencias quedan declaradas, congeladas y verificables, y los parches de compatibilidad quedan escritos en la definición de la imagen en lugar de aplicados a mano.

Esa última propiedad resultó más valiosa de lo previsto. Los parches del capítulo siguiente no son notas en un documento: **son líneas ejecutables dentro de la construcción de cada imagen**, y por eso siguen disponibles y verificables casi un año después: quedó comprobado cuando se necesitó volver a levantar este mismo entorno para un experimento de interoperabilidad en la verificación de credenciales.

## El flujo completo

El hito que cierra esta etapa es un flujo íntegro: un listado de destinatarios y una plantilla producen credenciales sin firmar; el emisor las canoniza, construye el árbol y ancla la raíz en Ethereum Sepolia; la interfaz web verifica el certificado resultante y consulta la transacción en la red.

La primera pregunta de desarrollo era si era posible poner en funcionamiento el ecosistema Blockcerts original sobre versiones actuales de sus dependencias, y completar con él un flujo íntegro de generación, emisión y verificación de una credencial académica. La respuesta es, entonces, **sí**, con dos salvedades que quedan registradas como resultado.

La primera es que llegar ahí exigió parches, y que sin ellos el ecosistema no funciona sobre versiones actuales de sus dependencias.

La segunda es más interesante y reaparece mucho más adelante. Al configurar `did:web` se observó que **la verificación no resolvía completamente la clave pública desde el documento DID**, y que el flujo terminaba dependiendo de un campo del perfil del emisor que no forma parte del esquema estándar de ese documento. En su momento quedó anotada como una limitación del verificador ajeno y como trabajo futuro.

Vale la pena detenerse en lo que ocurrió después con esa observación, porque es un ejemplo de algo que la Parte III convierte en argumento. La misma dependencia reapareció casi un año más tarde, invertida: el sistema propio, que obtiene la clave del documento DID y nunca consulta ese campo, lo omitió de su perfil por considerarlo redundante. Esa omisión produjo un defecto de interoperabilidad con el verificador original de Blockcerts, que sí depende de ese valor.
