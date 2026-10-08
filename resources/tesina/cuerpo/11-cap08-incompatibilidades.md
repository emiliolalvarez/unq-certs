# Incompatibilidades encontradas y contribución al proyecto de origen

El capítulo anterior estableció que el ecosistema original funciona, pero no sobre versiones actuales de sus dependencias. Se documentó qué había que corregir, cómo se corrigió, y qué se hizo con esas correcciones —que es la parte que distingue un parche local de una contribución—.

## Las incompatibilidades

Se concentran en dos módulos y tienen dos orígenes distintos.

### La migración de la biblioteca de acceso a la red

El emisor usa una biblioteca de Python para hablar con la red Ethereum, y esa biblioteca cambió su interfaz en una versión mayor. Los cambios son mecánicos, están documentados por sus autores, y rompen todo lo escrito contra la interfaz anterior.

Hubo dos tipos de correcciones. La primera es un **renombramiento sistemático**: los métodos pasaron de una convención de nomenclatura a otra —de camelCase a snake_case—. El envío de una transacción firmada y la consulta del contador de transacciones de una cuenta son los dos que el emisor usa, y ambos cambiaron de nombre.

La segunda es más sutil y no se resuelve renombrando. El objeto que representa una transacción firmada **dejó de comportarse como un diccionario y pasó a exponer atributos**, de modo que el código que accedía a la transacción cruda por clave dejó de funcionar. Y el envío pasó a exigir un tipo específico para los datos binarios en lugar de aceptar los que recibía antes, lo que obligó a agregar una conversión —y su importación correspondiente—.

Es un detalle menor que ilustra bien la naturaleza del problema: **cuando una biblioteca anuncia un renombramiento, no hay que asumir que esos son los únicos cambios.** Un cambio de interfaz presentado como un simple renombramiento puede traer, además, cambios de contrato que no figuran en ninguna lista de renombramientos.

### El empaquetado y la configuración del verificador

En el verificador, de otro lenguaje, hubo dos obstáculos de naturaleza distinta.

Uno es de empaquetado. Una de las dependencias del verificador usa el módulo `buffer`, que existe en Node.js pero no en el navegador. El empaquetador (Rollup) tenía activada la opción que prefiere los módulos nativos de Node por sobre sus equivalentes para navegador, así que en vez de incluir una versión compatible lo dejaba sin resolver: el resultado se construía sin errores, pero fallaba al ejecutarse en un navegador real. La corrección fue instalar el paquete que provee esa misma funcionalidad para navegador y desactivar esa preferencia, para que el empaquetador lo incluya.

El otro no es un defecto sino **una ausencia**, una funcionalidad no soportada. Para consultar la red hace falta declarar un explorador y su clave de acceso, y **no hay una manera prevista de configurarlos**: la única vía es editar la página de demostración que el proyecto incluye. Sin esa configuración, el verificador intenta resolver la transacción en la red principal aunque el certificado esté anclado en una red de prueba, y falla sin explicar por qué.

El capítulo 16 documenta la forma actual de esa misma carencia: la biblioteca no puede enviar cabeceras personalizadas al consultar un nodo, de modo que no puede consultar ninguno que exija autenticación.

## El diagnóstico

Vale registrar cómo se aislaron, porque el método importa más que la lista.

Los fallos de la biblioteca de Python se manifiestan como errores de atributo inexistente en el momento de ejecutarse, lo que los hace inmediatos de localizar y triviales de atribuir: la guía de migración de la propia biblioteca los enumera.

El fallo del envío de la transacción firmada fue distinto de localizar. El método de envío había empezado a exigir que la transacción viniera envuelta en un tipo específico (`HexBytes`) en lugar de aceptarla tal cual, y al no cumplirse eso no aparecía ningún nombre de atributo faltante: aparecía como una falla genérica al ejecutar el envío, sin más detalle. Encontrar la causa exigió leer el código de la biblioteca en lugar de su documentación.

El del verificador fue el más costoso, y por la razón que el capítulo 16 convierte en tesis: **el síntoma señalaba al lugar equivocado**. Un certificado correctamente anclado en una red de prueba era informado como no verificable, lo cual sugiere un problema con el certificado. No lo había: el certificado estaba bien y la consulta se dirigía a otra red.

## Los parches

Las correcciones se aplicaron **dentro de la construcción de cada imagen**, como transformaciones sobre el código de los repositorios fijados. La decisión merece justificarse, porque no es la obvia: lo habitual sería bifurcar los repositorios y corregirlos ahí.

Aplicarlas en la construcción mantiene visible qué se cambió y por qué, ya que cada parche es una línea con su propósito a la vista; evita sostener bifurcaciones de cuatro repositorios ajenos; y deja el conjunto reproducible, ya que quien construya las imágenes obtiene exactamente el mismo resultado. El costo es que los parches son frágiles frente a un cambio upstream —dependen de la forma del código, no de su significado—, y por eso solo son viables con los repositorios fijados a un commit determinado, como el capítulo anterior explica.

## La contribución al proyecto de origen

Un parche local resuelve el problema de quien lo escribe. El mismo parche propuesto upstream lo resuelve para cualquiera que se encuentre con él, y deja de ser una carga de mantenimiento propia. La propuesta declara esa diferencia entre los objetivos de la primera fase: resolver las incompatibilidades **«contribuyendo los parches al proyecto upstream mediante Pull Request»**, y enumera entre los entregables «Pull Request de compatibilidad enviado al proyecto upstream».

**El objetivo se cumplió.** Las correcciones de compatibilidad del emisor se propusieron al repositorio original y **fueron incorporadas** [@pr-cert-issuer-354]: la propuesta se abrió el 5 de abril de 2026 y un mantenedor del proyecto la integró el 13 del mismo mes.

Conviene precisar su alcance, que es parcial y en dos sentidos.

**Cubre un archivo de los dos que el parche local toca.** Lo incorporado son las tres correcciones sobre el componente que dialoga con la red: los dos renombramientos y la conversión del tipo binario, con su importación. La cuarta —el acceso por atributo a la transacción firmada, en el componente que la firma— quedó fuera y se sigue aplicando localmente.

**No alcanza al verificador.** Ni la corrección de empaquetado ni la ausencia de configuración del explorador se propusieron. La segunda es la que el capítulo 16 reencuentra en su forma general, y sigue pendiente.

El resultado tiene más valor del que aparenta, y excede a este capítulo. Una objeción razonable a proponer mejoras a un proyecto ajeno es que no depende de uno que las acepten, y ese argumento se usa a menudo para no intentarlo. **Acá hay evidencia en contra**: una contribución de este trabajo, sobre este mismo conjunto de repositorios, fue revisada e integrada en ocho días. El capítulo 16 identifica tres contribuciones más —entre ellas la solución general de la carencia que este capítulo documenta en su forma de 2025— y el antecedente vuelve razonable esperar que corran la misma suerte.

Queda, de todos modos, una asimetría que conviene anotar junto a las otras observaciones de esta clase. De las correcciones identificadas a lo largo del trabajo, **la que se propuso fue la primera, y las que vinieron después no**. El incentivo para contribuir tiende a desaparecer en el momento en que el parche local empieza a funcionar, y ningún mecanismo del proceso lo repone. Que la primera haya sido aceptada es, además de un resultado, el mejor argumento para enviar las otras tres.
