# Informe final del Seminario Final

Documento exigido por el Artículo 33 y el Anexo III de la RCDCyT 228/17. El plan que lo gobierna está en `../Tesina_Plan.md`; las decisiones de escritura, en `ESTILO.md`.

## Construir

```bash
./build.sh              # → Tesina.pdf
./build.sh /ruta/x.pdf  # a una ruta explícita
```

Requiere `pandoc` y `typst`. Las fuentes (Libertinus Serif, DejaVu Sans Mono) vienen embebidas en typst, así que no hay que instalar ninguna: el PDF sale igual en cualquier máquina.

El PDF no se versiona —se reconstruye en un segundo y ensuciaría el historial con binarios en cada corrida.

> **Cuidado con dejarlo abierto en Vista Previa.** Vista Previa escribe sobre el archivo: una rotación accidental (⌘R) o cualquier anotación se guardan encima del PDF construido, en modo incremental. Pasó una vez: la página del capítulo 1 quedó apaisada y no había nada mal en la plantilla.
>
> Cómo se reconoce: `pdfinfo Tesina.pdf` muestra un `Producer` de macOS y una `ModDate` posterior a la `CreationDate`. Las páginas con la bandera puesta salen con `pdfinfo -f 1 -l 999 Tesina.pdf | grep 'rot:'`.
>
> Cómo se arregla: `rm Tesina.pdf && ./build.sh`. Conviene cerrar el documento en Vista Previa antes, o puede volver a escribir su versión encima.

## Archivos

| Archivo | Qué es |
|---|---|
| `metadata.yaml` | Datos de la portada. Tiene los marcadores que faltan completar. |
| `plantilla.typ` | Plantilla typst: portada del Anexo III, índices, numeración, estilos. |
| `referencias.bib` | Bibliografía, en BibTeX. Se cita con `[@clave]`. |
| `cuerpo/*.md` | Los capítulos. |
| `figuras/` | Imágenes, vectoriales. Las del capítulo 17 las genera `scripts/e2_figuras.py` a partir de los CSV de mediciones: ninguna cifra se escribe a mano, así que si una medición cambia, la figura cambia con ella. |
| `ESTILO.md` | Registro de escritura: persona, tiempo verbal, terminología, evidencia. |

## Orden de los capítulos

Es el orden alfabético de los archivos de `cuerpo/`, y por eso van numerados. Para insertar un capítulo entre el 10 y el 11 conviene renumerar los siguientes, no inventar un `10a`.

Las portadillas de parte y el cambio de numeración de los anexos se hacen con bloques typst crudos dentro del markdown:

~~~markdown
```{=typst}
#parte("I", "Marco teórico-conceptual")
```
~~~

## Cómo se mide el avance

Cada sección sin escribir lleva una nota que dice qué va ahí y de dónde sale el material:

```markdown
> **Pendiente.** Qué hay que escribir y con qué fuente.
```

Escribir la sección es reemplazar esa nota. Cuántas quedan:

```bash
grep -rho '^> \*\*Pendiente' cuerpo | wc -l
```

Cuando llega a cero, el documento está escrito. Mientras tanto el PDF muestra lo escrito y lo que falta, en su lugar, que es más útil que una lista aparte.
