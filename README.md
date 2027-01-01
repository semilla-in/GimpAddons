<h1 align="center">GIMP Add-ons</h1>

<p align="center">
  <b>Combina y exporta solo las capas que selecciones.</b>
</p>

<p align="center">
  <a href="https://github.com/semilla-in/GimpAddons/releases/latest"><b>Versión 1.0.0</b></a> · 1 de enero de 2027
</p>

<p align="center">
  <a href="https://github.com/topics/gimp"><code>gimp</code></a>
  <a href="https://github.com/topics/gimp-plugin"><code>gimp-plugin</code></a>
  <a href="https://github.com/topics/layers"><code>layers</code></a>
  <a href="https://github.com/topics/png"><code>png</code></a>
  <a href="https://github.com/topics/python"><code>python</code></a>
</p>

GIMP Add-ons es un conjunto de complementos para GIMP 3. Agregan al menú **Capa** tres acciones para trabajar con varias capas a la vez: combinarlas, exportarlas como PNG y repetir la última exportación.

<p align="center">
  <img src="docs/menu_capa.png" alt="GIMP con un paisaje de montañas en ocho capas, dos de ellas seleccionadas, y el menú Capa abierto con las acciones para combinarlas y exportarlas" width="800">
</p>

## Descarga

<p align="center">
  <a href="https://github.com/semilla-in/GimpAddons/releases/latest/download/GimpAddons.zip"><img src="docs/descargar_gimp.png" alt="Descargar los complementos para GIMP 3" width="320"></a>
</p>

<p align="center">
  <a href="NOVEDADES.md"><img src="docs/enlace_novedades.png" alt="Novedades de cada versión" width="320"></a>
  <a href="https://github.com/semilla-in/GimpAddons/releases"><img src="docs/enlace_versiones.png" alt="Versiones anteriores" width="320"></a>
</p>

## Características

<img src="docs/dialogo_exportar.png" alt="Diálogo Exportar capas seleccionadas como PNG, con la carpeta, el tipo de salida, el nombre, el recorte y la escala" width="260" align="right">

- **Combinar capas separadas:** une en una sola las capas visibles que selecciones, aunque no estén una junto a la otra. El resultado queda en el lugar de la capa superior, con su nombre.
- **Un PNG o varios:** exporta las capas seleccionadas juntas en un solo archivo, o cada una en el suyo, con transparencia.
- **Nombres listos para usar:** con un PNG por capa, cada archivo toma el nombre de su capa en minúsculas, sin tildes ni espacios.
- **Recorte y escala:** quita el borde transparente y cambia el tamaño del PNG al exportar.
- **Repetir la exportación:** después de un cambio, vuelve a guardar las mismas capas en los mismos archivos, sin pasar por el diálogo.
- **Tu imagen no cambia al exportar:** el complemento trabaja sobre una copia.
- **Aviso antes de reemplazar:** si un archivo ya existe, pregunta antes de escribir encima.

<br clear="right">

## Instalación

1. [Descarga los complementos](#descarga) y extrae el ZIP.
2. En GIMP, abre **Editar** > **Preferencias** > **Carpetas** > **Complementos** para ver dónde se guardan.
3. Copia en esa ubicación las carpetas `combinar-capas-seleccionadas` y `exportar-capas-seleccionadas`, completas. Puedes instalar solo una.
4. Cierra GIMP y vuelve a abrirlo.

En Windows, la carpeta suele ser `%APPDATA%\GIMP\3.2\plug-ins`. El número cambia con la versión de GIMP.

Para actualizar, reemplaza las carpetas por las nuevas.

Requiere GIMP 3; no funciona con GIMP 2.10. Se ha probado en GIMP 3.2.8 para Windows.

## Primeros pasos

1. Abre una imagen con varias capas.
2. En el panel **Capas**, selecciona dos o más con Ctrl + clic.
3. Abre el menú **Capa** y elige **Exportar capas seleccionadas como PNG…**
4. Elige la carpeta y pulsa **Aceptar**.

| Para… | Haz esto |
|---|---|
| Unir las capas seleccionadas | **Capa** > **Combinar capas seleccionadas** |
| Guardar cada capa en su archivo | En el diálogo, marca **Un PNG por capa** |
| Quitar el borde transparente | Marca **Recortar al contenido** |
| Exportar también las capas ocultas | Marca **Incluir capas ocultas** |
| Exportar de nuevo tras un cambio | **Capa** > **Repetir la última exportación de capas** |

Las mismas acciones están en el menú del panel **Capas**. Si combinas por error, Ctrl + Z devuelve las capas originales.

## Privacidad

Los complementos trabajan en tu computador y no envían nada por internet. Para repetir una exportación, guardan dentro de la imagen abierta la carpeta, las opciones y las capas usadas.

## Preguntas frecuentes

<details>
<summary><b>¿Funciona con GIMP 2.10?</b></summary>

No. Requiere GIMP 3. Se ha probado en GIMP 3.2.8 para Windows.

</details>

<details>
<summary><b>Lo instalé y no aparece en el menú Capa. ¿Qué reviso?</b></summary>

Que hayas copiado las carpetas completas, con su nombre original, en una de las ubicaciones que muestra **Editar** > **Preferencias** > **Carpetas** > **Complementos**. Después, cierra GIMP y vuelve a abrirlo.

</details>

<details>
<summary><b>¿Por qué no puedo pulsar «Combinar capas seleccionadas»?</b></summary>

Porque necesita dos o más capas seleccionadas. Agrégalas con Ctrl + clic en el panel **Capas**. Solo une las que estén visibles.

</details>

<details>
<summary><b>¿Exportar modifica mis capas?</b></summary>

No. El complemento trabaja sobre una copia. Combinar sí las une, pero Ctrl + Z devuelve las originales.

</details>

<details>
<summary><b>¿Puedo repetir una exportación después de cerrar la imagen?</b></summary>

No. La última exportación se recuerda solo mientras la imagen está abierta. Al abrirla de nuevo, usa primero **Exportar capas seleccionadas como PNG…**

</details>

<details>
<summary><b>¿Puedo exportar en otro formato?</b></summary>

No, solo en PNG, que conserva la transparencia.

</details>

## Créditos y licencia

GIMP Add-ons se distribuye con [licencia MIT](LICENSE), © 2026 semilla.in.

GIMP y su logo pertenecen a [sus autores](https://www.gimp.org). Aquí solo indican compatibilidad: este proyecto no está afiliado a ellos.

---
<p align="center">
  <a href="https://semilla.in">
    <img src="docs/semilla_logo.png" height="32" alt="Semilla">
  </a>
<br>
  <sub>Una iniciativa en pro de la educación desde un enfoque humanista,<br>
  apoyada en la tecnología, el arte y el diseño.</sub>
<br>
  <a href="https://semilla.in"><b>semilla.in</b></a>
</p>
