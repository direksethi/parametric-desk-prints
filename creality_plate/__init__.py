"""Write Creality Print project files (.3mf) without opening the slicer.

A project is built from a template project saved by Creality Print
(creality_template.3mf, next to this file). The template supplies the printer,
process and filament settings; this module replaces the models, lays them out on
the plate and overrides the settings you name. The result opens in Creality
Print ready to slice.

Creality Print ignores a project's own process settings once its preset is
loaded, but it always applies per-object settings. Anything that must survive
(walls, infill, layer height) therefore also goes on each object, through
PlateObject.settings.

    from creality_plate import PlateObject, write_project

    write_project(
        "out/plate.3mf",
        [PlateObject("bracket", 130, 130, "out/bracket.stl",
                     settings={"wall_loops": "4", "sparse_infill_density": "15%"})],
        plate_name="Bracket",
        process={"enable_support": "0"},
        filaments=[{"filament_type": "PETG", "nozzle_temperature": "245"}],
    )

Every setting name must already exist in the template, so a typing mistake fails
instead of being silently ignored by the slicer.
"""
from __future__ import annotations

import json
import uuid
import xml.etree.ElementTree as E
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).parent
TEMPLATE = HERE / "creality_template.3mf"
# Settings Creality Print keeps one value per filament for, taken from a
# four-colour SPARKX i7 project.
FILAMENT_KEYS = json.loads((HERE / "filament_keys.json").read_text())
BED = 260.0  # SPARKX i7 bed, mm

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL_REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
APPLICATION = "Creality_Print V7.3.0.6157 Release"
IDENTITY = "1 0 0 0 1 0 0 0 1"
E.register_namespace("", CORE)
E.register_namespace("p", PROD)

# Per-object settings that make a part fully solid. Shells reaching through
# every layer do it without relying on the sparse pattern at 100%.
SOLID = {"wall_loops": "6", "sparse_infill_density": "0%",
         "top_shell_layers": "50", "bottom_shell_layers": "50"}


@dataclass
class PlateObject:
    """One object on the plate.

    name      shown in the slicer's object list
    x, y      where the centre of its bounding box goes on the bed, mm
    parts     one STL path, or a list of (label, filament, stl path) for an
              object made of several parts printed in different filaments.
              Parts share one coordinate system. Filaments count from 1.
    settings  per-object overrides, for example {"wall_loops": "4"}
    turns     quarter turns about Z applied before placing
    """
    name: str
    x: float
    y: float
    parts: object
    settings: dict = field(default_factory=dict)
    turns: int = 0

    def part_list(self):
        if isinstance(self.parts, (str, Path)):
            return [(self.name, 1, Path(self.parts))]
        return [(label, int(filament), Path(stl)) for label, filament, stl in self.parts]


def _xml(node):
    return E.tostring(node, encoding="utf-8", xml_declaration=True)


def _load(path, turns):
    mesh = trimesh.load_mesh(path)
    if turns:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2 * turns, [0, 0, 1]))
    return mesh


def _mesh_xml(parent, object_id, vertices, faces):
    obj = E.SubElement(parent, f"{{{CORE}}}object", {"id": str(object_id), "type": "model"})
    mesh = E.SubElement(obj, f"{{{CORE}}}mesh")
    vs, ts = E.SubElement(mesh, f"{{{CORE}}}vertices"), E.SubElement(mesh, f"{{{CORE}}}triangles")
    for v in vertices:
        E.SubElement(vs, f"{{{CORE}}}vertex", dict(zip("xyz", (f"{n:.6f}" for n in v))))
    for f in faces:
        E.SubElement(ts, f"{{{CORE}}}triangle", dict(zip(("v1", "v2", "v3"), map(str, f))))


def project_settings(config, process=None, filaments=None, flush=None):
    """Apply overrides to the template's project settings and return them.

    filaments  one dict per filament, each value a plain string. Only settings
               listed in FILAMENT_KEYS are accepted here.
    flush      purge volumes in mm3 for projects with several filaments,
               flush[from][to]
    process    any other setting, given exactly as Creality Print stores it
               (a string, or a list where the slicer keeps a list)
    """
    filaments = filaments or []
    n = len(filaments)
    if n > 1:
        assert flush is not None and len(flush) == n, "give a flush matrix for a multi-filament project"
        for k in FILAMENT_KEYS:
            assert k in config and len(config[k]) == 1, k
            config[k] = config[k] * n
        config["filament_map"] = ["1"] * n  # one nozzle, the filament changer swaps spools
        config["flush_volumes_matrix"] = [str(v) for row in flush for v in row]
        config["flush_volumes_vector"] = config["flush_volumes_vector"][:2] * n
        config["flush_volumes_changed"] = "1"
    for i, filament in enumerate(filaments):
        for k, v in filament.items():
            assert k in FILAMENT_KEYS and k in config, f"not a per-filament setting: {k}"
            assert isinstance(v, str), f"{k}: give per-filament values as plain strings"
            config[k][i] = v
    for k, v in (process or {}).items():
        assert k in config, f"unknown setting: {k}"
        config[k] = v
    return config


