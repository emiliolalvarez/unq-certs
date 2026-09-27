# Instalación, configuración y uso

> Anexo obligatorio por el Artículo 37 del reglamento —que agrega explícitamente el **uso** a la instalación y la configuración— y por el ítem 8 del Anexo III.

Este anexo describe cómo poner el sistema en funcionamiento y cómo operarlo. El código fuente es parte de la entrega digital, según el mismo artículo; el anexo E indica cómo se entrega.

## Requisitos

| Requisito | Para qué |
|:-----------------------------------|:------------------------------------------------|
| Docker 24 o posterior, con Compose | Ejecutar el sistema. Es la única dependencia de ejecución |
| Git | Obtener el código |
| OpenSSL | Generar certificados de transporte, si no se aportan propios |
| Go 1.23 o posterior | Solo para compilar el asistente de configuración desde el código |
| Clave privada de la cuenta emisora | Firmar las transacciones de anclaje |
| Acceso a un nodo de la red | Anclar y consultar |

: Requisitos de instalación.

```{=typst}
<tbl-b-requisitos>
```

Vale subrayar la segunda columna de la primera fila. **Ninguno de los siete servicios exige instalar su lenguaje ni sus dependencias en la máquina anfitriona**: todo se resuelve dentro de los contenedores, con versiones congeladas. Es la lección del capítulo 7, donde levantar el ecosistema original sin contenedores producía una configuración que existía en una sola máquina.

Los dos requisitos de red merecen una aclaración según la elección del capítulo 17. Sobre la Blockchain Federal Argentina, el nodo es institucional y exige un testigo de acceso, y el gas lo aprovisiona la red. Sobre una red pública de prueba hace falta un proveedor de acceso y fondear la cuenta emisora.

## Instalación

El sistema se instala en tres pasos.

**Obtener el código y compilar el asistente**, si no se usa el binario provisto. El asistente es un programa interactivo de terminal.

**Ejecutar el asistente**, que en su modo completo recorre la configuración entera y genera cuatro archivos: los dos de configuración —el estructural y el de secretos— y los dos documentos de identidad del emisor, a partir de sus plantillas.

**Levantar el conjunto** con la definición de composición. Los servicios aplican sus migraciones al iniciar, de modo que no hay un paso de preparación de la base.

El asistente valida lo que recibe antes de persistirlo: comprueba el formato de la dirección emisora, exige una longitud mínima al secreto de sesión y verifica que las cabeceras del nodo sean sintácticamente válidas. Es una defensa modesta contra la clase de error que se descubre tarde.

## Configuración

### Los dos archivos

El criterio está descrito en el anexo A: **lo secreto va en un archivo que no se versiona; lo estructural, en uno que sí**.

La regla práctica para decidir dónde va un valor nuevo es preguntarse si publicarlo comprometería el sistema. El dominio público no; la contraseña de la base, sí. El caso intermedio son las cabeceras de acceso al nodo, y el formato lo resuelve declarando la cabecera en lo estructural y su valor en el entorno.

### La identidad del emisor

Los dos documentos del capítulo 2 se generan desde plantillas con marcadores que el asistente sustituye: el dominio, las dos coordenadas de la clave pública, y los datos institucionales.

Las coordenadas se derivan de la clave privada con una herramienta que el proyecto incluye. **Esa clave es el activo más sensible del sistema**: quien la tenga puede emitir credenciales a nombre de la Universidad, y cambiarla invalida la verificación de todo lo emitido con la anterior, por lo que dice el capítulo 3.

Hay un requisito del perfil del emisor que conviene no omitir, porque no produce ningún síntoma local: **debe declarar el campo de clave pública**, aunque el verificador propio nunca lo consulte. Sin él, las herramientas del ecosistema fallan al interpretar la identidad. Es el cuarto defecto del capítulo 16.

### La red de anclaje

Se declaran el nodo, la familia de red, el identificador de cadena, la dirección emisora y el método de verificación. Si el nodo exige autenticación, se declara además la cabecera correspondiente.

El identificador de cadena tiene que **coincidir con aquel en el que los certificados fueron anclados**. Un verificador apuntado a otra red informa que no puede confirmar la transacción, y el mensaje no sugiere que el problema sea de configuración: es el obstáculo que el capítulo 8 documenta en su forma de 2025 y el capítulo 16 vuelve a encontrar.

