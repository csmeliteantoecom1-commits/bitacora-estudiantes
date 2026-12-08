# Bitácora de estudiantes · Mentoría

Repositorio **privado** que centraliza todo el proceso de cada estudiante de la mentoría:
pagos de cuotas, entregables, asistencia a clases, sesiones 1 a 1 y notas de los CSM.
La idea es que cualquier persona (o sesión de Claude) con acceso al repositorio pueda
responder en segundos: *¿cómo va este estudiante y qué ha pasado con él?*

> ⚠️ Contiene datos personales y de pagos. No cambiar la visibilidad a público ni
> compartir el repositorio fuera del equipo.

## Estructura

```
.
├── README.md                 ← este archivo: convenciones y cómo actualizar
├── CLAUDE.md                 ← instrucciones para sesiones de Claude que consulten o actualicen
├── INDICE.md                 ← tabla maestra: un renglón por estudiante
├── catalogos/
│   ├── entregables.md        ← lista oficial de entregables y criterio de aprobación
│   ├── csm.md                ← equipo CSM y estudiantes asignados
│   └── fuentes.md            ← de dónde sale cada dato (Airtable, Sheets, Fathom, Skool, Dropbox)
├── plantillas/
│   └── estudiante/           ← copiar esta carpeta para dar de alta a un estudiante
│       ├── README.md         ← ficha: datos, estado actual y resumen
│       ├── pagos.md          ← plan de pagos y cuotas
│       ├── entregables.md    ← estado de cada entregable
│       ├── asistencia.md     ← clases en vivo, subgrupos y reuniones
│       └── bitacora.md       ← historial cronológico (1a1, DMs, llamadas, notas CSM)

    └── <apellido-nombre>/    ← una carpeta por estudiante, misma forma que la plantilla
```

## Convenciones

- **Nombre de carpeta:** nombre completo como está en Airtable, en minúsculas, sin tildes ni ñ, con guiones.
  Ej.: `juan-perez`, `maria-jose-munoz`. Si hay homónimos, se agrega sufijo: `juan-perez-2`.
- **Fechas:** siempre `AAAA-MM-DD`.
- **Montos:** número + moneda, ej. `350 USD`, `1.200.000 COP`.
- **Estados del estudiante:** `activo` · `pausado` · `en riesgo` · `offboarding` · `finalizado` · `retirado`.
- **Estados de entregable:** `pendiente` · `enviado` · `en revisión` · `aprobado` · `rechazado` · `vencido`.
- **Estados de cuota:** `pagada` · `pendiente` · `vencida` · `acuerdo de pago` · `anulada`.
- **Bitácora:** se agrega arriba (lo más reciente primero). Nunca se borra una entrada:
  si algo estaba mal, se agrega una nueva entrada que lo corrige.
- **Fuente siempre citada:** cada dato importante lleva de dónde salió
  (`Airtable`, `Sheet 1a1`, `Fathom <link>`, `Skool`, `Dropbox`, `WhatsApp`, `manual`).

## Cómo dar de alta a un estudiante

1. Copiar `plantillas/estudiante/` a `estudiantes/<nombre-apellido>/`.
2. Llenar la ficha (`README.md`) con los datos básicos y el CSM asignado.
3. Agregar el renglón en `INDICE.md`.
4. Commit: `alta: <nombre-apellido>`.

## Cómo actualizar

| Qué pasó | Dónde se anota |
|---|---|
| Pagó o se le venció una cuota | `pagos.md` + resumen en la ficha |
| Envió / se aprobó un entregable | `entregables.md` |
| Asistió o faltó a una clase o subgrupo | `asistencia.md` |
| Sesión 1a1, DM, llamada, nota del CSM | `bitacora.md` (entrada nueva arriba) |
| Cambió su estado general | ficha `README.md` + `INDICE.md` |

Mensajes de commit sugeridos: `pago: perez-juan cuota 3`, `entregable: perez-juan E05 aprobado`,
`1a1: perez-juan 2026-12-08`, `estado: perez-juan en riesgo`.

## Consultas rápidas

- *¿Quién debe cuotas?* → buscar `vencida` en `estudiantes/*/pagos.md`.
- *¿Quién está en riesgo?* → columna Estado en `INDICE.md`.
- *¿Qué pasó con X?* → `estudiantes/<x>/README.md` (resumen) y `bitacora.md` (detalle).

## Actualización automática (cada 12 horas)

Una tarea programada lee Airtable (Estudiantes, 💳 Cuotas y ☎️ Llamadas CSM/Onboarding),
ejecuta `scripts/construir.py` y hace commit aquí. Regenera `README.md`, `entregables.md`,
`pagos.md`, `asistencia.md` de cada estudiante y el `INDICE.md`. En `bitacora.md` solo
**agrega** llamadas nuevas (marcadas `<!-- auto:... -->`) y conserva todo lo escrito a mano.
Por eso las notas manuales van siempre en `bitacora.md`. También actualiza el panel visual.
