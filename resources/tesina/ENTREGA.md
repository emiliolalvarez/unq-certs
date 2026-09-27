# Entrega del Seminario Final

> Qué se entrega, a quién y en qué forma, según los Artículos 35 y 37 de la RCDCyT 228/17. Documento de trabajo: no forma parte de la entrega.

## Qué exige el reglamento

**Artículo 35.** Se presenta ante el Director de la Carrera, **por correo electrónico**, una copia digital del informe para el Departamento de Ciencia y Tecnología. Si se pide expresamente, hasta tres copias impresas para el jurado.

El informe debe ir **acompañado de dos notas**: la propuesta de jurados y la de presentación final (Anexos IV y V). Van dirigidas al Director de la Carrera, **firmadas por el estudiante y avaladas por el Director y el Codirector**.

**Artículo 37.** Si el trabajo incluye código fuente, **el código es parte de la entrega digital**, y el informe debe incluir documentación de diseño e instrucciones de instalación, configuración y uso.

## Qué se entrega

| Pieza | Estado | Dónde |
|:------------------------------------|:--------------|:----------------------------------|
| Informe final en PDF | ✅ Listo | `Tesina.pdf`, se reconstruye con `./build.sh` |
| Notas de los Anexos IV y V | ✅ Listo | `notas/Notas_presentacion.pdf` |
| Código fuente completo | ✅ Listo | El repositorio |
| Evidencia de los experimentos | ✅ Listo | `resources/e1/`, `resources/e2/` |
| Artefactos de especificación | ✅ Listo | `docs/openspec/`, `docs/superpowers/` |
| Licencias declaradas | ✅ Listo | `LICENSE` (MIT), `LICENSE-DOCS` (CC BY-SA 4.0) |
| CV de los cinco jurados | ⬜ Pendiente | Los aportan las personas propuestas |

El código se entrega **como repositorio**, no como una copia comprimida de su estado final. La razón está en el capítulo 18: el argumento sobre trazabilidad se apoya en el historial, y un archivo comprimido lo pierde.

## Forma del informe

La Primera Parte del Anexo III exige tres cosas y solo tres. Verificadas sobre el PDF construido:

| Exigencia | Estado |
|:-------------------------------|:---------------------------------------------|
| Hojas A4 | ✅ Las 104 páginas, 595 × 842 pt |
| Hojas numeradas | ✅ Preliminares en romanos, cuerpo en arábigos |
| Modelo de portada del Anexo III | ✅ Departamento, carrera, título, autor, dirección y fecha, centrados |

Sobre la carrera de la portada: **el modelo del Anexo III dice «Tecnicatura Universitaria en Programación Informática»**, que es un error de copiado en la resolución —la RCDCyT 228/17 es el reglamento del Seminario Final de la **Licenciatura en Informática**, según su propio título y todas sus notas modelo—. La portada lleva la carrera real.

El Anexo III no prescribe tipografía, cuerpo ni interlineado. Esas decisiones son nuestras y están documentadas en `ESTILO.md` y en la plantilla.

## Marcadores a completar antes de enviar

Tres datos faltan, y ninguno depende de la escritura. Están entre «comillas angulares» para que sean imposibles de pasar por alto.

| Marcador | Dónde | Depende de |
|:--------------|:----------------------------------------|:-------------------------------|
| «Director» | `metadata.yaml`, ambas notas | Respuesta de Dirección de Carrera |
| «Jurado 1-5» | Nota del Anexo IV | Tres titulares y dos suplentes, con su CV |
| «día», «mes», «año» | `metadata.yaml`, ambas notas | Fecha de envío y fecha tentativa de defensa |

Para verificar que no quedó ninguno sin completar:

```bash
grep -o '«[^»]*»' resources/tesina/metadata.yaml resources/tesina/notas/*.md
```

## Antes de enviar

1. Completar los tres marcadores.
2. Reconstruir ambos PDF: `./build.sh` y `notas/build.sh`.
3. Comprobar que no queden marcadores, con el comando de arriba.
4. Confirmar que el PDF no fue modificado por un visor —ver la advertencia de `README.md`—.
5. Reunir los cinco CV.
6. Obtener las firmas del Director y del Codirector en ambas notas.

## Después de la defensa

El Artículo 42 prevé que el jurado pueda pedir correcciones, con un plazo de 60 días para rehacer el informe una única vez. Conviene **no borrar el entorno de construcción** hasta que el acta esté firmada: rehacer el documento es reconstruirlo, no reescribirlo, siempre que la plantilla y las fuentes sigan disponibles.
