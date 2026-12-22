#!/usr/bin/env python3
"""Construye la bitácora y el data.json del panel a partir de las exportaciones de Airtable.

Uso: python3 -I scripts/construir.py <carpeta_crudos> <carpeta_repo> <salida_data.json>
La carpeta de crudos tiene estudiantes.json, cuotas.json y llamadas.json, tal como los
devuelve la herramienta list_records_for_table de Airtable (base 🚚 Sistema Antoecom).
"""
import json, os, re, sys, unicodedata, datetime as dt

CRUDOS, REPO, SALIDA = sys.argv[1], sys.argv[2], sys.argv[3]
HOY = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)).date()  # hora de Bogotá

def carga(n):
    d = json.load(open(os.path.join(CRUDOS, n + '.json')))
    return d['records'] if isinstance(d, dict) else d

def val(r, f):
    x = r['cellValuesByFieldId'].get(f)
    if isinstance(x, dict):
        if 'name' in x: return x['name']
        if 'valuesByLinkedRecordId' in x:
            vs = [v for l in x['valuesByLinkedRecordId'].values() for v in l]
            vs = [v['name'] if isinstance(v, dict) else v for v in vs]
            return vs[0] if vs else None
        if 'state' in x: return x.get('value')
    if isinstance(x, list) and x and isinstance(x[0], dict) and 'name' in x[0]:
        return x[0]['name']
    return x

def fecha(x):
    return x[:10] if isinstance(x, str) and re.match(r'\d{4}-\d\d-\d\d', x) else None

