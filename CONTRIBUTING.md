# Contributing

Thanks for helping photographers get their RAW selects online without losing the camera's look.

## Before you open a PR

- Read `assets/raw-to-social/SKILL.md` and `references/pipeline.md`; the skill is intentionally narrow (camera-embedded JPEG → social JPEG). Raw development, HDR and AI upscaling are out of scope.
- Keep the default export stable: 2048 px long edge, q92, 4:4:4, sRGB ICC, light luma-only sharpening, stripped EXIF. Changing a default is a breaking change to every photographer's output.
- Do not add network calls, telemetry, uploads or cloud conversion. The value of this skill is that the photos stay local.
- Do not commit real RAW files, personal photos or images of identifiable people. Use synthetic fixtures or CC0 assets with attribution.
- Run:
  ```sh
  npm run sync        # after editing assets/raw-to-social
  npm test            # manifest + mirror + DSH plugin tests
  python -m unittest discover -s tests -p "test_*.py" -v
  ```
- For new camera support, add a synthetic fixture test that proves extraction and orientation. State clearly which formats/bodies have been tested versus best-effort.

## Good first contributions

- Test reports for other Sony bodies (A7R IV/V, A1, A7 IV, etc.) and other TIFF-based RAW formats.
- A fix for orientation when an embedded JPEG's own EXIF disagrees with the RAW IFD.
- Platform crop guidance for regions not covered in `references/platforms.md`.
- Documentation, especially Chinese/English parity and camera-specific installation notes.

## Issues

Please include the camera body, RAW format, file size, embedded JPEG dimensions, and the exact command used. Do not attach private photos; crop or blur if a sample is needed. For security reports, follow `SECURITY.md`.

By contributing you agree your work is licensed under the MIT License.
