# parametric-desk-prints

Printable desk hardware written as code. Every design here is a Python script: the dimensions are named constants at the top of the file, and running the script writes the meshes. Change a number, run it again, and the part fits your monitor, your phone case or your cable plugs instead of mine.

The repository also contains `creality_plate`, a small module that writes Creality Print project files (`.3mf`) without opening the slicer, so a script can go from parameters to a plate that is laid out and ready to slice.

![Monitor light mount: exploded ball head, installed view, side view](docs/monitor-light-mount.png)

## Designs

| Design | What it is | Library |
| --- | --- | --- |
| [monitor-light-mount](monitor-light-mount) | Monitor-top clip with a print-in-place hinged back leg and a lockable ball head ending in a 1/4"-20 stud, for a light or a small camera. Printed threads, no purchased hardware. | build123d |
| [iphone-stand](iphone-stand) | Low desk stand for an iPhone 17 Pro Max. The bottom corners drop onto 50 degree ramps, so the phone centres itself with or without a case and the port and speakers stay open. | build123d |
| [macbook-dock](macbook-dock) | Docks for a MacBook Pro 14" that hold two USB-C plugs in fixed positions so the laptop connects by sliding in: vertical, flat on the desk, and side entry (with an all-PLA variant that uses printed pins and tapered keys). | build123d |
| [instax-book](instax-book) | Fold-out accordion photo book in a hard cover with double-pivot hinges. Two sizes: Instax Mini photos, and a watch-sized book that prints as one assembled piece. | build123d |
| [keychains](keychains) | Two-colour name keychains from any font: glyph outlines become meshes, with an icon from an icon font. Names are command-line arguments. | fontTools, manifold3d |
| [continuity-holder](continuity-holder) | Monitor-top holder that carries a cased iPhone as a Continuity Camera webcam. | trimesh |
| [i7-tube-mast](i7-tube-mast) | Mast that zip-ties to a Creality SPARKX i7 and holds the PTFE tube bundle in an arc. | CadQuery |
| [split-tube-cap](split-tube-cap) | End cap for a tube with a pole through it, such as a monitor arm base. Two D-shaped halves close around the pole and press in on two ribs, so nothing is taken apart to fit it. | manifold3d |
| [rod-shelf-top](rod-shelf-top) | Flat top plate for a shelf whose surface is a row of parallel round rods. Fingers drop between the rods, a front lip hides the rod ends, and a plate longer than the bed is split into equal pieces. Lifts straight off. | manifold3d |

| | |
| --- | --- |
| ![iPhone stand](docs/iphone-stand.png) | ![Instax book](docs/instax-book.png) |
| ![Name keychains](docs/keychains.png) | ![Continuity Camera holder](docs/continuity-holder.png) |

![Split tube cap: one half, the closed cap, and a section in the tube](docs/split-tube-cap.png)

![Rod shelf top: one piece as printed, the plate on four rods, and a section across the rods](docs/rod-shelf-top.png)

## Requirements

- Python 3.12 or later.
- A slicer. The plate scripts target Creality Print; the STL files work in any slicer.

## Install

```sh
git clone https://github.com/direksethi/parametric-desk-prints.git
cd parametric-desk-prints
python -m venv .venv && . .venv/bin/activate
pip install -e .
```

This installs build123d, trimesh, manifold3d and the other libraries the designs use, and makes the `creality_plate` module importable from any design folder.

`i7-tube-mast` is the exception. It uses CadQuery, and CadQuery and build123d ship different builds of the same OCP module and cannot share an environment. Give it its own:

```sh
python -m venv .venv-cq && . .venv-cq/bin/activate
pip install -r i7-tube-mast/requirements.txt
```

## Generate a model

Each design runs from its own folder and writes into an `out` directory there (ignored by git).

```sh
cd monitor-light-mount
python mount.py        # writes out/clip.stl, bolt.stl, cup.stl, ball.stl, ring.stl, post.stl
python check.py        # reports interference between mating parts
python plate.py        # writes out/monitor-light-mount.3mf for Creality Print
```

