# Rig descriptions

Phase C1 of `pam-characters-wardrobe-props_plan.tex`. Each file here
tells the rest of PAM what one kind of figure *is*: its joints, its limb
chains, its named attachment points (*sockets*), which sockets play
which *roles*, and which *capabilities* (kinds of action) it has. The
classes that draw the figures (`HumanGraph`, `DogGraph`, ...) are not
changed by them.

| File | Classes | Family | Notes |
|---|---|---|---|
| `human.json` | `HumanGraph` | biped | four two-bone limbs (wrists, ankles); Phase C7b: `follow` (the loose garments it wears, a cape, a scarf, coattails, can lag; the alien's rig too) |
| `alien.json` | `AlienGraph` | biped | the human skeleton with the torso split in two |
| `dog.json` | `DogGraph` | quadruped | 19 joints; four leg chains, a tail; holds things in its mouth; carries a rider on its `saddle` (`carry_rider`, Phase C4b) |
| `cat.json` | `CatGraph` | quadruped | extends `dog.json`; sockets grow with the cat's `size`; manipulates with a forepaw first; Phase C7a: the dog's capabilities, `follow` and `tail` (its tail can lag and wag) |
| `quadruped.json` | `QuadrupedGraph` | quadruped | Phase C5a: a quadruped build (poodle, retriever, donkey, bull, ram; `library/builds/`); extends `dog.json`; its head and back sockets (`mouth`, `nose`, `ear`, `head_top`, `saddle`, `back`, `withers`, `chest`) are measured on the build's drawn parts; the behaviors' capabilities (`face`, `ears`, `lap`, `scratch`, `bark`, `growl`, `hoof`, `press_with_paw`); Phase C7a: `follow` (a tail, and long or floppy ears, that can lag behind the skeleton; `pam/follow.py`) and `tail` (it can `wag`) |
| `governor.json` | `GovernorGraph` | artificial | no joints, no ground joint; sockets on its bounding box |
| `swimmer.json` | `SwimmerGraph` | swimmer | Phase C5b: a fish, a shark, a dolphin (`library/builds/sea.json`): a spine of eight joints, the tips of the dorsal and the two pectoral fins, no ground joint; sockets measured on the drawn parts (`mouth`, `nose`, `head_top`, `eye`, `fin`, `back`, `tail`); capabilities `swim`, `speak`, `hold_in_mouth`, `wear`, `face`, `body`, `bark`, `growl`, `breathe` |
| `clam.json` | `ClamGraph` | bivalve | Phase C5b: two shells on one hinge (`hinges.shell`); sockets `mouth`, `inside`, `top`, `head_top`, `behind`; capabilities `speak`, `hold_in_mouth`, `wear`, `face`, `open`, `snap_shut` |
| `octopus.json` | `OctopusGraph` | cephalopod | Phase C5b: a mantle, a head and eight arms of six joints, each a chain with the `fabrik` solver (`a1_5` ... `a8_5`); sockets `mouth`, `head_top`, `arm_1` ... `arm_8`; capabilities `crawl`, `jet`, `swim`, `speak`, `hold_in_hand`, `wear`, `face`, `body`, `constrain_limbs` |
| `actions.json` | | | which capability each action needs (a list: any one of them, Phase C5a) |
| `CAPABILITIES.md` | | | Phase C6b: the capability matrix (which rig can do which action, and with which socket), **generated** by `python -m pam.capabilities --write` from the files above; `tests/test_capabilities.py` fails when it is stale |

Who reads them (`pam/rigs.py` loads them):

* the contact solver (`pam/constraints.py`): a figure's limbs are the
  two-bone chains of its rig, so `joint_to_prop` can put a cat's paw on
  a prop (`"joint": "fl_paw"`);
* prop attachments (`pam/prop_states.py`): `"socket"` on an attachment
  names a socket of the character (`hand_r`, `mouth`, `head_top`, ...)
  or of the prop (`center`, `top`, `bottom`, `left`, `right`);
  `"grip"` names the place of the moved prop that goes there;
* `spawn_prop` with `on_head_of` and `on_torso_of` (the sockets
  `head_top`, `head` and `chest`);
* the validator (`pam/validate.py`): an action the rig cannot perform,
  a joint or socket the figure does not have;
* the wardrobe (`pam/wardrobe.py`, Phase C2): a garment is worn on a
  socket (a hat on `head_top`, a collar on `collar`, shoes on `foot_l`
  and `foot_r`), and only by a figure whose rig has the `wear`
  capability;
* the riding macros (`pam/macros.py`, Phase C4b): a rider is kept on
  its mount's `saddle` socket by a root lock with a target, and only a
  figure whose rig has the `carry_rider` capability can be ridden;
* the climb macro (`pam/macros.py`, Phase C4b2): a figure climbs on its
  feet when its rig has `lankle` and `rankle`; a figure whose rig has
  the `float` capability or no ground joint (the Governor; the sea
  creatures of Phase C5)
  glides along the line instead, as any figure does with
  `"glide": true`;
* the tracer and `trace2blender.py`: attachments record their socket,
  and a contact constraint records the limb it moves, so the Blender
  build solves a paw as it solves a hand.

The format is described at the top of `pam/rigs.py`. It already allows
for the families to come in Phase C5: a figure with no ground joint
(`"ground_joint": null`: fish, the Governor), chains of more than three
joints (`"solver": "fabrik"`: an octopus arm, a long tail), and a
single hinge (`"hinges"`: a clam). Sketches of those three are kept
with the tests in `tests/rigs/`; they are not part of the library until
their figures exist.

To add a figure class: write its rig description here (or `extends`
an existing one), list the class in `"classes"` and its cast
`figure_type` in `"figure_types"`, and run `pytest -k rigs`.