def write_project(out_path, objects, *, plate_name, process=None, filaments=None, flush=None,
                  edge=4.0, gap=8.0, check_gap=True, watertight=True, bed=BED, template=TEMPLATE):
    """Write a Creality Print project with `objects` laid out on one plate.

    edge        every object stays at least this far from the bed edges, mm
    gap         and at least this far from every other object (bounding boxes)
    check_gap   set False to skip the object-to-object check
    watertight  refuse meshes with open edges
    Returns the list of (name, lower corner, upper corner) boxes on the bed.
    """
    out_path = Path(out_path)
    source = zipfile.ZipFile(template)
    config = project_settings(json.loads(source.read("Metadata/project_settings.config")),
                              process, filaments, flush)

    root = E.Element(f"{{{CORE}}}model", {"unit": "millimeter", "requiredextensions": "p"})
    E.SubElement(root, f"{{{CORE}}}metadata", {"name": "Application"}).text = APPLICATION
    E.SubElement(root, f"{{{CORE}}}metadata", {"name": "BambuStudio:3mfVersion"}).text = "1"
    resources = E.SubElement(root, f"{{{CORE}}}resources")
    build = E.SubElement(root, f"{{{CORE}}}build", {f"{{{PROD}}}UUID": str(uuid.uuid4())})
    rels = E.Element("Relationships", {"xmlns": REL})
    settings = E.Element("config")
    plate = E.SubElement(settings, "plate")
    for k, v in {"plater_id": "1", "plater_name": plate_name, "locked": "false"}.items():
        E.SubElement(plate, "metadata", {"key": k, "value": v})

    models, boxes, next_id = {}, [], 1
    for i, obj in enumerate(objects, 1):
        parts = [(label, filament, _load(stl, obj.turns)) for label, filament, stl in obj.part_list()]
        for label, _, mesh in parts:
            assert not watertight or mesh.is_watertight, f"{obj.name}: {label} is not watertight"
        lo = np.min([mesh.bounds[0] for _, _, mesh in parts], axis=0)
        hi = np.max([mesh.bounds[1] for _, _, mesh in parts], axis=0)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        blo, bhi = (obj.x - half[0], obj.y - half[1]), (obj.x + half[0], obj.y + half[1])
        assert min(blo) >= edge and max(bhi) <= bed - edge, f"{obj.name} is off the bed or too near its edge"
        for other, a, b in boxes if check_gap else []:
            apart = max(a[0] - bhi[0], blo[0] - b[0], a[1] - bhi[1], blo[1] - b[1])
            assert apart >= gap, f"{obj.name} is {apart:.1f} mm from {other}, closer than {gap} mm"
        boxes.append((obj.name, blo, bhi))

        # mesh coordinates are relative to the object centre, as Creality saves them
        path = f"3D/Objects/object_{i}.model"
        model = E.Element(f"{{{CORE}}}model", {"unit": "millimeter"})
        sub = E.SubElement(model, f"{{{CORE}}}resources")
        part_ids = []
        for _, _, mesh in parts:
            _mesh_xml(sub, next_id, mesh.vertices - mid, mesh.faces)
            part_ids.append(next_id)
            next_id += 1
        object_id = next_id
        next_id += 1
        models[path] = _xml(model)
        E.SubElement(rels, "Relationship", {"Target": "/" + path, "Id": f"rel-{i}", "Type": MODEL_REL})

        ob = E.SubElement(resources, f"{{{CORE}}}object",
                          {"id": str(object_id), "type": "model", f"{{{PROD}}}UUID": str(uuid.uuid4())})
        components = E.SubElement(ob, f"{{{CORE}}}components")
        for part_id in part_ids:
            E.SubElement(components, f"{{{CORE}}}component",
                         {"objectid": str(part_id), f"{{{PROD}}}path": "/" + path,
                          f"{{{PROD}}}UUID": str(uuid.uuid4()), "transform": f"{IDENTITY} 0 0 0"})
        E.SubElement(build, f"{{{CORE}}}item",
                     {"objectid": str(object_id), "printable": "1",
                      "transform": f"{IDENTITY} {obj.x} {obj.y} {half[2]}",
                      f"{{{PROD}}}UUID": str(uuid.uuid4())})

        objcfg = E.SubElement(settings, "object", {"id": str(object_id)})
        for k, v in {"name": obj.name, "extruder": str(parts[0][1]), **obj.settings}.items():
            assert k in config or k in ("name", "extruder"), f"unknown setting: {k}"
            E.SubElement(objcfg, "metadata", {"key": k, "value": v})
        several = len(parts) > 1 or parts[0][1] != 1
        for part_id, (label, filament, _) in zip(part_ids, parts):
            part = E.SubElement(objcfg, "part", {"id": str(part_id), "subtype": "normal_part"})
            E.SubElement(part, "metadata", {"key": "name", "value": label})
            E.SubElement(part, "metadata", {"key": "matrix", "value": "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"})
            if several:
                E.SubElement(part, "metadata", {"key": "extruder", "value": str(filament)})
        instance = E.SubElement(plate, "model_instance")
        for k, v in {"object_id": str(object_id), "instance_id": "0", "identify_id": str(i)}.items():
            E.SubElement(instance, "metadata", {"key": k, "value": v})

    root_rels = (f'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="{REL}">\n'
                 f' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{MODEL_REL}"/>\n'
                 f'</Relationships>').encode()
    # An OPC package starts with its content types.
    files = {"[Content_Types].xml": source.read("[Content_Types].xml"),
             "_rels/.rels": root_rels,
             "3D/3dmodel.model": _xml(root),
             "3D/_rels/3dmodel.model.rels": _xml(rels),
             **models,
             "Metadata/project_settings.config": json.dumps(config, indent=2).encode(),
             "Metadata/model_settings.config": _xml(settings),
             "Metadata/creality.config": source.read("Metadata/creality.config")}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return boxes
