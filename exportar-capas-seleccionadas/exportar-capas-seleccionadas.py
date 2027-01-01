#!/usr/bin/env python3
"""Exportar capas seleccionadas como PNG: plugin para GIMP 3.

Exporta las capas seleccionadas en el panel Capas a un solo PNG o a un PNG por
capa, con transparencia. Trabaja sobre un duplicado: la imagen no se modifica.
"""
import json
import os
import re
import sys
import unicodedata

import gi
gi.require_version('Gimp', '3.0')
from gi.repository import Gimp
from gi.repository import Gio
from gi.repository import GLib
from gi.repository import GObject

EXPORTAR = 'python-fu-exportar-capas-seleccionadas'
REPETIR = 'python-fu-repetir-exportacion-de-capas'
# Datos de la última exportación; viven en la imagen mientras esté abierta.
PARASITO = 'exportar-capas-seleccionadas'
RESERVADOS = re.compile(r'^(con|prn|aux|nul|com\d|lpt\d)$', re.I)


class Aviso(Exception):
    """Problema que se le explica al usuario."""


class Cancelado(Exception):
    pass


# ---------------------------------------------------------------- utilidades

def en_orden(capas):
    """Recorre el árbol de capas de arriba hacia abajo."""
    for capa in capas:
        yield capa
        if capa.is_group():
            yield from en_orden(capa.get_children())


def ancestros(capa):
    padre = capa.get_parent()
    while padre is not None:
        yield padre
        padre = padre.get_parent()


def comprobar(resultado, accion):
    if not resultado:
        raise RuntimeError('GIMP no pudo %s.' % accion)
    return resultado


def sin_png(nombre):
    return re.sub(r'\.png$', '', nombre.strip(), flags=re.I)


def snake_case(nombre):
    texto = unicodedata.normalize('NFKD', sin_png(nombre))
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r'[^a-z0-9]+', '_', texto.lower()).strip('_') or 'capa'
    return texto + '_' if RESERVADOS.match(texto) else texto


def nombre_valido(nombre):
    """Respeta lo que escribió el usuario, salvo lo que Windows no admite."""
    texto = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', sin_png(nombre)).strip(' .')
    return texto + '_' if RESERVADOS.match(texto) else texto


def elegir_capas(image, ids, ocultas):
    """Capas por exportar, de arriba hacia abajo, y cuántas ocultas se omiten.

    Si un grupo está seleccionado, sus capas internas ya van con él.
    """
    elegidas = [c for c in en_orden(image.get_layers()) if c.get_id() in ids
                and not any(a.get_id() in ids for a in ancestros(c))]
    capas = [c for c in elegidas if ocultas or c.get_visible()]
    if not elegidas:
        raise Aviso('Selecciona al menos una capa en el panel Capas.')
    if not capas:
        raise Aviso('Las capas seleccionadas están ocultas. Muéstralas o '
                    'activa «Incluir capas ocultas».')
    return capas, len(elegidas) - len(capas)


def nombre_sugerido(image, capas):
    if len(capas) == 1:
        return snake_case(capas[0].get_name())
    archivo = image.get_file()
    if archivo is None:
        return 'capas'
    return snake_case(os.path.splitext(archivo.get_basename())[0])


def planear(capas, op):
    """Lista de (capas, ruta): un elemento por cada PNG que se escribirá."""
    if not op['carpeta'] or not os.path.isdir(op['carpeta']):
        raise Aviso('Elige una carpeta de destino que exista.')
    if not op['separadas']:
        nombre = nombre_valido(op['nombre'])
        if not nombre:
            raise Aviso('Escribe un nombre para el PNG.')
        return [(capas, os.path.join(op['carpeta'], nombre + '.png'))]
    plan, usados = [], set()
    for capa in capas:
        base = nombre = snake_case(capa.get_name())
        n = 2
        while nombre in usados:
            nombre = '%s_%d' % (base, n)
            n += 1
        usados.add(nombre)
        plan.append(([capa], os.path.join(op['carpeta'], nombre + '.png')))
    return plan


# --------------------------------------------------------------- exportación