### La revocación

La capacidad de la lista **debe ser de al menos 131.072 posiciones**. No es un parámetro de ajuste: es el mínimo que fija la especificación por privacidad de rebaño, y las herramientas del ecosistema rechazan listas más cortas sin leerlas, según explican los capítulos 5 y 16.

Ampliar la capacidad de una lista existente es seguro, porque las posiciones son absolutas y no se desplazan.

### La plantilla del certificado

Una advertencia que el capítulo 3 fundamenta y que corresponde repetir acá, donde alguien va a tocar la plantilla: **la plantilla lleva el contexto final y determina el alcance de la prueba**. Debe declarar el vocabulario de la lista de estado; sin él, el bloque de revocación no queda cubierto por el hash.

Modificar la plantilla, la canonicalización o la identidad del emisor **afecta de forma retroactiva a lo ya emitido**. Antes de hacerlo conviene consultar la clasificación de cambios que el proyecto documenta, que distingue los que alcanzan a lo emitido de los que no.

### Publicación sin puerto

Por omisión el sistema expone su punto de entrada en un puerto propio, y ese puerto aparece en todas las direcciones públicas: los enlaces de verificación, los códigos de los PDF, la dirección de la lista de estado y el identificador del emisor.

Para direcciones sin puerto hace falta un proxy inverso externo que atienda en el puerto habitual y derive al microsite. **Conviene decidirlo antes de emitir en producción**, porque el identificador del emisor y las direcciones quedan dentro de los certificados.

## Uso

### Emitir

Desde el panel: cargar los datos de las personas destinatarias, elegir la plantilla y confirmar. El sistema genera las credenciales sin firmar, las encola, las procesa por lotes, ancla la raíz, inserta las pruebas, persiste, genera los PDF y encola las notificaciones.

Los dos parámetros que gobiernan el comportamiento del lote son el tamaño y el tiempo de espera del consumidor. El capítulo 17 mide sus efectos y deja una recomendación: **un tiempo de espera largo con lotes chicos hace que una emisión parezca lenta cuando lo que ocurre es que el consumidor espera mensajes que no van a llegar.**

### Verificar

La verificación es pública y no requiere cuenta. Se puede arrastrar el documento a la interfaz, seguir el código impreso en el PDF, o llamar a la ruta correspondiente.

El informe detalla el resultado de cada uno de los quince pasos, y esa granularidad es deliberada: como explica el capítulo 12, un veredicto sin desglose no permite distinguir un documento adulterado de una red que no responde.

### Revocar

Desde el panel, sobre un certificado emitido, indicando el motivo. Tiene efecto inmediato sin transacción en la red. El documento emitido no cambia —no puede cambiar—; lo que cambia es el bit de su posición en la lista de estado.

### Consultar

El panel lista lo emitido con su estado, y permite descargar el documento, el PDF y la dirección de verificación. Las consultas por identificador son públicas, porque quien recibe una credencial tiene que poder obtenerla sin credenciales de acceso.

## Ejecución de las pruebas

Cada servicio ejecuta su batería de forma independiente, dentro de un contenedor y sin infraestructura: no hacen falta ni base de datos ni cola, porque las dependencias están sustituidas por dobles.

| Servicio | Archivos | Pruebas |
|:---------------------|---------:|--------:|
| `unq-cert-issuer` | 19 | 110 |
| `unq-cert-verifier` | 6 | 69 |
| `unq-cert-tools` | 4 | 36 |
| `unq-cert-auth` | 2 | 35 |
| `unq-cert-email` | 6 | 22 |
| `unq-cert-microsite` | 0 | 0 |
| `unq-did-resolver` | 0 | 0 |
| Asistente de configuración | — | 20 |
| **Total** | | **292** |

: Baterías de prueba por servicio, al 26 de septiembre de 2026.

```{=typst}
<tbl-b-pruebas>
```

Las dos filas en cero son un incumplimiento y no una omisión de este anexo. El capítulo 18 lo trata: son los dos componentes que no están en Python, y el resolvedor de identidad solo declara una comprobación sintáctica, que no es una prueba.

Que la batería corra sin infraestructura es una propiedad que conviene preservar. Una prueba que exige levantar una base de datos se ejecuta menos, y una prueba que se ejecuta menos deja de cumplir su función.
