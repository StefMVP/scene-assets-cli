<p align="center">
  <img src="docs/readme/banner.png" alt="scene-assets: library assets, pinned into Blender" width="100%">
</p>

<p align="center">
  <b>Find, pin, compare and import library assets into Blender scenes.</b><br>
  Models, materials and HDRIs keep their source, license and checksums with the project.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-Apache%202.0-3dd68c?style=flat-square" alt="Apache 2.0 license">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.11 or newer">
  <img src="https://img.shields.io/badge/dependencies-none-8e8e93?style=flat-square" alt="No dependencies">
  <img src="https://img.shields.io/badge/imports%20with-Blender-e87d0d?style=flat-square&logo=blender&logoColor=white" alt="Imports with Blender">
</p>

<p align="center">
  <img src="docs/readme/demo.webp" width="100%" alt="Search Poly Haven, pin a chair, compare candidates, import a floor, a chair and an HDRI, then the rendered scene">
</p>

## Why

- **Real catalog IDs.** `search` lists Poly Haven models, materials and HDRIs with their authors and pages.
- **Pinned files.** `fetch` and `intake` record each file and dependency with its size and checksum. A changed file fails.
- **Compare before you choose.** `sheet` puts candidates side by side with license, authors, size and source.
- **Saved scenes.** `import` adds the asset to a new `.blend` file and packs its images. It can assign a material to a mesh.
- **A receipt for each scene.** Each import writes the sources, licenses and Blender facts next to the scene.
- **No packages to install.** The CLI uses only the Python standard library. Blender does the import.

<table>
  <tr>
    <td align="center" width="50%">
      <picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/find-dark.png"><img src="docs/readme/find-light.png" alt="Search for arm chairs, then pin one at 1k"></picture>
      <br><b>Find and pin</b><br><sub>Catalog IDs, pinned bundles</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/readme/sheet.png" alt="Contact sheet of three chairs with license, authors, size and checksum">
      <br><b>Compare</b><br><sub>Candidates with source facts</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/import-dark.png"><img src="docs/readme/import-light.png" alt="Import a floor, a chair and an HDRI, then read the receipt"></picture>
      <br><b>Import</b><br><sub>One scene, one receipt</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/readme/render.jpg" alt="Cycles render of the saved scene: a leather arm chair on a parquet floor">
      <br><b>Result</b><br><sub>The saved scene in Cycles</sub>
    </td>
  </tr>
</table>

## Quick start

You need Python 3.11 or newer. `import` needs [Blender](https://www.blender.org) on `PATH`.

```sh
python3 -m pip install git+https://github.com/StefMVP/scene-assets-cli.git
scene-assets search 'arm chair' --type models
scene-assets fetch --asset-id modern_arm_chair_01 --resolution 1k --dest assets/chair
scene-assets import assets/chair/manifest.json --output scenes/chair.blend
```

Open `scenes/chair.blend` in Blender. The receipt is `scenes/chair.blend.assets.json`.

## Compared with other tools

| Tool | Works in | Assets | Cost |
| --- | --- | --- | --- |
| scene-assets | Command line, JSON output | Poly Haven and your own files | Free |
| [Poly Haven add-on](https://superhivemarket.com/products/poly-haven-asset-browser) | Blender Asset Browser | Poly Haven, 2,000+ | $49, or $5/month on Patreon |
| [Blendkit](https://www.blendkit.com/) (was BlenderKit) | Blender add-on | 150,000+ | Free plan; Full $9.90/month |
| [Blender Asset Browser](https://docs.blender.org/manual/en/latest/editors/asset_browser.html) | Blender | Your libraries and Essentials | Free |

Use scene-assets when a script or agent builds the scene and you must keep checksums and a license receipt. Use an add-on or the Asset Browser to browse and drag assets in the Blender window, or when you need a larger library.

<details>
<summary><b>Materials, models and HDRIs</b></summary>

- **Materials.** Search with `--type textures`. Add `--scene room.blend --object Floor` to the import to put the material on that mesh. Without `--object`, the material is added but not assigned.
- **Models.** Search with `--type models`. The import keeps the source transforms. It does not resize an object to fit a room.
- **HDRIs.** Search with `--type hdris`. Fetch uses EXR by default; `--format hdr` is also available. The import sets the scene world to the HDRI.
- Models and materials use the complete Poly Haven `.blend` bundle with all its textures.
- Without `--scene`, the import starts from an empty scene. Import refuses an output or receipt that exists, so save each step to a new file.
- Check units and placement against your design. The receipt records object dimensions and scene units.

```sh
scene-assets fetch --asset-id wooden_floor_02 --resolution 1k --dest assets/floor
scene-assets import assets/floor/manifest.json --scene room.blend --object Floor --output room-1.blend
```

</details>

<details>
<summary><b>Files from other sources</b></summary>

`intake` pins a trusted local file or a direct HTTPS download: `.glb`, `.gltf`, `.blend`, `.hdr` or `.exr`. It writes the manifest from the actual bytes. It finds the buffers and images of a `.gltf` file.

```sh
scene-assets intake https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/Avocado/glTF/Avocado.gltf \
  --dest assets/avocado --license CC0-1.0 --author Microsoft \
  --source-url https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Avocado
```

- Give the license and authors when you know them. Without `--license`, the license is `unspecified`.
- Add other files with `--dep SOURCE` or `--dep RELPATH=SOURCE`. Each file can be up to `--max-mb` (default 512).
- A failed intake leaves no files in the destination.

For a local library, write a version 1 manifest and run `fetch --manifest`. See [asset commands](docs/assets.md).

</details>

<details>
<summary><b>Caches, sheets and receipts</b></summary>

- Each cache folder has a `manifest.json`: provider, source URLs, asset ID, authors, license, resolution, format, use, sizes and checksums.
- Run the same `fetch` again to check a cache. It makes no API call. A missing file downloads again. A changed file fails and stays as it is.
- Use a new destination for each asset, resolution, format or `--use` value. A `.asset-lock` file stops two writes to one cache.
- `sheet` reads pinned caches and renders no scene. The picture is the Poly Haven thumbnail, or the first image in a glTF file. A `.png` sheet needs `rsvg-convert`; a `.svg` sheet needs no other tool.
- `import` writes `<scene>.assets.json` and the `studio_assets` scene property. Each lists every import into that scene.

</details>

<details>
<summary><b>Security</b></summary>

- Only import trusted Blender files. Blender runs with automatic script execution disabled.
- Downloads and redirects must use HTTPS without credentials in the URL.
- The CLI refuses absolute cache paths, `..`, symlinks, missing dependencies and checksum mismatches.
- No command overwrites a scene, receipt or sheet.

</details>

## Develop

```sh
python3 -m pip install -e '.[test]'
python3 -m pytest
uv run scripts/readme_media.py   # make docs/readme/ from Poly Haven assets
```

The media script needs Blender, `rsvg-convert`, `jq`, ImageMagick, `ffmpeg` and Chromium.

## License

Apache 2.0. See [credits](CREDITS.md) for the assets in the README images.
