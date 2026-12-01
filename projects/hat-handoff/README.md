# Hat hand-off (Phase C2a completion test)

A three-scene test project for the wardrobe (`pam/wardrobe.py`). Bob
wears the "bowler" outfit (a hat, a bow tie and shoes), Alice wears
glasses, and Rex, a dog, wears a collar; all of it is declared by the
cast's `outfit` keys in `pam_sidecar.json`.

| Scene | What happens | Who has the hat at the end |
|---|---|---|
| `scene1` | Bob takes his hat off, walks over and hands it to Alice | held by Alice (`hand_l`) |
| `scene2` | Alice puts it on | worn by Alice (`head_top`) |
| `scene3` | Alice takes it off and puts it on Rex, who trots off | worn by Rex (`head_top`) |

The continuity ledger in `pam_sidecar.json` records, at the end of each
scene, every garment's state, attachment and size. `pam-validate
--project projects/hat-handoff` writes it; playing or tracing the
scenes writes the same entries. `tests/test_wardrobe.py` traces the
three scenes from an empty ledger in a private copy and checks it.
