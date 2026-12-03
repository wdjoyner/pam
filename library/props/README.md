# Prop descriptions

Phase C4a of `pam-characters-wardrobe-props_plan.tex`. Each file here
tells the rest of PAM what one kind of prop offers a character: its
named places (*sockets*), which sockets play which *roles* (where it is
held, sat on, opened, drunk from, filled), which behavioral
*categories* it belongs to, and which *affordances* (generic actions)
it supports. The builders in `pam/props_*.py` still draw the props;
these files change nothing they draw. They are to props what
`library/rigs/` is to figures.

| File | Types | Categories | Affords | Notes |
|---|---|---|---|---|
| `chair.json` | `chair` | support | sit_on, place_on, pick_up, place, give | the seat faces right |
| `desk.json` | `desk`, `table`, `console`, `computer`, `workstation`, `terminal` | support | place_on | three places along the top |
| `door.json` | `door` | articulated | open, close | opens only when its item has a state |
| `briefcase.json` | `briefcase` | rigid, container | pick_up, place, give, throw, put_in, take_out | hides what is in it |
| `satchel.json` | `satchel` | rigid, container | pick_up, place, give, throw, put_in, take_out | carried by its strap; hides what is in it |
| `bowl.json` | `bowl` | rigid, container | pick_up, place, give, put_in, take_out | what is in it shows |
| `rock.json` | `rock` | rigid, support | pick_up, place, give, throw, sit_on, place_on | |
| `altar.json` | `altar` | support | place_on | |
| `scroll.json` | `scroll` | rigid, text_bearing | pick_up, place, give, throw, read, open, close | open is unrolled, closed is rolled |
| `wax_tablet.json` | `wax_tablet` | rigid, text_bearing | pick_up, place, give, throw, read | |
| `magazine.json` | `magazine` | rigid, text_bearing | pick_up, place, give, throw, read | |
| `rope.json` | `rope` | deformable | pick_up, place, give, throw | its ends are not sockets: its shape is traced |
| `cup.json` | `cup`, `mug` | rigid, container | pick_up, place, give, throw, drink, fill, empty, put_in, take_out | new; machine `vessel` |
| `jug.json` | `jug`, `pitcher` | rigid, container | pick_up, place, give, pour, fill, empty | new; machine `vessel`; three cups |
| `box.json` | `box` | rigid, articulated, container | pick_up, place, give, open, close, put_in, take_out | new; machine `openable`; hides what is in it |
| `book.json` | `book` | rigid, articulated, text_bearing | pick_up, place, give, throw, read, open, close | new; machine `openable` |
| `taxi_meter.json` | `taxi_meter` | rigid, articulated, container | pick_up, place, give, press, produce, read | Phase C4b; machine `meter`; its flag is the `control`, its slot the `outlet`; hides what waits in it |
| `receipt.json` | `receipt` | rigid, text_bearing | pick_up, place, give, throw, read | Phase C4b; machine `printout`; held by its `end` |
| `punch_card.json` | `punch_card` | rigid, text_bearing | pick_up, place, give, throw, read | Phase C4b; machine `punch_card` |
| `whip.json` | `whip` | rigid | pick_up, place, give, throw | Phase C4b; its `handle` and `tip` |
| `ribs.json` | `ribs` | rigid | pick_up, place, give, throw | Phase C4b; foil-wrapped |
| `tumbleweed.json` | `tumbleweed` | rigid | pick_up, place, give, throw | Phase C4b |
| `steps.json` | `steps` | support | place_on, climb | Phase C4b; the builder measures `foot`, `step1` ... `top` exactly; `climb` (Phase C4b2) goes up and down them |
| `sign.json` | `sign` | support, text_bearing | read | Phase C4b; read where it stands (Phase C4b2) |
| `wall.json` | `wall` | support | place_on | Phase C4b2; `top` (role `surface`), `pin` (role `post`: a notice pinned on its face, read where it hangs), `left`, `right`, `foot`; the builder measures them exactly |
| `blackboard.json` | `blackboard`, `chalkboard` | support, text_bearing | read, write, place_on | Phase C6b; machine `blackboard` (display `shown`: strokes on it); the builder gives exact places for its items' ids, `stroke<k>`, `chalk` and `board`; `write_on` writes it |
| `pointer.json` | `pointer` | rigid | pick_up, place, give, throw | Phase C6b; its `handle` (role `grip`) and `tip` (role `tip`); `point` aims it |
| `card.json` | `card`, `playing_card` | rigid, text_bearing | pick_up, place, give, throw, read | Phase C6b; machine `card` (display `face`) |
| `deck.json` | `deck` | rigid, container | pick_up, place, give, produce | Phase C6b; machine `deck` (display `count`); the cards wait in it, hidden, and leave by its `top` (role `outlet`); `deal` deals them |
| `graph.json` | `graph` | rigid, text_bearing | read, pick_up, place | Phase C6b; machine `graph` (display `vertices`, `edges`, `cursor`); the builder gives exact places `v<k>`, `e<k>` and its labels |

A prop type with no file here is a plain rigid prop: it affords
`pick_up`, `place`, `give` and `throw`, and nothing else.

Who reads them (`pam/props_library.py` loads them; it imports no
renderer):

* prop attachments (`pam/prop_states.py`): `"socket"` on an attachment
  to a prop, and `"grip"` on the prop that moves, may name a socket;
* the contact solver (`pam/constraints.py`): the `point` of
  `joint_to_prop` may name a socket;
* the macros (`pam/macros.py`): what a hand takes, where a prop is put,
  where a sitter's hips go, what is opened, drunk from, filled, what a
  hand presses (`control`, Phase C4b) and where what a prop produces
  comes out (`outlet`), what is climbed (`climb`, Phase C4b2) and where
  a notice is posted (`post`);
* the validator (`pam/validate.py`): an action a prop does not afford
  (`not-afforded`), a socket it does not have;
* `trace2blender.py`: an empty on each socket (`socket.<prop>.<name>`).

The format is described at the top of `pam/props_library.py`. A socket
is a place on the prop's bounding box as it is drawn on that frame:
`x` and `y` are fractions of the box's width and height from its center
(the five `point` names `center`, `top`, `bottom`, `left` and `right`
are sockets of every prop). It may move with the prop's state
(`"states": {"open": {...}}`), and between its closed and open places
while an openable prop swings. A builder that draws a moving part can
also give an exact place for a socket (`pam_point`): the box's lid edge,
the book's page edge and the door's handle are measured on the part as
it is drawn, and (Phase C4b) the sockets of the taxi meter, the receipt,
the punch card, the whip and the ribs turn with the prop.

To describe a prop type: write its file here, list its types, and run
`pytest -k macros` (the first test checks every description).
