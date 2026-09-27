# Incompatibilidades encontradas y la contribución pendiente

El capítulo anterior estableció que el ecosistema original funciona, pero no sobre versiones actuales de sus dependencias. Este documenta qué había que corregir, cómo se corrigió y —con la franqueza que el caso exige— qué se hizo y qué no se hizo con esas correcciones.

## Las incompatibilidades

Se concentran en dos módulos y tienen dos orígenes distintos.

### La migración de la biblioteca de acceso a la red

El emisor usa una biblioteca de Python para hablar con la red Ethereum, y esa biblioteca cambió su interfaz en una versión mayor. Los cambios son mecánicos, están documentados por sus autores, y rompen todo lo escrito contra la interfaz anterior.

Hubo dos clases. La primera es un **renombramiento sistemático**: los métodos pasaron de una convención de nomenclatura a otra. El envío de una transacción firmada y la consulta del contador de transacciones de una cuenta son los dos que el emisor usa, y ambos cambiaron de nombre.

La segunda es más sutil y no se resuelve renombrando. El objeto que representa una transacción firmada **dejó de comportarse como un diccionario y pasó a exponer atributos**, de modo que el código que accedía a la transacción cruda por clave dejó de funcionar. Y el envío pasó a exigir un tipo específico para los datos binarios en lugar de aceptar los que recibía antes, lo que obligó a agregar una conversión —y su importación correspondiente—.

Es un detalle menor que ilustra bien la naturaleza del problema: **un cambio de interfaz que se anuncia como un renombramiento suele traer, además, cambios de contrato que no se ven en la lista de renombramientos.**

### El empaquetado y la configuración del verificador

En el verificador, de otro lenguaje, hubo dos obstáculos de naturaleza distinta.

Uno es de empaquetado: la configuración de construcción prefería las implementaciones internas del entorno de servidor por sobre las equivalentes para navegador, y el resultado no funcionaba en el destino previsto. Se corrige invirtiendo esa preferencia.

El otro no es un defecto sino **una ausencia**, y es la que el capítulo 16 vuelve a encontrar años después. Para consultar la red hace falta declarar un explorador y su clave de acceso, y **no hay una manera prevista de configurarlos**: la única vía es editar la página de demostración que el proyecto incluye. Sin esa configuración, el verificador intenta resolver la transacción en la red principal aunque el certificado esté anclado en una red de prueba, y falla sin explicar por qué.

El capítulo 16 documenta la forma actual de esa misma carencia: la biblioteca no puede enviar cabeceras personalizadas al consultar un nodo, de modo que no puede consultar ninguno que exija autenticación. **Es la misma ausencia —la consulta a la red no es configurable de forma prevista— manifestada dos veces con un año de distancia.**

## El diagnóstico

Vale registrar cómo se aislaron, porque el método importa más que la lista.

Los fallos de la biblioteca de Python se manifiestan como errores de atributo inexistente en el momento de ejecutarse, lo que los hace inmediatos de localizar y triviales de atribuir: la guía de migración de la propia biblioteca los enumera. El del tipo binario fue distinto, porque no aparecía como un nombre que falta sino como un fallo en el envío, y exigió leer el código de la biblioteca en lugar de su documentación.

El del verificador fue el más costoso, y por la razón que el capítulo 16 convierte en tesis: **el síntoma señalaba al lugar equivocado**. Un certificado correctamente anclado en una red de prueba era informado como no verificable, lo cual sugiere un problema con el certificado. No lo había: el certificado estaba bien y la consulta se dirigía a otra red.

## Los parches

Las correcciones se aplicaron **dentro de la construcción de cada imagen**, como transformaciones sobre el código de los repositorios fijados. La decisión merece justificarse, porque no es la obvia: lo habitual sería bifurcar los repositorios y corregirlos ahí.

Aplicarlas en la construcción mantiene visible qué se cambió y por qué, ya que cada parche es una línea con su propósito a la vista; evita sostener bifurcaciones de cuatro repositorios ajenos; y deja el conjunto reproducible, ya que quien construya las imágenes obtiene exactamente el mismo resultado. El costo es que los parches son frágiles frente a un cambio aguas arriba —dependen de la forma del código, no de su significado—, y por eso solo son viables con los repositorios fijados a un commit determinado, como el capítulo anterior explica.

## La contribución pendiente

Acá el capítulo tiene que reportar un objetivo no cumplido, y corresponde hacerlo sin rodeos.

La propuesta declara, entre los objetivos de la primera fase, resolver estas incompatibilidades **«contribuyendo los parches al proyecto upstream mediante Pull Request»**, y enumera entre los entregables de esa fase un «Pull Request de compatibilidad enviado al proyecto upstream».

**Ese Pull Request no se envió.** Los parches existen, están documentados, son reproducibles y resuelven un problema que afecta a cualquiera que intente usar el módulo con versiones actuales de sus dependencias. Lo que no ocurrió es el acto de proponerlos. El informe de aquella etapa ya lo consignaba como recomendación para más adelante, y más adelante no llegó.

La omisión se agrava con el correr del trabajo, porque no es única. El capítulo 16 identifica **tres contribuciones más**, también acotadas y también no enviadas, y una de ellas —permitir cabeceras personalizadas en la consulta a la red— es la solución general de la misma carencia que este capítulo documenta en su forma de 2025.

De modo que el trabajo lleva cuatro contribuciones identificadas, cero propuestas. Conviene ser preciso sobre qué significa eso y qué no. **No invalida ningún resultado**: los parches funcionan, y que estén o no aguas arriba no cambia lo que el trabajo midió. Pero sí deja sin cumplir un objetivo declarado, y deja a la Universidad sosteniendo localmente correcciones que podrían no ser suyas.

Hay, además, una lectura que excede al caso y que conviene anotar junto a las otras de esta clase. Las cuatro contribuciones comparten un rasgo: **cada una se identificó en el momento en que resolvía un problema propio, y ninguna sobrevivió al momento en que el problema propio quedó resuelto.** El incentivo para contribuir aguas arriba desaparece exactamente cuando el parche local empieza a funcionar, y ningún proceso del trabajo lo repuso. Es una observación sobre el método, no una excusa, y enviarlas sigue siendo trabajo pendiente antes que trabajo futuro.
