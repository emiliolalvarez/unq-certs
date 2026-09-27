# El motor de verificación

El verificador es el componente que más dice sobre el trabajo, por una razón asimétrica: el emisor lo usa la institución, y el verificador lo usa cualquiera. Es también el que tuvo que rehacerse más veces, porque cada resultado de la Parte III lo tocó.

## La verificación como grafo

La decisión de diseño que ordena todo el capítulo es que la verificación **no es una secuencia sino un grafo de pasos con dependencias**.

Una verificación secuencial se detiene en el primer error. Es lo natural —si el hash no coincide, para qué seguir— y tiene un costo que solo se advierte cuando algo falla: **el informe dice dónde se cortó, no qué estaba mal**. Quien recibe «el certificado es inválido» sin más no sabe si le presentaron un documento falsificado, si el emisor no está publicado, o si la red de anclaje está caída.

Un grafo permite otra cosa. Cada paso declara de qué datos depende, y corre apenas esos datos están disponibles, con independencia de lo que haya pasado en otras ramas. Un fallo no detiene el proceso: invalida el veredicto y deja sin correr a sus dependientes, pero **las ramas independientes se ejecutan igual**.

![Los quince pasos y sus dependencias. Sombreados, el núcleo criptográfico; las ramas de identidad, vigencia y revocación son independientes entre sí.](figuras/verificacion-grafo.svg){width=100%}

```{=typst}
<fig-grafo>
```

La figura muestra por qué eso importa. La comprobación del anclaje y la de la identidad del emisor confluyen recién al final; hasta ahí son ramas separadas. Un certificado cuya red de anclaje no responde puede, aun así, informar que su hash es correcto, que su prueba de inclusión es consistente, que el emisor está publicado y que la credencial no expiró. Eso es un diagnóstico; «inválido» no lo es.

## Los quince pasos

Los pasos se agrupan en cinco ramas, que corresponden a las garantías del capítulo 4.

| Rama | Pasos | Qué establece |
|:------------------------|:--------------|:-------------------------------------------|
| Estructura | s01, s02 | El documento es un certificado bien formado y su prueba es legible |
| Integridad | s03, s04, s05 | El documento no fue alterado y pertenecía a su lote |
| Anclaje | s06, s07 | El lote quedó registrado en la red |
| Identidad del emisor | s08, s09, s10, s11, s15 | Quien firmó la transacción controla la clave del emisor declarado |
| Estado | s12, s13, s14 | La credencial está vigente |

: Las cinco ramas del grafo de verificación y la garantía que establece cada una.

```{=typst}
<tbl-ramas>
```

Las dependencias declaradas son **de datos**: la comparación de hashes necesita el hash local y el decodificado, y por eso depende de los dos pasos que los producen. Esa es la única clase de dependencia legítima, y el capítulo 16 documenta qué ocurre cuando se declara otra.

## Aprobado, fallado, omitido

El motor tiene tres resultados por paso, y la semántica del tercero fue la decisión más discutida del componente.

Un paso **falla** cuando encuentra evidencia en contra. Un paso se **omite** en dos situaciones distintas, y la distinción es la clave:

- **El paso decide que no aplica.** Una credencial que no declara estado de revocación no es revocable, porque el campo es opcional en el modelo de W3C. El paso no puede aprobar ni fallar: no hay nada que comprobar.
- **El motor no lo ejecutó**, porque sus dependencias no se satisficieron.

La diferencia está en qué se sabe. En el primer caso el paso corrió y estableció algo —que no hay mecanismo declarado—; en el segundo no corrió y no se sabe nada. Por eso **un paso que se declara no aplicable satisface a sus dependientes, y uno que el motor no ejecutó los sigue bloqueando**. Y por eso el veredicto es inválido únicamente ante un fallo: un paso no aplicable no invalida nada.

Esta semántica no estaba al principio. El diseño original trataba la ausencia de estado de revocación como un fallo, y el capítulo 16 muestra la consecuencia: **el verificador rechazaba toda credencial Blockcerts que no usara este mecanismo de revocación**, categoría que incluye la totalidad de la salida de la implementación de referencia.

El error de fondo no era tratar mal un caso particular, sino **confundir la ausencia de una afirmación con una afirmación negativa**. Que una credencial no declare cómo se revoca no dice que esté revocada; dice que no es revocable.

## Una dependencia que no corresponde

Hay una deuda conocida en este componente, y el capítulo la consigna porque sigue vigente.

Diez de los quince pasos declaran como dependencia la comprobación de revocación. No es un efecto emergente: está escrito así. La intención —si está revocado, lo demás da igual— es un criterio de negocio razonable, codificado como si fuera una dependencia técnica, y no lo es. **Comprobar un bit en una lista de estado no es requisito para recalcular un hash, validar una prueba de inclusión ni derivar una dirección desde una clave pública.**

La consecuencia es que el informe de una credencial **efectivamente revocada** pierde todo diagnóstico sobre su integridad: diez pasos quedan sin ejecutar. El verificador pierde, justo ahí, la propiedad que lo distingue de una verificación con cortocircuito.

Con la semántica de omisión ya incorporada, la dependencia dejó de afectar a las credenciales que no declaran estado, que era el caso urgente. Retirarla de donde no corresponde es una corrección acotada y pendiente, y el capítulo 17 explica por qué no se aplicó cuando se detectó: habría alterado el comportamiento que esa campaña estaba midiendo.

## Resolución de la identidad y comprobación del anclaje

Las dos ramas que necesitan salir a la red merecen una nota cada una.

La **identidad** se resuelve como describe el capítulo 2: del método de verificación declarado en la prueba se obtiene el identificador, se resuelve el documento, se localiza la clave, se comprueba que esté autorizada a firmar, y de ella se deriva la dirección que debería haber firmado la transacción de anclaje. El componente admite dos formatos de clave, porque el ecosistema usa ambos.

El **anclaje** se comprueba consultando la transacción y contrastando su contenido con la raíz que la prueba declara. Acá el sistema hace las llamadas a la red directamente, sin biblioteca intermedia, lo que le permite —a diferencia de las herramientas del ecosistema, según muestra el capítulo 16— **enviar las cabeceras de autenticación que un nodo institucional exige**. Esa capacidad, que en el sistema propio es un detalle de configuración, es exactamente la contribución que el capítulo 16 identifica como la más valiosa de las que faltan aguas arriba.
