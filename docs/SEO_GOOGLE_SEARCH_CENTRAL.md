# SEO 360 — criterio de Google Search Central

**Versión 1 · 2026-12-21.** Alcance: sitio estático Burdeo Renovaciones, dominio canónico https://burdeorenovaciones.cl/. Este documento convierte las recomendaciones oficiales en controles reproducibles, complementa la [bitácora](SEO_360_AVANCE.md) y la [auditoría GEO](GEO_AUDITORIA_E7.md). No sustituye las guías, no constituye certificación de Google y no garantiza indexación, posiciones ni ventas.

## Línea base comprobada

Revisión del commit main `b242d7d81ae5c705f14b486d25fb61f237bea085` y contraste de descubrimiento con el HEAD del PR #55 `8e0a1266995e6fa1bd2313e688b2e59b33182024`. Se leyeron los 23 HTML del sitemap desde cada commit. Resultados estáticos:

- Sitemap: 23 URL HTTPS, únicas, del dominio sin www. robots.txt permite el rastreo de forma general y referencia el sitemap. No se modifica la política de rastreadores.
- 23/23 canonical coincidentes con el sitemap; 23 títulos y 23 descripciones diferentes; no se detectaron directivas meta noindex/none en el conjunto.
- Descubrimiento desde la portada por enlaces HTML con destino canónico exacto: 23/23, incluyendo la portada; 14 destinos a un enlace y 8 a dos enlaces. Mismo resultado en el HEAD del PR #55.
- Hay 16 referencias HTML a variantes locales distintas de la canonical: 10 a /cocinas/, 3 a /index.html, 2 a /quinchos/ y 1 a /banos/. Estas rutas corresponden al mismo archivo en el árbol observado, pero no se certificó su respuesta HTTP. Se conservarán URLs, canonical y sitemap; consolidar los href con las canonical vigentes en una intervención posterior compatible con PR #55.
- El sitemap incluye priority (Google no usa ese valor). Revisar lastmod contra modificaciones sustantivas y no alterar fechas mecánicamente.
- No se han comprobado respuestas HTTP, cabeceras X-Robots-Tag, canonical elegidas por Google, indexación individual, rendimiento real, estadísticas privadas de Search Console ni resultados enriquecidos. No publicar exportaciones de clientes o de Search Console en el repositorio público.

## Matriz de controles

Los identificadores son de Burdeo. La prioridad orienta el siguiente corte, no representa una puntuación de Google.

