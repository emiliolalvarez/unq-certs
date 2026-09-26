// Plantilla del informe final del Seminario Final — RCDCyT 228/17, Anexo III.
//
// Primera Parte (Forma) del Anexo III exige únicamente:
//   1. Hojas A4, numeradas.
//   2. Encuadernado o anillado, si se pide explícitamente.
//   3. El modelo de portada que se reproduce más abajo.
//
// No prescribe tipografía, cuerpo ni interlineado: esas decisiones son nuestras
// y están documentadas en ESTILO.md.
//
// Las fuentes elegidas (Libertinus Serif, DejaVu Sans Mono) vienen embebidas en
// typst, de modo que la compilación no depende de fuentes instaladas.

#let horizontalrule = line(start: (25%, 0%), end: (75%, 0%))

#show terms.item: it => block(breakable: false)[
  #text(weight: "bold")[#it.term]
  #block(inset: (left: 1.5em, top: -0.4em))[#it.description]
]

$if(highlighting-definitions)$
$highlighting-definitions$
$endif$

// ─────────────────────────────── Página ───────────────────────────────

#set page(
  paper: "a4",
  margin: (x: 2.5cm, y: 2.5cm),
  numbering: none,
)
#set text(
  font: "Libertinus Serif",
  size: 11pt,
  lang: "es",
  region: "ar",
  hyphenate: true,
)
#set par(justify: true, leading: 0.72em, spacing: 1.1em, first-line-indent: 0pt)
#set heading(numbering: "1.1")
#show raw: set text(font: "DejaVu Sans Mono", size: 9pt)
#show raw.where(block: true): it => block(
  width: 100%,
  fill: luma(248),
  stroke: (left: 2pt + luma(200)),
  inset: (x: 10pt, y: 8pt),
  radius: 2pt,
  it,
)
#show link: set text(fill: rgb("#1a4a7a"))
#set table(inset: 6pt, stroke: 0.4pt + luma(160))
#show table: set text(size: 9.5pt)
// pandoc emite `align: auto` para las celdas, y `auto` hereda del contexto, que
// es el `align(center)` con el que envuelve la tabla. Sin esto, todo el texto de
// todas las tablas queda centrado.
#show table: set align(left)
#show table: set par(justify: false)
#show table.cell.where(y: 0): set text(weight: "bold")

// El divisor es un título de nivel 1 sin numerar, para que aparezca en el
// índice; un indicador de estado le avisa a la regla de estilo de arriba que
// ese título se maqueta como portadilla de parte y no como capítulo.
#let es-parte = state("es-parte", false)

// Títulos de nivel 1: portadilla de parte si viene de `parte()`, título de
// capítulo en cualquier otro caso. Ambos empiezan página nueva.
#show heading.where(level: 1): it => context {
  pagebreak(weak: true)
  if es-parte.get() {
    v(1fr)
    align(center)[
      #line(length: 45%, stroke: 0.6pt)
      #v(1em)
      #text(size: 22pt, weight: "bold")[#it.body]
      #v(1em)
      #line(length: 45%, stroke: 0.6pt)
    ]
    v(1.6fr)
    pagebreak(weak: true)
  } else {
    block(above: 0em, below: 1.4em)[
      #set text(size: 19pt, weight: "bold")
      #it
    ]
  }
}
#show heading.where(level: 2): set block(above: 1.8em, below: 0.9em)
#show heading.where(level: 3): set block(above: 1.4em, below: 0.7em)

// Los pies de figura van abajo; los de tabla, arriba.
#show figure.where(kind: image): set figure.caption(position: bottom)
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.caption: set text(size: 9.5pt)

// ────────────────────────── Divisor de parte ──────────────────────────
//
// Se invoca desde el markdown con un bloque crudo:
//   ```{=typst}
//   #parte("I", "Marco teórico-conceptual")
//   ```

#let parte(numero, titulo) = {
  es-parte.update(true)
  heading(
    level: 1,
    numbering: none,
    outlined: true,
    bookmarked: true,
  )[#if numero != "" [PARTE #numero — ] #titulo]
  es-parte.update(false)
}

// ─────────────────────────────── Portada ──────────────────────────────
//
// Reproduce literalmente el modelo del Anexo III, centrado en la hoja.

#align(center)[
  #v(2.5cm)
  #text(size: 13pt)[$departamento$]
  #v(0.4em)
  #text(size: 13pt)[$carrera$]

  #v(3.2cm)
  #text(size: 20pt, weight: "bold")[$title$]
$if(subtitle)$
  #v(0.9em)
  #text(size: 13pt, style: "italic")[$subtitle$]
$endif$

  #v(3.2cm)
  #text(size: 13pt)[$autor$]

  #v(1.6cm)
  #text(size: 12pt)[Director: $director$]
$if(codirector)$
  #v(0.3em)
  #text(size: 12pt)[Codirector: $codirector$]
$endif$

  #v(1fr)
  #text(size: 12pt)[$date$]
  #v(1.5cm)
]

// ─────────────── Preliminares: numeración romana ───────────────

#pagebreak()
#set page(numbering: "i")
#counter(page).update(1)

$for(include-before)$
$include-before$
$endfor$

#outline(title: [Índice de contenido], depth: $if(toc-depth)$$toc-depth$$else$2$endif$)

#pagebreak()
#outline(title: [Índice de figuras], target: figure.where(kind: image))

#pagebreak()
#outline(title: [Índice de tablas], target: figure.where(kind: table))

// ─────────────── Cuerpo: numeración arábiga desde 1 ───────────────

#pagebreak()
#set page(numbering: "1")
#counter(page).update(1)

$body$

$if(bibliography)$
#pagebreak()
#set bibliography(style: "$if(bibliographystyle)$$bibliographystyle$$else$ieee$endif$", title: [Referencias bibliográficas])
#bibliography(($for(bibliography)$"$bibliography$"$sep$,$endfor$)$if(full-bibliography)$, full: true$endif$)
$endif$

$for(include-after)$
$include-after$
$endfor$
