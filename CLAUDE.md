# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Top-down pixel-art shooter proof of concept in **Godot 4.8 (GDScript)** whose core is a per-pixel
damage model: every sprite pixel can be destroyed, ships are made of parts that tear off, and lost
parts change how they fly. Work proceeds step by step with the user's approval.

## Documentation: read before, check after

- **Before any change**, find it in the index below and read the documents it names.
- **After every change**, check the documentation against it and fix what is no longer true, in the
  same change. Follow "Keeping documents true" in the index. A change isn't done until this is, and
  the final message says which documents were updated, or that none needed it.

@docs/index.md

## Commands

They are in `docs/technical.md` section 2. `godot` there is this Steam build (in PowerShell, call it
with `&`): `"C:\Program Files (x86)\Steam\steamapps\common\Godot Engine\godot.windows.opt.tools.64.exe"`

Run all three test suites after a code change, and reimport after changing a PNG or WAV.
