# Arquitectura de UNQ-Cert

El capítulo anterior justificó reimplementar. Este describe qué se construyó, y reparte el material en dos: la arquitectura conceptual, que es parte del argumento, va acá; la referencia detallada —esquema de la base de datos, rutas, migraciones— va al anexo A, porque interrumpiría la lectura sin agregar al razonamiento.

## Vista general

El sistema son siete servicios, más dos componentes de infraestructura que no son propios: una base de datos (MySQL) y una cola de mensajes (RabbitMQ).

![Los siete servicios, el perímetro de red y las dependencias de estado. El detalle de rutas está en el anexo A.](figuras/arquitectura-servicios.svg){width=100%}

```{=typst}
<fig-arquitectura>
```

La principal pregunta que plantea esta arquitectura no es qué función cumple cada servicio, sino **qué justifica su separación en siete componentes independientes**. Una arquitectura monolítica habría simplificado tanto el despliegue como la operación y, considerando el volumen de transacciones previsto para una institución universitaria, habría ofrecido capacidad suficiente.

La decisión de descomponer el sistema no respondió, por lo tanto, a necesidades de rendimiento, sino a tres criterios arquitectónicos.

**Separación de procesos con diferentes requisitos operativos.** La emisión de credenciales es una tarea que puede ejecutarse de manera diferida, requiere varios segundos y depende de servicios externos. La autenticación, en cambio, exige respuestas inmediatas, mientras que la verificación es realizada por terceros ajenos a la institución. Separar estas responsabilidades permite gestionar sus tiempos de ejecución, dependencias y posibles fallas de manera independiente, evitando que un problema en uno de los procesos comprometa necesariamente el funcionamiento de los demás.

**Separación de componentes con distintos niveles de exposición.** El servicio de verificación debe ser accesible públicamente, mientras que el panel de emisión está reservado al personal autorizado de la institución. Mantenerlos como componentes independientes permite establecer controles de acceso y mecanismos de protección específicos para cada uno, reduciendo la superficie de ataque y limitando las posibles consecuencias de un incidente de seguridad. Esta separación no garantiza por sí sola el aislamiento, pero facilita su implementación mediante límites de seguridad claramente definidos.

**Separar lo que cambia por razones distintas.** La estructura del certificado cambia cuando cambia el estándar; el envío de correo, cuando cambia el proveedor; la operación, cuando cambia el procedimiento administrativo. Son tres fuentes de cambio independientes.

## Responsabilidades

| Servicio | Responsabilidad | Expuesto |
|:---------------------|:--------------------------------------------------|:-------------|
| `unq-cert-microsite` | Único punto de entrada: termina TLS, sirve la interfaz y enruta | Sí |
| `unq-cert-auth` | Sesión, usuarios y autorización | No |
| `unq-cert-tools` | Produce la credencial sin firmar a partir de plantilla y datos | No |
| `unq-cert-issuer` | Ancla, firma, persiste y gestiona la revocación | No |
| `unq-cert-verifier` | Ejecuta el grafo de verificación | No |
| `unq-cert-email` | Cuentas de envío y notificación al titular | No |
| `unq-did-resolver` | Resuelve la identidad del emisor | No |

: Los siete servicios y su responsabilidad. Solo el primero sale de la red interna.

```{=typst}
<tbl-servicios>
```

Que únicamente el primer componente esté expuesto públicamente no es una simple decisión de despliegue, sino una propiedad fundamental de la arquitectura de seguridad. Esta disposición permite concentrar los puntos de acceso externos en un único servidor web, que actúa como proxy inverso, en lugar de exponer directamente los siete servicios que integran el sistema. De este modo, se reduce la superficie de ataque y se centraliza el control del tráfico entrante.

## Comunicación

Los servicios se comunican de dos maneras, y la elección entre ellas sigue una regla simple: **HTTP donde hace falta una respuesta; cola de mensajes donde el trabajo es diferible.**

La emisión es diferible por naturaleza. Quien solicita un lote de certificados no puede esperar a que una red produzca un bloque, y tampoco debería: si la red no responde, la solicitud no tiene por qué perderse. La generación publica los certificados sin firmar en una cola y el emisor los consume a su ritmo. Los mensajes que fallan van a una cola de fallidos en lugar de desaparecer, lo cual —como se muestra más adelante en este trabajo— resultó ser el lugar donde aparecieron los lotes de una campaña de medición que el sistema dio por fallidos sin serlo.

