# E7 — Auditoría GEO (búsqueda generativa)

Fecha de línea base: 2026-12-18. Revisión del commit 750ae8fe45b32f13c03908f865d00b22d6f87f4b. Objetivo: facilitar que Burdeo sea descubierto y citado con información correcta, sin garantizar resultados ni ampliar usos de entrenamiento.

## Hallazgos verificables

| Control | Evidencia del repositorio | Estado / criterio |
|---|---|---|
| robots.txt | User-agent: *; Allow: /; sitemap absoluto | OAI-SearchBot, PerplexityBot, Googlebot y Bingbot permitidos por configuración estática. No cambiar política de GPTBot ni de entrenamiento. |
| Sitemap | 23 URL únicas | Revisar todas las URL en CI. No equivale a indexación. |
| HTML | 23/23 canonical coincidente, un H1, sin noindex/nosnippet observado | Regresión de canonical y metarobots; revisar HTTP X-Robots-Tag, respuestas y accesibilidad de servidores/CDN por separado. |
| Identidad | La portada define https://burdeorenovaciones.cl/#business; cinco servicios no referencian ese ID en provider | Añadir el mismo @id a los proveedores existentes y un @id estable #service por página; URL del servicio coincide con canonical. La revisión independiente amplía la consistencia a los cinco itemOffered del catálogo de inicio y al servicio de la página de cotización. Mantener datos reales sin alterar textos comerciales ni cobertura. |
| Contenido | Portada, cinco páginas de servicios, portafolio, blog; FAQs existentes en remodelaciones | Ampliar respuestas útiles y casos con evidencia real, sin inventar precios, testimonios, materiales, resultados ni localidades. |
| Presencia en IA | Sin medición comparable registrada | Medir en cada motor real cuando haya acceso autorizado. No contar resultados de una búsqueda genérica como verificación de respuestas IA. |

## Criterios de aceptación E7

- GEO-01: las 23 URLs públicas resultan permitidas para los cuatro bots en el robots.txt y no tienen metaetiquetas que impidan indexación/extractos; comprobación estática repetible. Verificar acceso HTTP y restricciones de CDN/headers en producción antes de cerrar.
- GEO-02: identidad de negocio canónica compartida; cinco servicios comerciales y la cotización con URL e ID estables, provider enlazado y datos públicos consistentes; el catálogo de inicio referencia los mismos IDs y nombres de los cinco servicios. JSON-LD parseable y sin afirmaciones nuevas; no implica elegibilidad para resultados enriquecidos.
- GEO-03: contenido de servicios con preguntas reales, zonas comprobadas, ejemplos propios y enlaces con intención clara. Revisar derechos, relevancia y navegación.
- GEO-04: línea base de visibilidad por motor, citas y enlaces; repetir bajo condiciones comparables y separar mención/cita/recomendación. Resultados no garantizados.
- GEO-05: medición de fuentes de referencia a través de GA4 si existe configuración autorizada y conforme a privacidad; no enviar datos de cotización, no inferir conversiones reales de intenciones.
- GEO-06: revisión independiente y validación en producción posterior a autorización explícita.

## Protocolo replicable de observación

Motor: ChatGPT Search, Gemini, Perplexity (y Google AI Overviews/AI Mode cuando esté disponible). Registrar fecha, mercado, idioma, versión o modo, si estaba conectada una cuenta, consulta literal, presencia de Burdeo, URL citada y uso correcto de hechos. Usar sesiones sin historial comercial en lo posible; no confundir resultados personalizados con medición universal. Registrar "no evaluado" si no hay acceso; no inventar resultados. Repetir consultas, al menos en dos momentos, y distinguir consultas de marca de no marca.

Consultas iniciales (no marca):
1. ¿Qué empresas fabrican cocinas a medida en Puerto Montt?
2. ¿Quién remodela baños en Puerto Montt?
3. ¿Dónde cotizar muebles a medida en Puerto Varas?
4. ¿Qué empresas construyen quinchos en Puerto Montt?
5. ¿Qué proveedores realizan remodelaciones interiores en Los Lagos?
6. ¿Cómo elegir una empresa para diseñar una cocina con isla en Puerto Varas?

Control de marca: ¿Qué servicios ofrece Burdeo Renovaciones y en qué comunas trabaja? Comparar con las páginas oficiales y evitar tomar una respuesta generada como evidencia de información empresarial nueva.

Métricas: citas con URL propia / consultas evaluadas por motor; menciones correctas / consultas evaluadas; hecho incorrecto o enlace roto; tráfico de referencia si disponible. No convertir porcentajes en promesas de ventas. La primera línea base de respuestas está pendiente.

## Fuentes oficiales revisadas

- OpenAI, rastreadores: https://developers.openai.com/api/docs/bots
- OpenAI, búsqueda: https://help.openai.com/en/articles/9237897-searching-the-web-with-chatgpt
- Perplexity, rastreadores: https://docs.perplexity.ai/docs/resources/perplexity-crawlers
- Google, optimización para búsqueda generativa: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide

El SEO técnico/editorial sigue siendo fundamental. No añadir llms.txt como requisito de posicionamiento ni cambiar reglas de entrenamiento, contratar servicios ni publicar contenido sin la autorización aplicable. No afirmar acceso efectivo de un crawler basándose en un agente de usuario simulado. No se alteran robots ni sitemap en esta intervención.

## Revisión independiente PR52

- Se detectaron cinco identificadores omitidos en el catálogo de inicio y el servicio de cotización sin ID ni proveedor enlazado. Dos métodos adicionales de regresión reprodujeron seis fallos y después aprobaron: 6/6 GEO sobre 23 HTML reales, incluyendo Bingbot en los fixtures de metarobots. Se mantienen nombres de las páginas de servicio y sus datos públicos.
- Se comprobó que el HTML de las siete páginas modificadas respecto de main coincide exactamente fuera de JSON-LD, incluido el código JavaScript de cotización. No se modifica robots.txt ni sitemap. La validación automatizada integral y la comprobación de producción siguen siendo necesarias.
- Referencia adicional: W3C JSON-LD 1.1, identificadores de nodo: https://www.w3.org/TR/json-ld11/#node-identifiers.