Other entry points:

| Design | Command | Notes |
| --- | --- | --- |
| iphone-stand | `python stand.py` | `python render.py` draws previews. `python viewer.py` writes a three.js viewer and `python serve.py` serves it on 127.0.0.1. |
| macbook-dock | `python dock.py`, `python dock_flat.py`, `python dock_side.py`, `python dock_side_pla.py` | One script per variant. `plate_flat.py` and `plate_pla.py` write slicer projects. |
| instax-book | `python book.py` or `BOOK=mini python book.py` | `check.py` reports hinge interference, `section.py` and `render.py` draw it. |
| keychains | `python keychain.py Alex Sam:dog Robin:f005` then `python plate.py` | `NAME` or `NAME:ICON`. `ICON` is `heart`, `dog`, `cavapoo`, or the hex codepoint of a glyph in the icon font. `--font` and `--icon-font` accept any TrueType or OpenType file. |
| continuity-holder | `python holder_v2.py` | `preview.py` draws it, `plate.py` writes the slicer project. |
| i7-tube-mast | `python tube_mast.py` | Separate environment, see above. |
| split-tube-cap | `python cap.py` then `python plate.py` | Set `TUBE_ID` and `POLE`. `render.py` draws the halves and a section. |
| rod-shelf-top | `python top.py` then `python plate.py` | Set `ROD_D`, `RODS`, `PITCH` and `LENGTH`. `top.py` checks that the plate clears the rods and prints without supports. `render.py` draws it. |

To fit a part to your own hardware, open the script and edit the constants at the top. They are in millimetres and each has a comment saying what it measures.

## The Creality Print plate writer

`creality_plate` builds a `.3mf` project from a template project saved by Creality Print. The template supplies the printer, process and filament settings; the module replaces the models, positions them on the plate and overrides the settings you name.

```python
from creality_plate import PlateObject, write_project

write_project(
    "out/plate.3mf",
    [PlateObject("bracket", 130, 130, "out/bracket.stl",
                 settings={"wall_loops": "4", "sparse_infill_density": "15%"})],
    plate_name="Bracket",
    process={"enable_support": "0"},
    filaments=[{"filament_type": "PETG", "nozzle_temperature": "245"}],
)
```

Two things worth knowing:

- Creality Print ignores a project's own process settings once its preset is loaded, but it always applies per-object settings. Anything that must survive (walls, infill, layer height) therefore also goes on each object through `PlateObject.settings`.
- The bundled template, `creality_plate/creality_template.3mf`, was saved from Creality Print for a SPARKX i7 with a 0.4 mm nozzle and contains that printer's stock profile values. For another printer, save an empty project from your own Creality Print and use it as the template. Setting names must already exist in the template.

The filament blocks in the plate scripts (for example PETG at 245 C nozzle and 70 C textured plate) are the values used on that printer. Check them against your own spool before printing.

## Status

These are working designs from one desk, not a tested product line. All of them generate meshes, and two designs ship a `check.py` that measures interference between mating parts (hinge swing, thread engagement, ball tilt). Not every design or variant has been test printed: the instax-book in particular has not had a full print yet. Treat the first print of any part as a fit test, and expect to adjust a clearance constant for your printer and material.

Dimensions for third-party hardware (phone sizes, MacBook port positions, USB-C plug bodies) were measured or taken from published drawings and are constants in the scripts. Measure your own before trusting them.

## Credits

- The fold-out book concept in `instax-book` is inspired by AF Inventions' Book Hub. The geometry is an independent design.
- `keychains/fonts` contains Fredoka Medium (SIL Open Font License, see `OFL-Fredoka.txt`) and Font Awesome Free Solid (SIL Open Font License, see `LICENSE-FontAwesome.txt`).

## License

Code and original models are released under the MIT License, see [LICENSE](LICENSE). The bundled fonts keep their own licenses.