La notificación al titular usa el mismo patrón por la misma razón: un servidor de correo que no responde no debe interrumpir una emisión.

Todo lo demás es HTTP directo, porque hay alguien esperando la respuesta.

## Persistencia

La única información que se persiste en la base relacional es la referente al estado de revocación de los documentos, siendo el único dato mutable del sistema.

El certificado emitido no está presente como fuente de verdad en la base de datos. El documento firmado es autocontenido, y el sistema lo conserva para poder servirlo, no porque haga falta para el proceso de verificación. Esa distinción es relevante, ya que si la base de datos desapareciera, las credenciales emitidas seguirían siendo verificables.

## Configuración centralizada

El sistema utiliza un único archivo de configuración estructural, mientras que los secretos se gestionan por separado. Para evitar duplicaciones, los valores que dependen de otros se calculan automáticamente. Por ejemplo, la dirección pública del sistema se declara una sola vez y, a partir de ella, se generan las direcciones necesarias para los distintos componentes.

Esta decisión responde a un problema concreto: ciertos datos, como el dominio público, debían configurarse en múltiples lugares, entre ellos el documento DID, el perfil del emisor, la plantilla del certificado, el verificador y el resolvedor. Modificar el dominio implicaba actualizar manualmente cinco configuraciones diferentes, con el riesgo de introducir inconsistencias si alguna quedaba desactualizada. La centralización elimina esta duplicación y permite que un cambio se propague de manera coherente a todos los componentes que dependen de él.

Sin embargo, centralizar la configuración no garantiza que los valores sean adecuados para cualquier entorno de ejecución. Un parámetro puede estar definido en un único lugar y seguir dependiendo de las características particulares del entorno para el que fue establecido.

Este límite se observa en dos parámetros relacionados con las operaciones sobre la cadena de bloques: el tiempo máximo de espera para confirmar una transacción y el saldo mínimo requerido en una cuenta. Ambos habían quedado ajustados implícitamente a las condiciones de BFA, una red con tiempos de confirmación relativamente bajos y costos de operación reducidos. El tiempo de espera, fijado en 120 segundos, resultaba suficiente en BFA, pero podía ser superado en Sepolia, la red de pruebas pública de Ethereum. Del mismo modo, el saldo mínimo permitía cubrir aproximadamente cuatro operaciones de anclaje en BFA, mientras que, con los costos de gas de la red principal de Ethereum, no habría alcanzado siquiera para una.

Estos casos muestran que la centralización resuelve el problema de la duplicación de configuraciones, pero no el de la portabilidad de sus valores. Para que un sistema pueda operar correctamente en distintos entornos, no basta con que sus parámetros sean modificables: también es necesario identificar de qué condiciones dependen y establecer criterios para ajustarlos a cada entorno.

## Despliegue

El sistema se despliega mediante una configuración de composición de contenedores que define los servicios, sus dependencias y las condiciones de comunicación entre ellos. En este esquema se adoptaron tres decisiones arquitectónicas orientadas a simplificar la operación, centralizar los controles de seguridad y favorecer la reproducibilidad de los despliegues.

**Terminación de TLS en el perímetro.** El proxy inverso es el único servicio expuesto públicamente y se encarga de gestionar las conexiones HTTPS. Los demás servicios se comunican sin cifrado adicional dentro de una red interna de contenedores. Esta decisión simplifica la administración de certificados y la configuración de las comunicaciones, pero requiere que la red interna permanezca aislada y no sea accesible directamente desde el exterior.

**Centralización de la autorización.** Antes de permitir el acceso a una ruta protegida, el proxy consulta al servicio de autenticación para determinar si la solicitud está autorizada. De esta manera, los servicios de aplicación no necesitan implementar individualmente el control de acceso a esas rutas. La principal ventaja es la aplicación de una política de autorización centralizada; la contrapartida es que el proxy se convierte en un componente crítico para la seguridad del sistema. Su configuración, por lo tanto, debe tratarse como parte integral de la implementación y estar sujeta a revisión y control de versiones.

**Fijación de versiones de dependencias.** Cada imagen de contenedor declara versiones específicas de sus dependencias, con el objetivo de reducir la variabilidad entre entornos y facilitar la reproducción de los despliegues. Es la misma lección aprendida antes por las malas, aplicada acá desde el principio. Sin embargo, fijar las versiones de manera independiente en cada servicio no garantiza la compatibilidad entre ellos: más adelante en este trabajo se muestra que dos servicios pueden mantener dependencias estables y, aun así, quedar congelados en versiones incompatibles entre sí.
