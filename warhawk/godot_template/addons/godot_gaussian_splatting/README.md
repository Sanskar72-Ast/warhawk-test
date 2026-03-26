# Gaussian Splatting Viewer

This template now includes a vendored Gaussian splat viewer under:

- `res://addons/godot_gaussian_splatting/viewer/main.tscn`

Important:

- The viewer expects a `.ply` splat file at `res://assets/world/world.ply`.
- World Labs typically returns `.spz`. If no `.ply` is available/conversion fails, Godot will still render collider mesh + pano sky fallback.
