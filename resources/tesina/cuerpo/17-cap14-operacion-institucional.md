# La capa de operación institucional

Los capítulos anteriores describieron lo que el estándar exige. Este describe lo que el estándar no menciona y sin lo cual el sistema no se usa: quién entra, qué ve, qué puede hacer y cómo llega la credencial a su titular.

Es, además, la capa cuya ausencia el capítulo 9 señaló como una de las razones para reimplementar. Vale la pena notar la desproporción: es la parte técnicamente menos interesante del trabajo y la que decide si el sistema entra en operación o queda como demostración.

## El microsite

El microsite cumple tres funciones que podrían haber sido tres componentes y no lo son.

Es **la interfaz**: una aplicación de página única desde la que se emite, se consulta lo emitido y se revoca. Es **el proxy inverso**, el único punto de entrada al sistema. Y es **el servidor de los documentos de identidad del emisor**, que se sirven como archivos estáticos en las rutas que el método `did:web` fija.

Esa última función merece una observación, porque es donde la arquitectura toca el modelo de confianza. Los documentos que permiten verificar cualquier credencial de la Universidad son **archivos estáticos servidos por un servidor web**. No hay lógica, no hay base de datos, no hay proceso que pueda fallar. Es lo más robusto posible, y su fragilidad está en otro lado: en el control del dominio, como advierte el capítulo 2.

El microsite distingue rutas públicas de rutas privadas, y la línea está donde corresponde: **verificar y consultar una credencial es público; emitir y revocar, no**. Un egresado no necesita cuenta para que le verifiquen el título, y un tercero tampoco.

## Autenticación y autorización

El control de acceso vive en el borde. El proxy consulta al servicio de autenticación antes de dejar pasar una petición a una ruta privada, de modo que **ningún servicio de aplicación implementa control de acceso propio**.

La ventaja es que hay un único lugar donde se decide quién entra. El costo es que ese lugar es crítico, y que su configuración —qué rutas son públicas y cuáles no— es parte del código de infraestructura y no de la aplicación. Una ruta privada que se olvide de declarar queda abierta, y nada en el servicio de destino lo impide.

La evolución de esta capa es un dato sobre el proceso que vale registrar. El microsite se construyó primero con un acceso básico, y **casi de inmediato** se extrajo la autenticación a un servicio propio. La razón del cambio no fue funcional sino de separación: mezclar la decisión de quién entra con el servidor que sirve la interfaz hace que cualquier cambio en una toque a la otra.

La sesión se resuelve con un testigo firmado en una cookie no accesible desde el navegador, con una vigencia acotada. El primer usuario que se registra queda como administrador, lo cual resuelve el arranque de una instalación nueva sin credenciales por omisión —que son las que nadie cambia—.

## Notificación por correo

El envío al titular es un servicio aparte, y lo es por la misma razón que la emisión es asincrónica: **un servidor de correo que no responde no debe interrumpir una emisión**. La emisión encola la notificación y termina; el envío ocurre después, con reintentos.

Las cuentas de envío se administran desde el sistema, con sus credenciales cifradas en la base. No hay configuración de correo en los archivos de configuración, y eso es deliberado: cambiar de proveedor de correo es una tarea administrativa corriente y no debería exigir tocar un archivo ni reiniciar un servicio.

Los envíos que fallan de forma terminal van a una cola aparte, igual que las emisiones. Es el mismo patrón, y su virtud es la misma: **lo que falla queda en algún lado en lugar de desaparecer**.

## La operación cotidiana

Descrito desde quien lo opera y no desde quien lo programó, el sistema hace tres cosas.

**Emitir**, que es cargar una planilla de egresados, elegir la plantilla y confirmar. Lo que sigue —la cola, el lote, el árbol, la transacción, el anclaje, las pruebas, los PDF, los correos— ocurre sin intervención, y el capítulo 17 mide cuánto tarda: unos segundos por lote, dominados por la espera de la red.

**Consultar**, que es ver lo emitido y su estado.

**Revocar**, que es marcar una credencial como anulada con su motivo. El capítulo 13 muestra lo que eso implica por debajo: una escritura en la base, sin transacción en la red y sin tocar el documento emitido.

Esa desproporción entre lo que el operador hace y lo que el sistema hace por debajo es, en última instancia, la medida de si la capa cumple su función. **La complejidad del capítulo 4 al 13 existe para que nada de ella llegue a quien emite un título.**