def imagen_con(copia, ojos, visibles, op):
    """Imagen nueva de una capa con lo que se ve de `visibles`, o None."""
    mostrar = {c.get_id() for c in visibles}
    for c in visibles:
        mostrar.update(a.get_id() for a in ancestros(c))
    dentro = {d.get_id() for c in visibles if c.is_group()
              for d in en_orden(c.get_children())}
    for c, ojo in ojos:   # dentro de un grupo exportado, cada capa como estaba
        c.set_visible(ojo if c.get_id() in dentro else c.get_id() in mostrar)

    tipo = copia.get_base_type()
    if tipo == Gimp.ImageBaseType.INDEXED:
        tipo = Gimp.ImageBaseType.RGB
    salida = Gimp.Image.new_with_precision(
        copia.get_width(), copia.get_height(), tipo, copia.get_precision())
    try:
        salida.undo_disable()
        perfil = copia.get_color_profile()
        if perfil is not None:
            salida.set_color_profile(perfil)
        capa = comprobar(Gimp.Layer.new_from_visible(copia, salida, 'png'),
                         'componer las capas')
        comprobar(salida.insert_layer(capa, None, 0), 'componer las capas')

        if op['recortar']:
            salida.select_item(Gimp.ChannelOps.REPLACE, capa)
            _, hay, x1, y1, x2, y2 = Gimp.Selection.bounds(salida)
            Gimp.Selection.none(salida)
            if not hay:
                salida.delete()
                return None
            salida.crop(x2 - x1, y2 - y1, x1, y1)

        if abs(op['escala'] - 100) > 0.001:
            comprobar(salida.scale(
                max(1, round(salida.get_width() * op['escala'] / 100)),
                max(1, round(salida.get_height() * op['escala'] / 100))),
                'cambiar el tamaño')
    except Exception:
        if salida.is_valid():
            salida.delete()
        raise
    return salida


def guardar_png(salida, ruta):
    proc = Gimp.get_pdb().lookup_procedure('file-png-export')
    cfg = proc.create_config()
    valores = {
        'run-mode': Gimp.RunMode.NONINTERACTIVE,
        'image': salida,
        'file': Gio.File.new_for_path(ruta),
        'compression': 9,
        'interlaced': False,
        'bkgd': False,
        'offs': False,
        'time': False,
        'include-color-profile': salida.get_color_profile() is not None,
        'include-thumbnail': False,
    }
    for clave, valor in valores.items():
        if cfg.find_property(clave) is not None:
            cfg.set_property(clave, valor)
    r = proc.run(cfg)
    if r.index(0) != Gimp.PDBStatusType.SUCCESS:
        detalle = Gimp.get_pdb().get_last_error()
        raise RuntimeError('No se pudo guardar «%s». %s' % (ruta, detalle))


def exportar(image, plan, op):
    """Escribe los PNG. Devuelve (rutas escritas, capas vacías omitidas)."""
    escritos, vacias = [], []
    originales = list(en_orden(image.get_layers()))
    copia = image.duplicate()
    Gimp.context_push()
    try:
        copia.undo_disable()
        Gimp.context_set_interpolation(Gimp.InterpolationType.CUBIC)
        todas = list(en_orden(copia.get_layers()))
        if len(todas) != len(originales):
            raise RuntimeError('GIMP no pudo duplicar todas las capas.')
        gemela = {o.get_id(): c for o, c in zip(originales, todas)}

        ojos = [(c, c.get_visible()) for c in todas]

        for c in todas:
            c.set_lock_visibility(False)
            if c.get_mask() is not None and c.get_show_mask():
                c.set_show_mask(False)
        for capas, _ in plan:
            for capa in capas:
                c = gemela[capa.get_id()]
                # En modos como Multiplicar, la composición automática borra lo
                # que no tenga otra capa debajo; aquí puede no haber ninguna.
                if (c.get_composite_mode() == Gimp.LayerCompositeMode.AUTO
                        and c.get_mode() != Gimp.LayerMode.PASS_THROUGH):
                    c.set_composite_mode(Gimp.LayerCompositeMode.UNION)

        for i, (capas, ruta) in enumerate(plan):
            salida = imagen_con(copia, ojos,
                                [gemela[c.get_id()] for c in capas], op)
            if salida is None:
                vacias.append(capas[0].get_name())
            else:
                try:
                    guardar_png(salida, ruta)
                finally:
                    salida.delete()
                escritos.append(ruta)
            Gimp.progress_update((i + 1) / len(plan))
    finally:
        Gimp.context_pop()
        copia.delete()
    if not escritos:
        raise Aviso('No hay nada que exportar: el contenido está vacío.')
    return escritos, vacias


# ------------------------------------------------------------------ interfaz

