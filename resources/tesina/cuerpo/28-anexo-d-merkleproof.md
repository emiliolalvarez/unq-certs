# Formato de la prueba MerkleProof2019

> El detalle de bytes que el capítulo 4 deliberadamente no incluye.

## De la cadena al contenido

El valor de prueba es una cadena de texto que lleva un prefijo declarando su codificación. Quitado el prefijo, lo que queda se decodifica en bytes, y esos bytes son una estructura binaria compacta.

```
valor de prueba  →  quitar el prefijo  →  decodificar  →  estructura binaria
```

La estructura es un mapa con claves numéricas, y cada una de las cuatro que contiene guarda una pieza distinta de la prueba.

| Clave | Pieza | Contenido |
|:------|:----------------|:------------------------------------------------|
| `0` | Raíz de Merkle | El valor que se ancló en la red, 32 bytes |
| `1` | Hash objetivo | El hash de este certificado, 32 bytes |
| `2` | Anclas | Referencias a las transacciones de anclaje |
| `3` | Camino | Los nodos hermanos que llevan del hash a la raíz |

: Las cuatro piezas de la prueba y su clave en la estructura binaria.

```{=typst}
<tbl-d-piezas>
```

## Una particularidad que confunde

Los valores del mapa **están codificados dos veces**: lo que se obtiene al decodificar la estructura principal no es el valor final sino otra estructura que hay que decodificar de nuevo.

Afecta a la raíz, al hash objetivo, a cada hermano del camino y al identificador de cada transacción. No afecta a los números —dirección de cada paso del camino, familia de red, identificador de cadena—, que van directos.

Es una peculiaridad del formato y no tiene justificación aparente, pero hay que conocerla: quien decodifique una sola vez obtendrá valores que parecen datos binarios sin sentido, y es el error más probable al implementar esta parte desde cero.

## El camino

El camino es una lista de pares. Cada par indica de qué lado está el hermano y cuál es su valor.

La dirección importa porque concatenar en orden inverso produce otro hash. Quien verifica parte del hash del certificado y, por cada paso, combina en el orden que el par indica, hasta obtener un valor que debe coincidir con la raíz.

Si el lote tenía un solo certificado, el camino está vacío y la raíz coincide con el hash del documento.

## El ancla

Cada ancla declara tres cosas: la familia de red, el identificador de cadena y el identificador de la transacción.

El identificador de cadena es el que determina **contra qué red hay que consultar**, y es el campo que el capítulo 16 señala como único punto en el que un certificado anclado en la Blockchain Federal Argentina difiere de uno anclado en una red pública. El documento es, en todo lo demás, idéntico.

## La secuencia completa de decodificación

1. Comprobar el prefijo de codificación y quitarlo.
2. Decodificar el resto a bytes.
3. Decodificar la estructura binaria, obteniendo el mapa de cuatro claves.
4. Por cada valor del mapa, aplicar la segunda decodificación donde corresponda: la raíz y el hash objetivo pasan a su representación hexadecimal; las anclas, a texto; el camino, a una lista de pares de dirección y hash.

El proyecto implementa esta secuencia en el verificador y la inversa en el emisor, e incluye además una herramienta de línea de comandos que decodifica un valor de prueba, pensada para diagnóstico.

## Qué queda anclado

Vale cerrar recordando lo que va a la red, porque la estructura anterior puede dar una impresión equivocada de tamaño.

A la cadena viajan **treinta y dos bytes**: la raíz, y nada más. Todo lo demás —el hash, el camino, las anclas— vive dentro del certificado y se transporta con él. Es por eso que el costo de anclaje es constante con independencia del tamaño del lote, como mide el capítulo 17.
