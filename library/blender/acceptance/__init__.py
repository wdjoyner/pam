"""Milestone 11g: independent verification of the Blender animals.

sample.py reads a saved, evaluated scene on every output frame and
stores what it shows.  checks.py holds the limits table of 11g and
compares the samples with the trace replay, the rig manifests and a
contact schedule read from the trace.  faults.py breaks a
scene on purpose, one way at a time.  run.py puts them together.

Nothing here imports the production solvers (quadruped/contract.solve,
quadruped/importer, pam/quadruped_gait, pam/gait) or the checks written
with them (shepard/check, donkey/check, donkey/ride,
tests/quadruped_walk_probe, quadruped/verify_import).  The references
are the trace, trace_replay.Replay, the rig.json manifests read as
plain JSON, and the trace's own record of what each cue asked for.
"""