def confirmar_reemplazo(rutas):
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    lista = '\n'.join(os.path.basename(r) for r in rutas[:8])
    if len(rutas) > 8:
        lista += '\n… y %d más' % (len(rutas) - 8)
    d = Gtk.MessageDialog(message_type=Gtk.MessageType.QUESTION,
                          text='¿Reemplazar los archivos que ya existen?')
    d.format_secondary_text('%s\n\nEn: %s' % (lista, os.path.dirname(rutas[0])))
    d.add_button('_Cancelar', Gtk.ResponseType.CANCEL)
    d.add_button('_Reemplazar', Gtk.ResponseType.OK)
    d.set_default_response(Gtk.ResponseType.CANCEL)
    d.set_keep_above(True)
    respuesta = d.run()
    d.destroy()
    return respuesta == Gtk.ResponseType.OK


def leer_ultima(image):
    p = image.get_parasite(PARASITO)
    if p is None:
        return None
    try:
        return json.loads(bytes(p.get_data()).decode('utf-8'))
    except ValueError:
        return None


def guardar_ultima(image, op, capas, archivos):
    datos = dict(op, capas=[c.get_id() for c in capas], archivos=archivos)
    image.attach_parasite(Gimp.Parasite.new(
        PARASITO, 0, json.dumps(datos).encode('utf-8')))


def resumen(escritos, vacias, ocultas):
    if len(escritos) == 1:
        texto = 'Exportado: %s' % escritos[0]
    else:
        texto = '%d PNG exportados en %s' % (len(escritos),
                                             os.path.dirname(escritos[0]))
    if vacias:
        texto += ' · Vacías omitidas: %s' % ', '.join(vacias)
    if ocultas:
        texto += ' · Ocultas omitidas: %d' % ocultas
    return texto


def procesar(image, ids, op, interactivo, propios=()):
    """`propios`: archivos de la última exportación, que se reescriben."""
    capas, ocultas = elegir_capas(image, ids, op['ocultas'])
    plan = planear(capas, op)
    existentes = [r for _, r in plan if os.path.exists(r) and r not in propios]
    if interactivo and existentes and not confirmar_reemplazo(existentes):
        raise Cancelado()
    Gimp.progress_init('Exportando capas…')
    escritos, vacias = exportar(image, plan, op)
    guardar_ultima(image, op, capas, escritos)
    if interactivo:
        Gimp.message(resumen(escritos, vacias, ocultas))


def con_errores(procedure, tarea):
    try:
        tarea()
    except Cancelado:
        return procedure.new_return_values(Gimp.PDBStatusType.CANCEL,
                                           GLib.Error())
    except Exception as e:
        return procedure.new_return_values(
            Gimp.PDBStatusType.EXECUTION_ERROR,
            GLib.Error.new_literal(Gimp.PlugIn.error_quark(), str(e), 0))
    return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS,
                                       GLib.Error())


def sin_flotante(image):
    if image.get_floating_sel() is not None:
        raise Aviso('Hay una selección flotante. Ánclala antes de exportar.')


def ejecutar_exportar(procedure, run_mode, image, drawables, config, data):
    def tarea():
        sin_flotante(image)
        interactivo = run_mode != Gimp.RunMode.NONINTERACTIVE
        ids = {c.get_id() for c in image.get_selected_layers()}
        if interactivo:
            gi.require_version('GimpUi', '3.0')
            from gi.repository import GimpUi
            GimpUi.init('exportar-capas-seleccionadas')
            capas, _ = elegir_capas(image, ids, True)
            # Nombre y carpeta propios de esta imagen, no los de la anterior.
            config.set_property('nombre', nombre_sugerido(image, capas))
            ultima = leer_ultima(image)
            if ultima and os.path.isdir(ultima['carpeta']):
                config.set_property(
                    'carpeta', Gio.File.new_for_path(ultima['carpeta']))
            elif image.get_file() is not None:
                config.set_property('carpeta', image.get_file().get_parent())
            dialogo = GimpUi.ProcedureDialog.new(
                procedure, config, 'Exportar capas seleccionadas como PNG')
            dialogo.fill(['carpeta', 'salida', 'nombre', 'recortar',
                          'escala', 'ocultas'])
            aceptado = dialogo.run()
            dialogo.destroy()
            if not aceptado:
                raise Cancelado()

        carpeta = config.get_property('carpeta')
        op = {
            'carpeta': (carpeta.get_path() or '') if carpeta else '',
            'nombre': config.get_property('nombre') or '',
            'separadas': config.get_property('salida') == 'separadas',
            'recortar': config.get_property('recortar'),
            'escala': config.get_property('escala'),
            'ocultas': config.get_property('ocultas'),
        }
        procesar(image, ids, op, interactivo)
    return con_errores(procedure, tarea)