def slug(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-') or 'sin-nombre'

ENT = [  # código, nombre, campo estado, campo vencimiento
 (1,'Visión Planner','fldhVxBwY0V16S3xb','fldL2VCXIptYoO65n'),
 (2,'Registro Dropi','fldDyWZQloOSxmsBR','fldyNDE7M3AqmzSou'),
 (3,'Lista de productos ganadores','fldXVwE9Af32qawo3','fldIDSduof2ynswfA'),
 (4,'Crea tu tienda','fld6wwXMNqMM9IyRP','fldOGlcHYDPDEdFze'),
 (5,'Configuración Shopify','fldEYEbELZgNBmFrw','fld6t5PcjS2xMCZNN'),
 (6,'Releasit','fld8aAYsaIw9e4FLu','fldPPnoFMa4GTHmJA'),
 (7,'Product page','fldV2KTXCbDfr8nmU','fldLmi4nSKmBlmiUy'),
 (8,'Creativos','fldvk88exnGxlefC5','fld3d1J22MLVkBVyO'),
 (9,'Examen de logística','fldtpDrXaMWDRGQTO','fld1K4ZxFXauLInVQ'),
 (10,'Contabilidad','fldIGSU9BetwxXESp','fldxtWhIYrriOXB20'),
 (11,'Campaña interacción FB','fldbgC5jelGKrfKfB','flduheeDrRtWCFC43'),
 (12,'Análisis métricas Facebook','fldmOkeTUmWhli4TR','fldgkbWUcWnY5pxRE'),
 (13,'Contingencia Facebook','fldy2TRxyfCjNUmcq','fldGjTigO6LcVGLiv'),
 (14,'Análisis métricas TikTok','fldIWjb4oFIkVQZXx','fld3frWVVO4cRBW8V'),
 (15,'Contingencia TikTok','fldLXBcgKtfXT669Z','fldRiHKLZlUlTlaYC'),
]

def estado_ent(raw, vence):
    r = (raw or '').lower()
    if r == 'ok': return 'aprobado'
    if r.startswith('vencido'): return 'vencido'
    if 'retroalim' in r: return 'por revisar'
    if 'pendiente' in r or 'pte' in r: return 'pendiente'
    if vence and dt.date.fromisoformat(vence) < HOY: return 'vencido'
    return 'próximo'

def estado_cuota(raw):
    r = (raw or '').lower()
    if 'pagada' in r: return 'pagada'
    if 'parcial' in r: return 'vencida parcial'
    if 'vencida' in r: return 'vencida'
    if 'por vencer' in r: return 'por vencer'
    return 'programada'

est, cuo, lla = carga('estudiantes'), carga('cuotas'), carga('llamadas')

cuotas_por_contrato = {}
for c in cuo:
    for l in c['cellValuesByFieldId'].get('fldAMaJnhqfxzjmxI') or []:
        cuotas_por_contrato.setdefault(l['id'], []).append(c)

llam_por_correo, llam_por_est = {}, {}
for l in lla:
    v = l['cellValuesByFieldId']
    for e in v.get('fldASP0aawqJmuo92') or []: llam_por_est.setdefault(e['id'], []).append(l)
    if v.get('fldUcXlb38cZYY2QI'): llam_por_correo.setdefault(v['fldUcXlb38cZYY2QI'].strip().lower(), []).append(l)

def tipo_llamada(t):
    t = t or ''
    if 'Onboarding' in t: return 'onboarding'
    if 'Offboarding' in t.title(): return 'offboarding'
    return '1a1 CSM'

# Carpetas ya existentes por correo: si el nombre cambia en Airtable, se conserva la carpeta.
carpetas_por_correo = {}
base_est = os.path.join(REPO, 'estudiantes') if REPO and REPO != '-' else ''
for carpeta in sorted(os.listdir(base_est)) if os.path.isdir(base_est) else []:
    ficha = os.path.join(base_est, carpeta, 'README.md')
    if not os.path.isfile(ficha): continue
    m = re.search(r'^\| Correo \| (\S+@\S+) \|$', open(ficha).read(), re.M)
    if m: carpetas_por_correo.setdefault(m.group(1).lower(), []).append(carpeta)
slugs_por_registro = [(slug((val(r, 'fldphQkGkNtM0xaBz') or '').strip()), (val(r, 'fld3rvfbQsrTzoQX3') or '').strip().lower()) for r in est]
slugs_actuales = {s for s, _ in slugs_por_registro}

def carpeta_previa(nombre, correo):
    """Carpeta única del mismo correo que ya no corresponde a ningún nombre actual.

    Aplica si el nombre actual todavía no tiene carpeta, o si dos registros con el
    mismo correo quedaron con el mismo nombre (así no se crea una carpeta "-2").
    """
    previas = carpetas_por_correo.get(correo, [])
    s = slug(nombre)
    libres = [c for c in previas if c not in slugs_actuales and c not in usados]
    if slugs_por_registro.count((s, correo)) > 1 and s in previas:
        # Las carpetas "-2" de un nombre vigente ya tienen dueño.
        libres = [c for c in libres if re.sub(r'-\d+$', '', c) not in slugs_actuales]
        return libres[0] if len(libres) == 1 and s not in usados else None
    return libres[0] if len(previas) == 1 and libres and not os.path.isdir(os.path.join(base_est, s)) else None

out, usados = [], set()
for r in est:
    v = r['cellValuesByFieldId']
    nombre = (val(r, 'fldphQkGkNtM0xaBz') or '').strip()
    if not nombre: continue
    correo = (val(r, 'fld3rvfbQsrTzoQX3') or '').strip().lower()
    contrato = (v.get('fldAloSlC8Ke5zRmu') or [{}])[0]
    s = carpeta_previa(nombre, correo)
    if s:
        print(f"Cambio de nombre: {nombre} conserva la carpeta {s}")
    else:
        s = slug(nombre); n = 2
        while s in usados: s = f"{slug(nombre)}-{n}"; n += 1
    usados.add(s)
    ent = []
    for cod, nom, fe, fv in ENT:
        raw = val(r, fe); vence = fecha(val(r, fv))
        ent.append({'c': cod, 'n': nom, 'e': estado_ent(raw, vence), 'v': vence})
    pagos = []
    for c in sorted(cuotas_por_contrato.get(contrato.get('id'), []), key=lambda c: val(c, 'flduhskoMpuzmk1j1') or 0):
        pagos.append({'n': val(c, 'flduhskoMpuzmk1j1'), 't': val(c, 'fldg522sJVi9tw0JT'),
                      'm': val(c, 'fldJXE81FxZF77nxW'), 'mon': val(c, 'fldiR8fc6x0vCbEsd') or '',
                      'v': fecha(val(c, 'fld9u6S7ShlJF1YFB')), 'p': fecha(val(c, 'fldKqGigtKoeLAkkF')),
                      'cob': val(c, 'fldictxtaxu0jRVbK'), 'e': estado_cuota(val(c, 'fldA3rVFVdsLNTj1z')),
                      'nota': val(c, 'fldxcPx5i9PM3emKz') or ''})
    ls = {l['id']: l for l in llam_por_est.get(r['id'], []) + llam_por_correo.get(correo, []) + llam_por_correo.get((contrato.get('name') or '').lower(), [])}
    bit = []
    for l in ls.values():
        f = val(l, 'fldKR77MOQbcq7ErS')
        bit.append({'f': (f or '')[:10], 't': tipo_llamada(val(l, 'fld0O9fvif7MpVQri')), 'q': val(l, 'fldtsIlK2IUXZiHnt') or '',
                    'nota': val(l, 'flds7fpvo17TV4F4A') or '', 'link': val(l, 'fld24Rj6MLNUW3mN5') or '', 'src': 'Airtable · Llamadas CSM'})
    bit.sort(key=lambda b: b['f'], reverse=True)
    ap = sum(e['e'] == 'aprobado' for e in ent)
    venc = sum(e['e'] == 'vencido' for e in ent)
    cv = sum(p['e'].startswith('vencida') for p in pagos)
    est_air = val(r, 'fldgRmwzTb8dNApky') or ''
    if cv or venc >= 3 or 'SIN PAGO' in est_air.upper(): salud = 'riesgo'
    elif venc or any(e['e'] in ('pendiente', 'por revisar') for e in ent): salud = 'atencion'
    else: salud = 'aldia'
    out.append({'id': s, 'n': nombre, 'em': correo, 'tel': val(r, 'fldQ2SuTSxatDrZxz') or '',
                'sk': val(r, 'fldqpNxA09wCMr4yV') or '', 'pais': val(r, 'fldNzUlxOCYWOV9yW') or '',
                'ing': fecha(val(r, 'fldKKS3JEUTjPGYbb')), 'dias': val(r, 'fldA0bAy9jCjFrY57'),
                'fin': fecha(val(r, 'fldTmLwB8uynyTEAv')), 'con': val(r, 'fldUvnL9iKsx7TOUn') or '',
                'csm': (val(r, 'fldLgKGhvvJrtzyDe') or 'Sin asignar').strip().title(),
                'lid': (val(r, 'fldLZqz6URGZi095w') or '').strip().title(),
                'clo': val(r, 'fldB0rHNqqlbaX4Gs') or '', 'est': est_air, 'salud': salud,
                'ap': ap, 'venc': venc, 'cv': cv,
                'as': {'part': val(r, 'fldicB72M1ITCrZme') or 0, 'sal': val(r, 'fldqHSmEiy2OxZTTF') or 0,
                       'act': val(r, 'fldgMnuqWpHgMCwcq') or 0, 'ina': val(r, 'fldiq4gYKWCY0mgVu') or 0},
                'obs': val(r, 'fldgrkmOjo0qTP9r4') or '', 'ent': ent, 'pag': pagos, 'bit': bit})

out.sort(key=lambda s: s['n'].lower())
ahora = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(hours=5)).strftime('%Y-%m-%d %H:%M')
json.dump({'act': ahora, 'est': out}, open(SALIDA, 'w'), ensure_ascii=False, separators=(',', ':'))

