# Arquitectura de UNQ-Cert

El capítulo 9 justificó reimplementar. Este describe qué se construyó, y reparte el material en dos: la arquitectura conceptual, que es parte del argumento, va acá; la referencia detallada —esquema de la base de datos, rutas, migraciones— va al anexo A, porque interrumpiría la lectura sin agregar al razonamiento.

## Vista general

El sistema son siete servicios, más dos componentes de infraestructura que no son propios: una base de datos (MySQL) y una cola de mensajes (RabbitMQ).

![Los siete servicios, el perímetro de red y las dependencias de estado. El detalle de rutas está en el anexo A.](figuras/arquitectura-servicios.svg){width=100%}

```{=typst}
<fig-arquitectura>
```

La pregunta que una arquitectura así debe responder no es qué hace cada servicio sino **por qué son siete y no uno**. Un sistema monolítico habría sido más simple de desplegar y de operar, y para el volumen de una universidad habría alcanzado sobradamente.

La descomposición responde a tres criterios, y ninguno es el rendimiento.

**Separar lo que tiene ritmos distintos.** La emisión es un trabajo diferible que puede tardar segundos y depende de una red externa; la autenticación tiene que responder de inmediato; la verificación la ejercen terceros que no son la institución. Meterlos en un mismo proceso ata el destino de los tres al del más frágil.

**Separar lo que tiene superficies de exposición distintas.** El verificador atiende a cualquiera; el panel de emisión, solo a personal autorizado. Que sean componentes distintos permite que un compromiso del primero no alcance al segundo.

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

Que solo el primero esté expuesto no es un detalle de despliegue: es la propiedad que hace que la superficie de ataque del sistema sea la de un servidor web con una configuración de proxy, y no la suma de siete servicios.

## Comunicación

Los servicios se comunican de dos maneras, y la elección entre ellas sigue una regla simple: **HTTP donde hace falta una respuesta; cola de mensajes donde el trabajo es diferible.**

La emisión es diferible por naturaleza. Quien solicita un lote de certificados no puede esperar a que una red produzca un bloque, y tampoco debería: si la red no responde, la solicitud no tiene por qué perderse. La generación publica los certificados sin firmar en una cola y el emisor los consume a su ritmo. Los mensajes que fallan van a una cola aparte en lugar de desaparecer, lo cual —como muestra el capítulo 17— resultó ser el lugar donde aparecieron los lotes de una campaña de medición que el sistema dio por fallidos sin serlo.

La notificación al titular usa el mismo patrón por la misma razón: un servidor de correo que no responde no debe interrumpir una emisión.

Todo lo demás es HTTP directo, porque hay alguien esperando la respuesta.

## Persistencia

El estado vive en una base relacional, y conviene señalar qué **no** está ahí.

No está el certificado emitido como fuente de verdad: el documento firmado es autocontenido, y el sistema lo conserva para poder servirlo, no porque haga falta para verificarlo. Esa distinción es el corazón del modelo del capítulo 1 —si la base de datos desapareciera, las credenciales emitidas seguirían siendo verificables—.

Sí está el estado de revocación, que es lo único mutable del sistema y el tema del capítulo 13.

## Configuración centralizada

El sistema tiene un único archivo de configuración estructural, con los secretos aparte, y valores **derivados** en lugar de repetidos: la dirección pública se declara una vez y las demás se calculan a partir de ella.

El problema que motivó centralizar es concreto y conocido. Un dato como el dominio público aparecía en el documento DID, en el perfil del emisor, en la plantilla del certificado, en la configuración del verificador y en la del resolvedor. Cambiarlo exigía tocar cinco lugares, y **un sistema en el que un cambio hay que hacerlo cinco veces es un sistema en el que ese cambio se hace mal cuatro de cada cinco**. El capítulo 17 encuentra el mismo patrón en otra forma: dos umbrales numéricos calibrados contra una sola cadena, que nadie había decidido explícitamente pero que tampoco estaban en un lugar donde se los pudiera revisar.

La centralización tiene un límite que el propio trabajo expuso y conviene decir: **centralizar la configuración no vuelve portables los valores**. Los dos umbrales del capítulo 17 estaban perfectamente centralizados y seguían siendo absolutos.

## Despliegue

Todo el sistema se despliega con una definición de composición de contenedores. Las decisiones que importan son tres.

**TLS termina en el borde.** El único servicio expuesto lo termina; los demás dialogan en claro dentro de la red interna. Es una simplificación deliberada, y su condición de validez es que esa red no sea accesible desde afuera.

**La autorización también ocurre en el borde.** El proxy consulta al servicio de autenticación antes de dejar pasar una petición a una ruta privada, de modo que **ningún servicio de aplicación implementa control de acceso**. La ventaja es que hay un solo lugar donde se decide quién entra; el costo es que ese lugar es crítico y su configuración es parte del código.

**Las dependencias están congeladas.** Cada imagen declara sus versiones. Es la misma lección del capítulo 7, aprendida allá por las malas, aplicada acá desde el principio —aunque el capítulo 18 documenta que congelar por servicio no impide que dos servicios queden congelados en versiones incompatibles entre sí—.