| Control | Etapa | Prioridad | Criterio de aceptación | Evidencia y estado |
|---|---|---|---|---|
| GSC-01: acceso técnico | E1 | P0 | URLs canónicas responden 200, permiten Googlebot, contienen contenido visible indexable; sin bloqueo en robots, meta o cabeceras | Preflight local cubre canonical, meta, archivos y referencia al sitemap. Validar respuestas y renderizado de producción por URL; pendiente. [1][2] |
| GSC-02: canonical/sitemap | E1 | P1 | Un inventario de URLs preferidas; sitemap, canonical y href coherentes, sin redirecciones en el sitemap; lastmod fiel | 23/23 canonical/sitemap; 16 enlaces a variantes pendientes. No renombrar URLs ni cambiar DNS sin evidencia. Comprobar destino final de variantes HTTP/www. [3][4] |
| GSC-03: descubrimiento | E4 | P1 | Todas las páginas del sitemap son alcanzables desde inicio por enlaces HTML a sus URL canónicas; revisar texto de enlace y navegación móvil | Nueva regresión automática `scripts/test_google_discovery.py`: fixtures y 23/23 en ambas bases inspeccionadas. CI del nuevo PR pendiente. [5] |
| GSC-04: búsqueda y snippets | E5 | P1 | Título, descripción y encabezado reflejan servicio/proyecto y comuna cuando corresponda; sin duplicados ni saturación semántica | 23 títulos y 23 descripciones distintos. Revisar calidad editorial, consultas reales y CTR antes de cambiar texto. Google puede generar otro título o fragmento. [6][7] |
| GSC-05: experiencia visual | E3/E8 | P1 | Medir móvil y escritorio, LCP ≤ 2,5 s, INP ≤ 200 ms y CLS ≤ 0,1 como objetivos de campo en p75 cuando haya datos | Pesos de imágenes y regresión Chrome ya contemplados en CI; medir Lighthouse/PSI antes/después, separar TBT de INP. Sin datos de campo no se declara aprobado CWV. [8][9] |
| GSC-06: imágenes | E3/E5 | P1 | Fotos relevantes, src válido y alt contextual; srcset/sizes cuando sea útil; originales a demanda y revisión visual | El preflight y los smoke tests existentes cubren recursos y galerías; revisar contexto descriptivo y resultados de búsqueda de imágenes. No duplicar imágenes ni crear sitemap adicional sin necesidad comprobada. [10] |
| GSC-07: contenido | E5/E7 | P1 | Cada servicio responde dudas concretas; casos auténticos explican situación, restricciones, solución y evidencia propia | Priorizar cocinas, baños, quinchos, clósets y proyectos reales. Marco/equipo validan hechos, autorización de imágenes y cobertura; sin promesas, reseñas inventadas, precios o plazos no confirmados. [11][12] |
| GSC-08: entidad y SEO local | E6/E7 | P1 | Identidad oficial coherente en web y Perfil de Empresa; áreas atendidas, contacto y perfil actualizados; JSON-LD veraz, visible y elegible cuando corresponda | Referenciar auditoría GEO. Validar datos con negocio, Rich Results Test y Search Console. No inventar dirección física ni reseñas; no confundir schema válido con resultado enriquecido. [13][14][15] |
| GSC-09: medición | E2/E8 | P1 | Medir clic, impresión, CTR y posición por consulta/página, país, dispositivo y periodos comparables; medir contacto con datos autorizados | Exportaciones privadas y configuración GA4 efectiva pendientes de acceso. Clic en WhatsApp = intención, no cotización recibida. [16][17] |
| GSC-10: búsqueda generativa y calidad | E7 | P2 | Seguir los mismos fundamentos técnicos y contenido experto, medir citas de forma independiente y no manipular resultados | Mantener protocolo GEO; no añadir páginas por cada variación de frase/comuna ni archivos especiales como condición de posicionamiento. No cambiar reglas de entrenamiento. [12][18] |

## Protocolo de Search Console (prioridad inmediata)

1. En la propiedad autorizada del dominio, comprobar el sitemap enviado, su última lectura y URLs descubiertas. Registrar fecha del informe y filtro empleado. No comparar totales de distintas propiedades, filtros o fechas.
2. Conciliar las 23 URL del sitemap con el informe de indexación y la inspección individual. Campos: URL canónica declarada, canonical elegida por Google, estado, motivo, último rastreo, sitemap, prueba publicada, acción y resultado posterior. Conservar el detalle fuera del repositorio público.
3. Separar URLs intencionalmente duplicadas/redirigidas de URLs comerciales que debieran estar indexadas. Las variantes HTTP/www que redirigen a https://burdeorenovaciones.cl/ no deben incorporarse al sitemap ni solicitarse para indexación; comprobar antes su cadena y destino final, sin bucles.
4. Priorizar portada, remodelaciones, cocinas, baños, quinchos, muebles a medida y cotización. Si la URL canónica está excluida, diagnosticar el motivo concreto (p. ej. descubierta sin indexar, rastreada sin indexar, duplicada, bloqueo, error HTTP). No tratar todas las exclusiones como el mismo defecto.
5. Solicitar indexación de URLs canónicas importantes solo tras una corrección real o una publicación nueva y cuando exista autorización de la cuenta. Monitorear después; repetir solicitudes no garantiza ni acelera necesariamente el resultado.
6. Panel mensual: indexadas entre las 23 canónicas de este inventario, desconocidas por separado, exclusiones por causa, clics e impresiones web, CTR y posición media por consulta/página; imagen como tipo de búsqueda separado. Comparar periodos equivalentes de 28 días cuando haya datos suficientes. No interpretar una reducción de CTR o un ranking aislado sin contexto.

