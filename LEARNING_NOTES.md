# Learning Notes — Wi-Fi CSI Fall Monitor

## Core concepts to master

1. **What CSI is.** For each OFDM subcarrier the receiver estimates a complex
   channel coefficient H(f) = |H|·e^{jφ}. Amplitude |H| and phase φ change
   when a body moves through the multipath field. ESP32 exposes CSI through
   the `esp_wifi` callback; commodity laptops mostly do not.
2. **Why amplitude first, phase later.** Raw phase carries carrier/sampling
   frequency offsets and needs sanitisation (linear detrending across
   subcarriers) before it is usable. Amplitude is robust but discards
   information — the main reason fast sit-downs still confuse this detector.
3. **Multipath fingerprint.** A static room has a characteristic per-subcarrier
   amplitude pattern. A body on the floor is a new static reflector, so the
   fingerprint itself shifts — the `baseline_shift` feature. This is the
   single most fall-specific cue in the current model.
4. **Robust normalisation.** Median/MAD instead of mean/std, and a quiet
   reference window instead of whole-episode statistics, so the event cannot
   contaminate its own scale estimate.
5. **Stillness = variability, not level.** After a fall the signal level can
   stay high (shifted baseline) while variability collapses.
6. **Rare-event metrics.** Accuracy is nearly meaningless when falls are
   rare. Precision (false alarms per week in a real home), recall (missed
   falls) and the per-activity false-alarm breakdown are the honest numbers.
7. **Operating point.** Threshold chosen for max F1 on training data, never
   tuned on the test set. In deployment the threshold is a product decision:
   a missed fall and a 3 a.m. false alarm have very different costs.
8. **Domain gap.** Simulated rooms ≠ real rooms. The held-out-seed split is a
   rehearsal for the real test: train in one home, evaluate in another.

## Design decisions and trade-offs

- **Logistic regression over a neural net:** 9 features, ~500 episodes,
  on-device inference, weights a human can audit. A CNN on raw CSI would
  need orders of magnitude more labelled falls — data nobody should collect
  by actually falling.
- **Rules kept alongside ML:** the rule detector is the interpretable
  baseline and the fallback if the ML model behaves oddly on real data.
- **Median across subcarriers:** some subcarriers sit in a fade and barely
  react; the median makes the motion signal robust to them without needing
  subcarrier selection heuristics.

## Interview questions to be able to answer

1. Why does a fast sit-down look like a fall in CSI amplitude, and what
   extra information (phase, Doppler, a second link) would separate them?
2. How do you normalise CSI when every room has a different baseline?
3. Your recall is 0.74 in simulation. What do you do before trusting this
   near a real person? (Answer shape: real labelled data, per-home
   calibration, conservative threshold + confirmation window, escalation
   logic, clear non-medical-device positioning.)
4. How would you stream this on an ESP32? (Ring buffer, sliding window,
   feature update rate, fixed-point weights, MQTT alert path.)
5. What breaks with two people in the room, a pet, or a fan?

## Next experiments (hardware stage)

1. ESP32 CSI capture: packet rate stability, subcarrier count, AGC effects.
2. 24 h empty-room baseline drift; recalibration strategy.
3. Labelled recordings: 6 activities × 3 rooms × 2 people, mats for falls.
4. Add sanitised phase features; measure the sit-fast false-alarm change.
5. Streaming detector latency budget: alert within 5 s of impact.