def ejecutar_repetir(procedure, run_mode, image, drawables, config, data):
    def tarea():
        sin_flotante(image)
        interactivo = run_mode != Gimp.RunMode.NONINTERACTIVE
        if interactivo:
            gi.require_version('GimpUi', '3.0')
            from gi.repository import GimpUi
            GimpUi.init('exportar-capas-seleccionadas')
        ultima = leer_ultima(image)
        if ultima is None:
            raise Aviso('Aún no has exportado capas de esta imagen. Usa '
                        'primero «Exportar capas seleccionadas como PNG…».')
        ids = set(ultima.pop('capas'))
        archivos = ultima.pop('archivos')
        if ids - {c.get_id() for c in en_orden(image.get_layers())}:
            raise Aviso('Alguna de las capas exportadas ya no existe. Usa '
                        '«Exportar capas seleccionadas como PNG…».')
        procesar(image, ids, ultima, interactivo, archivos)
    return con_errores(procedure, tarea)


class ExportarCapas(Gimp.PlugIn):
    def do_set_i18n(self, name):
        return False

    def do_query_procedures(self):
        return [EXPORTAR, REPETIR]

    def do_create_procedure(self, name):
        M = Gimp.ProcedureSensitivityMask
        funcion = ejecutar_exportar if name == EXPORTAR else ejecutar_repetir
        p = Gimp.ImageProcedure.new(self, name, Gimp.PDBProcType.PLUGIN,
                                    funcion, None)
        p.set_image_types('*')
        p.set_attribution('Luis Correa', 'Luis Correa', '2026')
        if name == EXPORTAR:
            p.set_sensitivity_mask(M.DRAWABLE | M.DRAWABLES)
            p.set_menu_label('_Exportar capas seleccionadas como PNG…')
            p.set_documentation(
                'Exporta las capas seleccionadas a PNG',
                'Exporta las capas seleccionadas en el panel Capas a un solo '
                'PNG o a un PNG por capa, sin modificar la imagen.', name)
            self.agregar_opciones(p)
        else:
            p.set_sensitivity_mask(M.DRAWABLE | M.DRAWABLES | M.NO_DRAWABLES)
            p.set_menu_label('Repetir la última e_xportación de capas')
            p.set_documentation(
                'Vuelve a exportar las mismas capas a los mismos PNG',
                'Repite la última exportación de esta imagen, con las mismas '
                'capas, opciones y archivos, sin mostrar el diálogo.', name)
        p.add_menu_path('<Image>/Layer/[Structure]')
        p.add_menu_path('<Layers>/Layers Menu')
        return p

    @staticmethod
    def agregar_opciones(p):
        RW = GObject.ParamFlags.READWRITE
        p.add_file_argument('carpeta', 'Car_peta', 'Carpeta de destino',
                            Gimp.FileChooserAction.SELECT_FOLDER, True, None,
                            RW)
        salida = Gimp.Choice.new()
        salida.add('unido', 0, 'Un solo PNG con las capas unidas', '')
        salida.add('separadas', 1, 'Un PNG por capa', '')
        p.add_choice_argument('salida', '_Salida',
                              'Un PNG por capa usa el nombre de cada capa en '
                              'snake_case', salida, 'unido', RW)
        p.add_string_argument('nombre', '_Nombre (si es un solo PNG)',
                              'Nombre del archivo, sin la extensión', 'capas',
                              RW)
        p.add_boolean_argument('recortar', 'Recor_tar al contenido',
                               'Quita el borde transparente. Sin marcar, el '
                               'PNG mide lo mismo que el lienzo', False, RW)
        p.add_double_argument('escala', '_Escala (%)',
                              'Tamaño del PNG respecto al original',
                              1.0, 1000.0, 100.0, RW)
        p.add_boolean_argument('ocultas', '_Incluir capas ocultas',
                               'Exporta también las capas seleccionadas que '
                               'tienen el ojo apagado', False, RW)


Gimp.main(ExportarCapas.__gtype__, sys.argv)
