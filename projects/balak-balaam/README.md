# Balak and Balaam: the PAM project

The five scenes of the short, compiled from the screenplay with
choreography cues (Phase C4b2 of `pam-characters-wardrobe-props_plan.tex`,
test film 2). Since Phase C5a the donkey is the real one, the `donkey`
quadruped build (`library/builds/quadrupeds.json`): a long muzzle that
talks while her bubble shows, long ears with the meter between them, a
mane, hooves and a tufted tail. Since the Draft 3 revisions (Dec 2026)
she carries Balaam off after every visit but the last and brings him
back each morning (Scenes 1 to 4); in Scene 5 the three run off on foot
and she stays. A quadruped turns round only at once (the `body` step's
`facing`): she comes in facing the steps, and each turn to face the
street is hidden on a cut (during the terrace shots in Scene 1, on the
cut back to the wide shot in Scene 2, on the cut to the medium in Scene
3, during the card insert in Scene 5).

| File | What it holds |
|---|---|
| `project.json` | where everything is: the screenplay, the cue file, the sidecar, and the scene files in order |
| `source/script.fountain` | a copy of the screenplay; the authoritative literary version is `shorts/balak-and-balaam/balak-and-balaam.fountain` in `writing-guides`, and `project.json` records the commit it was copied from and its sha256 |
| `cues/animation_cues.json` | the hand-authored choreography, keyed by the beat notes in the screenplay (`[[beat: s03_hoof]]`), what each scene starts and ends with, and which side each character's uncued lines put their bubble |
| `pam_sidecar.json` | the cast (in the stock outfits `king`, `seer`, `palace_guard` and `peasant`, and the associates' tunics; the donkey, `"figure_type": "quadruped", "build": "donkey"`), and the `continuity` block: the props that carry over and the ledger PAM writes |
| `scene1.json` ... `scene5.json` | the scenes, **compiled**: edit the screenplay or the cues, not these |

```bash
# from the repository root
python fountain2pam.py --project projects/balak-balaam          # compile the scenes
python fountain2pam.py --project projects/balak-balaam --check  # are they up to date?
./pam-validate --project projects/balak-balaam                  # all five, in order
./pam-render --script projects/balak-balaam/scene3.json         # one scene
```

## The stage

Left to right, on the floor at y = -2.6: the taxi stand's wall
(`stand_wall`, a `wall` from x = -7.2 to -3.6) with a scroll pinned to
it (`notice`, RACING FORM) and the VIP CHARIOT LOADING sign; the donkey
at x = -2.9, the taxi meter between her ears; the steps (`steps`, eight
treads 0.2 high, the foot at x = -1.24 and the top tread at 0.86); the
terrace (`terrace`, a `wall` from x = 1.0 to 7.2, its top at y = -1.0).
Behind them, three hills (a `prop_array` of `hill` at `depth` -4, so
that everyone on the terrace stands in front of them), the 21 altars on
them (`altars`, a `prop_array` with smoke, seven a day), and the
livestock pen with its bulls and rams (`bulls`, `rams`: two `herd`s of
the `bull` and `ram` builds, 21 each in three rows, fewer each day). A sandy plain and a band of ground (`backdrop`s) are behind
everything.

On the terrace (a person's offset y 1.6): Guard 2 at x = 3.7, Balak
pacing between x = 4.25 and 5.3, Guard 1 at x = 6.4. Each morning the
donkey trots in from the left with Balaam on her back (`ride_to`),
Kemuel and Zophar walking behind, and stops at the foot of the steps;
he drops off (`dismount`), and the three climb the steps one after
another (`climb`, three steps of one timed block) and stand at x = 2.4
(Balaam), 1.7 (Kemuel) and on the top tread (Zophar). In Scenes 1, 2
and 4 they go down the steps, the associates walk on past her, Balaam
mounts (`mount`) and she carries him off to the left. Scene 3, the
morning of Day 3, leaves the three at the top of the steps (Balaam just
onto the terrace at x = 1.55, Kemuel on the top tread, Zophar on the
seventh), out of the medium shot on the donkey, her wall and the pen, and Scene
4, CONTINUOUS, starts them there. (In Scene 4, where
Balaam raises a finger and the associates stagger after him as he turns
to go, Balaam stands at 2.8, Guard 2 at 3.95, and Balak paces back to 4.6.) (Phase C5a spaced them
out: before, Zophar and Kemuel stood head to head, and Balaam next to
Guard 2; `tests/test_c4b2.py` now checks that nobody on the terrace
crowds anybody else.) In Scene 3 a street crowd (a `crowd`) stands at
the left, where the pedestrians come from; in
Scene 5 the peasants stand a little farther back (y 0.12, behind the
donkey and whoever is at the foot of the steps) at x = -2.3, -1.7 and
-1.1, a crowd of them behind, Guard 1 on the third tread (-0.54) and
Guard 2 at the top until, as the three come up, he goes past the king to
the far post (x = 6.3, where Guard 1 stands on the other days); when the
three bolt down, they pull up behind the donkey (-1.95, -1.45, -0.95)
while Guard 1 runs past them into their path, then run on past her and
off; Guard 1 brings the sandal back to x = 3.55.

The scale of the cast is the screenplay's times about 0.475 (Balak
0.31, Balaam and the guards 0.38, Zophar and Kemuel 0.45, the donkey
0.285), so that the terrace and the street fit one wide shot (it was
first chosen so that a human could ride the placeholder dog, which could
not be scaled up). The script's `CHARACTER` lines keep their numbers;
the donkey's is `build=donkey scale=0.60`.

## The scenes

| Beat | What is acted |
|---|---|
| `s01_terrace`, `s01_rides_in` | the terrace held; Balaam rides in on the donkey from the left (mounted off stage) and she stops at the foot of the steps, the meter ticking |
| `s01_dismounts` | he drops off and pats her neck twice (a hand held on her neck) |
| `s01_balak_paces`, `s01_climbs_steps` | Balak paces; Balaam climbs, Kemuel and Zophar walk in and climb after him; Balaam bows low |
| `s01_tablet`, `s01_first_hill` | the tablet and stylus from his sash; he turns and points up at the first hill |
| `s01_napkin`, `s01_napkin_away` | Zophar's hand to his mouth; Kemuel ties his napkin on (`put_on`, from his sash; NAPKIN printed on it, the garment's `text`); Balaam jabs an elbow back, and Kemuel keeps it on; after Balak's "Okay. This is important." (a medium on Kemuel and Balak) it comes off (`take_off`) and into the sash; off camera, the donkey turns round (`body`, `facing` left) |
| `s01_backs_down` | a bow; the associates go down, Balaam backs down after them still facing the king (`climb`, backward); the associates walk on past the donkey, he mounts her (`mount`) and she carries him off to the left (`ride_to`), the associates behind |
| `s02_opening`, `s02_rides_in` | seven altars smoke; the pen is thinner; the stand is empty; she trots in with Balaam, the associates behind, and he drops off (`dismount`) |
| `s02_climbs_steps`, `s02_splinter` | the three climb again, the associates rounder; Zophar picks his teeth with a splinter |
| `s02_looks_at_altars`, `s02_points` | Balak looks up at the smoking hill; Balaam lifts a finger toward the second hill |
| `s02_see_you`, `s02_leave` | (the cut back to the wide shot, after the medium on Balak: she has turned round) the line; down the steps, and she carries him off, Balak yelling "Get me that curse, Goddammit!" after them (the line's beat, `s02_goddammit`, is in this cue) |
| `s03_rides_in`, `s03_pedestrians` | (a wide shot, the morning of Day 3: fourteen altars) she trots in with Balaam, he drops off, and the three start up the steps; (the medium shot on the donkey: she has turned round on the cut) she reads; two pedestrians pass behind her; off camera Guard 1 walks to the top of the steps |
| `s03_whip`, `s03_steps_up` | Guard 1 comes down the steps and flicks his whip at her rump; she starts; he steps right up beside her (under her neck, by her forefoot) and faces her |
| `s03_looks_down`, `s03_whisper`, `s03_hoof` | she looks down at his foot, leans in, whispers (her muzzle moving), and lifts a forefoot over his toes (`hoof_over`, kept there) |
| `s03_backs_off`, `s03_back_up`, `s03_ding` | he snatches his foot up (the hoof is let go) and backs away still facing her (`climb` on the level, backward), then turns and climbs back up the steps; the meter dings and she reads on (off camera he goes back to his post) |
| `s04_opening`, `s04_climbs_steps` | CONTINUOUS: fourteen altars, a ding; Balak paces fast; Balaam, just up on the terrace, goes to his place and the associates, fatter, finish the climb |
| `s04_stomp` | Balak stomps; his crown drops over his eyes (`over_eyes`) and he shoves it back up, crooked |
| `s04_pinch`, `s04_turns_to_go`, `s04_ritual` | a finger raised; Balaam turns to the steps and the associates sag; he turns back to say the ritual protocol |
| `s04_belly`, `s04_seam` | Balaam presents his associates; Kemuel pats his belly; the seam pops (the tunic `split`) and Zophar steps in front of him |
| `s04_notch` | (the medium shot on the guards) they look at each other across the king; Guard 1's belt goes in one notch |
| `s04_see_you`, `s04_leave` | the line and a bow; down the steps, and she carries him off |
| `s05_tumbleweed`, `s05_peasants` | twenty-one altars; a tumbleweed rolls through the empty pen; the peasants reach up the steps, the crowd behind them raising its arms one after another (`crowd`, display `reach`), and the gaunt guards shoo them back; Balak paces |
| `s05_rides_in`, `s05_climbs_steps`, `s05_napkin_seam` | she trots in with Balaam and he drops off; the three come up, the associates waddling (`frames_step` 8), carrying their ribs; (an insert on the napkin) his napkin, NAPKIN printed on it, holds his seam |
| `s05_twitch`, `s05_presents_card`, `s05_card_insert` | Balak's head jerks; the punch card from Balaam's sash with a flourish, and Balak snatches it (`give`) and holds it up in front of him (a hand held on a point); the insert on the card (three punched, FREE CURSE! under the tenth: the card's `free`, drawn over the figures: `front`); off camera, the donkey turns round |
| `s05_yanks_sandal`, `s05_hurls_sandal` | the card comes down (`release`); Balak takes off one sandal (`take_off`, one of the pair), hops, cocks his arm and throws it past Balaam's head (he flinches) to the foot of the steps |
| `s05_bolts` | the three run down the steps (`climb`, gait run) |
| `s05_guard_path`, `s05_leaps_aside` | the three pull up behind the donkey; Guard 1 runs down past them and steps into their path; she looks at his feet; he leaps up onto the taxi stand's wall |
| `s05_runs_past`, `s05_calling_back` | on foot, straight past her and off down the road (`run_to`); the line over Balaam's shoulder; gone |
| `s05_receipt` | she watches them go, tosses her head (down, then up) and the meter's flag snaps down (its state `stopped`); the receipt shoots out and flies to the terrace (`produce`), onto Balak's face, off screen; she says "Bill it to Moab." |
| `s05_receipt_face` | (the medium shot on Balak) the receipt on his face; he peels it off, stares, and hops on his bare foot, waving it and the card |
| `s05_retrieves_sandal` | Guard 1 hops down, picks up the sandal (`pick_up`), runs up the steps and holds it out; he looks at the receipt |
| `s05_scream`, `s05_fade_out` | the scream (a bubble), arms up; the frame fades to black |

## Continuity

`pam_sidecar.json`'s continuity block carries the wall and its notice,
the meter and the receipt waiting inside it, the punch card in Balaam's
sash, the tablet and stylus, the altars, the bulls and the rams, and the
garments of every outfit. The ledger the scenes write says, scene by
scene: the altars 0, 7, 14, 14, 21; the bulls and rams 21, 14, 7, 7, 0;
the fare climbing and the shekel turning over with each ding; the meter
stopped after Scene 5; Balak's crown crooked from Scene 3; Kemuel's
seam split from Scene 4 (his napkin on it in Scene 5); Guard 1's belt one
notch in from Scene 4; the card in Balak's hand at the end. Bodies are
set at the start of each scene (`reshape`): the associates 1.1, 1.25,
1.5, 1.5, 1.9 round, the guards gaunt (0.72) in Scene 5.

The staging the screenplay leaves open (Balaam climbing the steps, the
donkey reading a scroll with no hands, the associates following, the
sandal's landing, Guard 1 on the wall) is proposed for the script in a
`writing-guides` pull request, with the beat notes and the `CAMERA`
margins; `source/script.fountain` is a copy of that proposal.
