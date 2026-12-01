# Outfits

Phase C2 of `pam-characters-wardrobe-props_plan.tex`. Reusable outfits:
each file is an object with `"garments"`, a list of garment items
(`pam/wardrobe.py` lists the garment types and their keys). A cast entry
names one with `"outfit": "<file name without .json>"`; an `outfits`
block in a scene or its sidecar with the same name wins over the file.
A production's own outfits belong in its project's sidecar.

| File | Garments |
|---|---|
| `office.json` | hat, bow tie, name tag, shoes |
| `pet.json` | collar |
