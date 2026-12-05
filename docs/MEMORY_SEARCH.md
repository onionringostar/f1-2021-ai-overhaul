# Runtime memory search for the global AI settings (Phase 1)

Why: the executable reads ~200 named AI settings (ai.heat_vision_settings.*, overtake.*, blocking.*,
alongside.*, collision_assistance.*), but their values sit inside encrypted game.dat. Once the game has
loaded them they are plain numbers in memory.

Plan (offline single-player only):
1. Start a Grand Prix session and sit in the garage so all AI config is loaded.
2. Dump the game process memory (read-only) and search for the setting names as text. Configs loaded
   from XML usually keep name strings next to, or pointing at, their float values.
3. Record the address pattern for a few known keys and read their floats.
4. Change one value live (e.g. ai.heat_vision_settings.vehicle_awareness_time), run a test race with the
   race logger, and compare against stock. Restarting the game reverts everything.
5. If values prove effective, make the change persistent with a small loader that applies them at
   startup (keeps game files untouched).

Needs: the game running on the user's PC, plus a Remote Control session or Cheat Engine on Windows.
