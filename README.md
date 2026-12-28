# schem-viewer

Litematica schematics in 3D on the phone: layer by layer, with block positions, material lists and sub-regions. An installable web app (PWA) that updates by itself when a schematic is published again.

    schem publish farm.litematic --name "Gold farm" --at 42 128 -144   # world position of the lowest corner
    schem list
    schem remove gold-farm

`--dig dig.json` adds the outline of what to dig out (the Dig button): `[{"name": "Room", "boxes": [[x0, y0, z0, x1, y1, z1]]}]`, world coordinates, ends included. Needs `--at`.

Config in `~/.config/schem-viewer.json`: `jar` (an installed Minecraft client, its models and textures are used) and `target` (rsync target, e.g. `server:schem-viewer/site/`). The site is static: any web server works; installing it on a phone needs https, e.g. `tailscale serve`.

The published site contains Minecraft textures, so keep it private. None are in this repository. `web/vendor` is three.js (MIT).

`./install.sh server` sets up the web server on a machine you reach over ssh. Tests: `pytest`.
