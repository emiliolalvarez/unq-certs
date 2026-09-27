# Infraestructura de anclaje: Ethereum y Blockchain Federal Argentina

Los capítulos anteriores trataron la red de anclaje como una caja: un lugar donde se escribe un valor y del que puede leerse después. Este capítulo la abre, porque la elección de **cuál** red condiciona el costo, la previsibilidad y —como muestra el capítulo 16— quién puede verificar. Es el marco que el capítulo 17 pone a medir.

## Qué se paga al anclar

Las redes compatibles con la máquina virtual de Ethereum cobran cada operación en una unidad de trabajo computacional. Una transacción tiene un costo de base —veintiún mil unidades, por el solo hecho de existir— más el costo de lo que haga y de los datos que lleve.

La transacción de anclaje no hace nada: es un envío a sí mismo, de valor cero, cuyo único contenido útil son los treinta y dos bytes de la raíz de Merkle. No ejecuta contratos ni modifica estado más allá de registrarse. **Casi todo lo que paga es el costo de base**, y el resto es el precio de esos treinta y dos bytes.

De ahí se sigue lo que el capítulo 4 anticipó y el 17 confirma: como el tamaño del dato no depende de cuántos certificados componen el lote, el costo tampoco. Y de ahí se sigue también algo menos evidente: **el precio de los bytes de datos es la única parte del costo que varía entre redes**, porque el costo de base es el mismo en todas. Medir el gas de esta transacción es, por lo tanto, una forma de averiguar qué reglas aplica una red.

## Los niveles de reglas

Las reglas de la máquina virtual cambiaron varias veces, y esos cambios se aplican por red y en distintos momentos. Tres de ellos importan para este trabajo, y los tres tocan exactamente el precio de los datos.

**Originalmente**, cada byte de datos distinto de cero costaba sesenta y ocho unidades, y cada byte nulo, cuatro. La asimetría premiaba los datos comprimibles.

**Una modificación de 2019** redujo el precio del byte no nulo de sesenta y ocho a dieciséis [@eip2028], con el argumento de que el costo anterior sobreestimaba la carga real que los datos imponen a la red.

**Una modificación de 2025** introdujo un **piso** para las transacciones que llevan muchos datos y poca computación [@eip7623]. La motivación fue desalentar el uso de la red principal como capa de almacenamiento barato. El piso se calcula sobre una medida que cuenta cada byte no nulo como cuatro unidades, y se cobra cuando supera al precio estándar.

Una transacción de anclaje cae de lleno en el caso que la última modificación encarece: **es datos puros y computación nula**. Paga el piso, no el precio estándar.

La consecuencia es que dos redes en niveles distintos cobran distinto por la misma transacción, y que la diferencia se puede descomponer aritméticamente hasta identificar en qué nivel está cada una. El capítulo 17 lo hace: los valores medidos ajustan sin resto, y ubican a las dos redes comparadas **en extremos opuestos de la secuencia**, sin que ninguna cobre el precio intermedio.

## Redes públicas y redes de prueba

Una red pública es abierta: cualquiera participa, cualquiera envía transacciones, y quien las envía **compite por ser incluido**. Esa competencia se resuelve por precio, y de ella surgen dos propiedades que el capítulo 17 mide. La primera es que el costo unitario fluctúa con la demanda. La segunda, más importante para este caso de uso, es que **el tiempo hasta la inclusión es variable**, porque depende de con quién se compita en ese momento.

Las redes de prueba replican el funcionamiento de la principal con unidades sin valor de mercado, para poder desarrollar sin gastar. Eso las hace imprescindibles para un trabajo como este y, a la vez, **limita el valor probatorio de lo que se ancle en ellas**: nada garantiza su permanencia, y varias han sido discontinuadas. Una credencial anclada en una red de prueba tiene valor demostrativo, no institucional. El capítulo 17 declara esta limitación entre sus amenazas a la validez.

## Blockchain Federal Argentina

BFA es una red compatible con la máquina virtual de Ethereum, de alcance nacional, sostenida por un conjunto de organismos públicos, universidades y entidades privadas. Su propósito declarado es ofrecer infraestructura de registro a aplicaciones de interés público, y **existe ya un caso de uso de títulos académicos** sobre ella [@bfa-titulos], lo cual sitúa a este trabajo en una línea de aplicación previa y no en terreno inexplorado.

Tres rasgos la distinguen de una red pública abierta para lo que aquí interesa.

**El consenso es por prueba de autoridad.** Los bloques los producen nodos identificados y autorizados, en lugar de participantes anónimos que compiten. Eso elimina la competencia por inclusión y, con ella, la principal fuente de variabilidad en el tiempo de confirmación. El capítulo 17 mide esa diferencia y resulta ser el hallazgo central de la comparación.

**La participación es institucional.** Se accede como entidad registrada, no de forma anónima. Para una universidad pública eso es más afinidad que restricción: la institución ya tiene la clase de existencia formal que la red requiere.

**El gas se aprovisiona a las cuentas registradas.** Esta es la propiedad que más se malinterpreta, y conviene enunciarla con precisión porque de ella depende la segunda hipótesis del trabajo.

## Qué significa que «no tiene costo»

Se dice con frecuencia que las transacciones de BFA son gratuitas. **No lo son.** Al ser una red compatible con la máquina virtual de Ethereum, consume gas exactamente igual que cualquier otra, el recibo de cada transacción lo registra, y una cuenta sin saldo no puede operar.

Lo que ocurre es distinto y es mejor: **la red aprovisiona el gas a las entidades registradas**. La magnitud relevante para la institución no es el precio de la transacción sino su **costo de adquisición**, y ese sí es nulo: la Universidad no tiene que comprar ni custodiar criptomoneda para emitir credenciales.

La distinción no es un tecnicismo. Decir que no hay costo oculta el mecanismo del que depende la ventaja, y un mecanismo que se desconoce no se puede evaluar, ni exigir, ni reclamar cuando falla. El capítulo 17 documenta precisamente una falla de ese mecanismo: en la red de prueba el aprovisionamiento **no es automático**, la cuenta emisora se agotó durante la campaña de medición y hubo que solicitar reposición. Existe la referencia informal de que en la red productiva sí lo es, pero mientras no haya fuente escrita el trabajo reporta lo observado y declara el resto como no verificado.

Para una institución pública, que el acceso al gas sea un trámite administrativo con su contraparte institucional —y no una compra en un mercado— es probablemente la diferencia más importante entre las dos opciones. No es una ventaja técnica: es una ventaja de encaje institucional, y de esas depende que un sistema llegue a usarse.
