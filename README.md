# base_datos_artistas

Genera una web estática de tu biblioteca musical a partir de una base SQLite: una página por artista y un índice con buscador.

**[Instalación](#instalación)** · **[Uso](#uso)** · [Documentación](https://volteret4.github.io/docs/proyectos/base_datos_artistas/)

## Instalación

Necesitas Python 3 y una base `musica_local.sqlite` de [music-fuzzy](https://github.com/volteret4/mfuz).

```bash
git clone --depth 1 https://github.com/volteret4/base_datos_artistas.git && cd base_datos_artistas
```

## Uso

Genera la web en una carpeta:

```bash
python3 generate_html.py /ruta/a/musica_local.sqlite docs
```

Con muchos artistas va mejor la variante que exporta los datos a JSON, porque el índice no los carga todos de golpe:

```bash
python3 generate_html_jsons.py /ruta/a/musica_local.sqlite docs --export-json
```

Para verla:

```bash
python3 -m http.server 8000 --directory docs
```
