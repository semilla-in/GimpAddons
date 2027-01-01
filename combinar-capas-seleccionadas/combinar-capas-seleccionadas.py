#!/usr/bin/env python3
"""Combinar capas seleccionadas: plugin para GIMP 3.

Une en una sola capa las capas seleccionadas en el panel Capas, aunque no
estén contiguas. El resultado queda en el lugar de la capa superior, con su
nombre. Las capas seleccionadas pero ocultas no se tocan.
"""
import sys

import gi
gi.require_version('Gimp', '3.0')
from gi.repository import Gimp
from gi.repository import GLib

PROC = 'python-fu-combinar-capas-seleccionadas'


def en_orden(capas):
    """Recorre el árbol de capas de arriba hacia abajo."""
    for capa in capas:
        yield capa
        if capa.is_group():
            yield from en_orden(capa.get_children())


def tiene_ancestro_en(capa, ids):
    padre = capa.get_parent()
    while padre is not None:
        if padre.get_id() in ids:
            return True
        padre = padre.get_parent()
    return False


def comprobar(resultado, accion):
    if not resultado:
        raise RuntimeError('GIMP no pudo %s.' % accion)
    return resultado


def combinar(image, capas):
    """Combina `capas` (ordenadas de arriba hacia abajo) y devuelve la nueva.

    Trabaja con copias y solo borra las originales al final, de modo que un
    fallo intermedio deja la imagen como estaba.
    """
    superior = capas[0]
    nombre = superior.get_name()
    grupo = Gimp.GroupLayer.new(image, nombre)
    comprobar(image.insert_layer(grupo, superior.get_parent(),
                                 image.get_item_position(superior)),
              'crear el grupo temporal')
    resultado = grupo
    try:
        for i, capa in enumerate(capas):
            copia = comprobar(capa.copy(), 'copiar «%s»' % capa.get_name())
            copia.set_lock_content(False)
            copia.set_lock_position(False)
            copia.set_lock_visibility(False)
            # En modos como Multiplicar, la composición automática recorta la
            # capa a lo que tiene debajo; dentro del grupo temporal eso
            # borraría lo que sobresale de las demás capas seleccionadas.
            if (copia.get_composite_mode() == Gimp.LayerCompositeMode.AUTO
                    and copia.get_mode() != Gimp.LayerMode.PASS_THROUGH):
                copia.set_composite_mode(Gimp.LayerCompositeMode.UNION)
            comprobar(image.insert_layer(copia, grupo, i),
                      'agrupar «%s»' % capa.get_name())
        resultado = comprobar(grupo.merge(), 'combinar las capas')
    except Exception:
        image.remove_layer(resultado)
        raise

    for capa in capas:
        comprobar(image.remove_layer(capa),
                  'quitar la capa original «%s»' % capa.get_name())
    resultado.set_name(nombre)
    image.set_selected_layers([resultado])
    return resultado


def ejecutar(procedure, run_mode, image, drawables, config, data):
    def error(texto):
        return procedure.new_return_values(
            Gimp.PDBStatusType.EXECUTION_ERROR,
            GLib.Error.new_literal(Gimp.PlugIn.error_quark(), texto, 0))

    if image.get_floating_sel() is not None:
        return error('Hay una selección flotante. Ánclala antes de combinar.')

    ids = {c.get_id() for c in image.get_selected_layers()}
    # Si un grupo está seleccionado, sus capas internas ya van con él.
    capas = [c for c in en_orden(image.get_layers())
             if c.get_id() in ids and c.get_visible()
             and not tiene_ancestro_en(c, ids)]
    if len(capas) < 2:
        return error('Selecciona al menos dos capas visibles en el panel '
                     'Capas (Ctrl+clic o Mayús+clic).')

    image.undo_group_start()
    try:
        combinar(image, capas)
    except Exception as e:
        return error(str(e))
    finally:
        image.undo_group_end()
        Gimp.displays_flush()
    return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS,
                                       GLib.Error())


class CombinarCapas(Gimp.PlugIn):
    def do_set_i18n(self, name):
        return False

    def do_query_procedures(self):
        return [PROC]

    def do_create_procedure(self, name):
        p = Gimp.ImageProcedure.new(self, name, Gimp.PDBProcType.PLUGIN,
                                    ejecutar, None)
        p.set_image_types('*')
        p.set_sensitivity_mask(Gimp.ProcedureSensitivityMask.DRAWABLES)
        p.set_menu_label('Combinar capas _seleccionadas')
        p.set_documentation(
            'Une las capas seleccionadas en una sola',
            'Combina las capas visibles seleccionadas en el panel Capas. El '
            'resultado ocupa el lugar de la capa superior.',
            name)
        p.set_attribution('Luis Correa', 'Luis Correa', '2026')
        p.add_menu_path('<Image>/Layer/[Structure]')
        p.add_menu_path('<Layers>/Layers Menu')
        return p


Gimp.main(CombinarCapas.__gtype__, sys.argv)
