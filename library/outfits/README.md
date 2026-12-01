# Outfits

Phase C2 of `pam-characters-wardrobe-props_plan.tex`. Reusable outfits:
each file is an object with `"garments"`, a list of garment items
(`pam/wardrobe.py` lists the garment types and their keys). A cast entry
names one with `"outfit": "<file name without .json>"`; an `outfits`
block in a scene or its sidecar with the same name wins over the file.
A production's own outfits belong in its project's sidecar.

Phase C3b added the historical and occupational stock outfits. Garments
go on in the order they are listed, so a region hull listed later is
worn over one listed earlier (a lab coat over a shirt).

### Historical (*Abraham and Isaac*, *Balak and Balaam*)

| File | Garments (inner to outer) |
|---|---|
| `associate.json` | tunic, sleeves (short), sash, napkin, sandals |
| `king.json` | robe, sleeves (long), sash, crown, sandals |
| `palace_guard.json` | tunic, belt, cap, sandals |
| `peasant.json` | tunic, sandals |
| `seer.json` | tunic, sleeves (long), sash, sandals |
| `shepherd.json` | robe, sleeves (long), collar (robe), belt, sandals |

### Occupational

| File | Garments (inner to outer) |
|---|---|
| `business_suit.json` | shirt, trousers, jacket, sleeves (long), bow tie, shoes |
| `office.json` | hat, bow tie, name tag, shoes |
| `schoolteacher.json` | dress, sleeves (short), glasses, shoes |
| `scientist.json` | shirt, trousers, lab coat, sleeves (long), shoes, glasses |
| `waiter.json` | shirt, sleeves (long), vest, trousers, bow tie, shoes |

### Animals

| File | Garments (inner to outer) |
|---|---|
| `dog_in_winter.json` | dog sweater, collar |
| `pet.json` | collar |