## Criterio de avance y release

- Antes de modificar: registrar fuente oficial, commit base, evidencia, hipótesis y criterio específico. Usar `docs/SEO_360_AVANCE.md` para seguimiento de cortes.
- Antes de fusionar: ejecutar los controles de `.github/workflows/seo-regression.yml` y revisar CI para el SHA exacto; no relajar pruebas ante fallos. Revisar el diff, la coherencia de URLs y la privacidad. Si cambia la interfaz, ejecutar navegador móvil/escritorio y comprobar visualmente los controles afectados, sin enviar mensajes reales.
- Después de fusionar únicamente cuando esté autorizado: verificar GitHub Pages, HTTP y recursos públicos, navegabilidad y la integridad de la cotización; verificar GSC cuando los datos estén disponibles. No declarar cierre integral a partir de un resultado estático.
- Nuevo control: `python -m unittest discover -s scripts -p 'test_google_discovery.py'`. Descubre enlaces estáticos a URL exacta (admite anclas, primer base href; excluye nofollow, URL con query, alias y JS-only). No simula Googlebot ni mide disponibilidad, renderizado o indexación. Los fixtures verifican rutas de enlace y escenarios de orfandad.
- No usar recuentos arbitrarios de palabras/caracteres como requisitos de Google, meta keywords, fechas artificiales, enlaces comprados ni páginas duplicadas por comuna. Primero utilidad y evidencia real.
- Actualizar esta guía si cambian las recomendaciones oficiales o el inventario; mantener fecha y fuente en la bitácora. No exponer datos privados ni modificar permisos de main, rastreadores, analítica o despliegues sin autorización aplicable.

## Fuentes oficiales consultadas

[1] [Guía inicial de SEO](https://developers.google.com/search/docs/fundamentals/seo-starter-guide?hl=es).
[2] [Requisitos técnicos](https://developers.google.com/search/docs/essentials/technical?hl=es).
[3] [Canonicalización](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls?hl=es).
[4] [Creación y envío de sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap?hl=es).
[5] [Enlaces rastreables](https://developers.google.com/search/docs/crawling-indexing/links-crawlable?hl=es).
[6] [Títulos en resultados](https://developers.google.com/search/docs/appearance/title-link?hl=es).
[7] [Fragmentos y descripciones](https://developers.google.com/search/docs/appearance/snippet?hl=es).
[8] [Core Web Vitals en búsqueda](https://developers.google.com/search/docs/appearance/core-web-vitals?hl=es).
[9] [Web Vitals: medición de campo y laboratorio](https://web.dev/articles/vitals?hl=es-419).
[10] [SEO de imágenes](https://developers.google.com/search/docs/appearance/google-images?hl=es).
[11] [Contenido útil y fiable](https://developers.google.com/search/docs/fundamentals/creating-helpful-content?hl=es).
[12] [Políticas de spam](https://developers.google.com/search/docs/essentials/spam-policies?hl=es).
[13] [LocalBusiness](https://developers.google.com/search/docs/appearance/structured-data/local-business?hl=es).
[14] [Políticas de datos estructurados](https://developers.google.com/search/docs/appearance/structured-data/sd-policies?hl=es).
[15] [Posicionamiento local y Perfil de Empresa](https://support.google.com/business/answer/7091?hl=es).
[16] [Indexación de páginas](https://support.google.com/webmasters/answer/7440203?hl=es).
[17] [Rendimiento](https://support.google.com/webmasters/answer/7576553?hl=es) e [inspección de URL](https://support.google.com/webmasters/answer/9012289?hl=es).
[18] [Optimización para búsqueda generativa de Google](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide?hl=es).