# ---------- bitácora en Markdown ----------
if REPO and REPO != '-':
    E = os.path.join(REPO, 'estudiantes')
    os.makedirs(E, exist_ok=True)
    SAL = {'aldia': 'al día', 'atencion': 'atención', 'riesgo': 'en riesgo'}
    for s in out:
        d = os.path.join(E, s['id']); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'README.md'), 'w').write(f"""# {s['n']}

> Archivo generado automáticamente desde Airtable · última actualización {ahora}. Las notas manuales van en [bitacora.md](bitacora.md).

| Campo | Valor |
|---|---|
| Correo | {s['em']} |
| Teléfono | {s['tel']} |
| Usuario Skool | {s['sk']} |
| País | {s['pais']} |
| Fecha de ingreso | {s['ing'] or ''} ({s['dias'] or 0} días) |
| Fin de contrato | {s['fin'] or ''} · {s['con']} |
| Closer | {s['clo']} |
| CSM | {s['csm']} |
| Líder | {s['lid']} |
| Estado Airtable | {s['est']} |

## Estado actual
- **Salud:** {SAL[s['salud']]}
- **Entregables:** {s['ap']}/15 aprobados · {s['venc']} vencidos ([detalle](entregables.md))
- **Pagos:** {s['cv']} cuotas vencidas ([detalle](pagos.md))
- **Asistencia:** participó en {s['as']['part']} clases ([detalle](asistencia.md))
- **Último contacto registrado:** {s['bit'][0]['f'] + ' · ' + s['bit'][0]['t'] if s['bit'] else 'sin registro'}

## Observaciones
{s['obs'] or '_Sin observaciones en Airtable._'}
""")
        filas = '\n'.join(f"| E{e['c']:02d} | {e['n']} | {e['v'] or ''} | {e['e']} |" for e in s['ent'])
        open(os.path.join(d, 'entregables.md'), 'w').write(f"# Entregables · {s['n']}\n\n_Generado desde Airtable · {ahora}_\n\n| Código | Entregable | Vence | Estado |\n|---|---|---|---|\n{filas}\n")
        filas = '\n'.join(f"| {p['n']}/{p['t']} | {p['m']} {p['mon']} | {p['v'] or ''} | {p['p'] or ''} | {p['cob'] or ''} | {p['e']} | {p['nota'].replace(chr(10),' ')} |" for p in s['pag']) or '| | _Sin cuotas registradas en Airtable_ | | | | | |'
        open(os.path.join(d, 'pagos.md'), 'w').write(f"# Pagos · {s['n']}\n\n_Generado desde Airtable (tabla 💳 Cuotas) · {ahora}_\n\n| Cuota | Monto | Vence | Pagada el | Cobrado | Estado | Nota |\n|---|---|---|---|---|---|---|\n{filas}\n")
        a = s['as']
        open(os.path.join(d, 'asistencia.md'), 'w').write(f"# Asistencia · {s['n']}\n\n_Generado desde Airtable (Control de Asistencia Clase) · {ahora}_\n\n| Participó | Salió antes | Clases activas | Clases inactivas |\n|---|---|---|---|\n| {a['part']} | {a['sal']} | {a['act']} | {a['ina']} |\n")
        # bitácora: conserva lo manual y agrega llamadas nuevas
        bp = os.path.join(d, 'bitacora.md')
        prev = open(bp).read() if os.path.exists(bp) else f"# Bitácora · {s['n']}\n\nHistorial cronológico, lo más reciente arriba. Las entradas automáticas llevan su id; las manuales se escriben a mano y nunca se borran.\n\n---\n"
        nuevas = []
        for b in s['bit']:
            clave = f"<!-- auto:{b['f']}:{b['t']}:{b['q']} -->"
            if clave in prev: continue
            nuevas.append(f"{clave}\n### {b['f']} · {b['t']} · {b['q']}\n- **Resumen:** {b['nota'].replace(chr(10),' ') or 'sin notas'}\n- **Fuente:** {b['src']}{' · ' + b['link'] if b['link'] else ''}\n")
        if nuevas:
            cab, _, resto = prev.partition('---\n')
            prev = cab + '---\n\n' + '\n'.join(nuevas) + '\n' + resto.lstrip('\n')
        open(bp, 'w').write(prev)
    SAL2 = {'aldia': 'al día', 'atencion': 'atención', 'riesgo': 'en riesgo'}
    filas = '\n'.join(f"| {s['n']} | [{s['id']}](estudiantes/{s['id']}/) | {s['csm']} | {s['lid']} | {s['ing'] or ''} | {s['est']} | {SAL2[s['salud']]} | {s['cv']} | {s['ap']}/15 | {s['bit'][0]['f'] if s['bit'] else ''} |" for s in out)
    open(os.path.join(REPO, 'INDICE.md'), 'w').write(f"# Índice de estudiantes\n\nGenerado automáticamente cada 12 horas desde Airtable · última actualización {ahora} (hora Bogotá).\n{len(out)} estudiantes activos.\n\n| Estudiante | Carpeta | CSM | Líder | Ingreso | Estado | Salud | Cuotas vencidas | Entregables | Último contacto |\n|---|---|---|---|---|---|---|---|---|---|\n{filas}\n")
print(f"{len(out)} estudiantes · {sum(s['salud']=='riesgo' for s in out)} en riesgo · {ahora}")
