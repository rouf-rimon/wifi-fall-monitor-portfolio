# Wi-Fi CSI Fall Monitor

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Tests](https://img.shields.io/badge/tests-10%2F10%20passing-brightgreen)
![Status](https://img.shields.io/badge/status-simulation%20%2B%20hardware--ready-orange)
![Hardware](https://img.shields.io/badge/target-ESP32%20CSI-lightgrey)

**Camera-free fall detection from Wi-Fi Channel State Information (CSI)** —
developed and benchmarked in simulation first, with a concrete ESP32
hardware plan, so every design decision is testable before a single board
is flashed.

> **Honest status.** Everything measured in this repository today comes
> from a physics-motivated simulator (`src/csi_sim.py`), not from measured
> radio data. This is an engineering prototype, **not a medical device**,
> and no real-world detection accuracy is claimed. The point of the
> simulation stage is to find the failure modes cheaply — and it did
> (see *What did not work*).

![Simulated fall vs fast sit-down](data/results.png)

## Why CSI?

A camera in a bedroom or bathroom is a non-starter for most people; a
wearable only works if it is worn and charged. Wi-Fi CSI — the per-subcarrier
amplitude/phase the radio already estimates to equalise the channel — reacts
to body movement through walls of furniture, in the dark, with no image ever
formed. The engineering problem is turning that noisy multipath signal into a
decision you would trust at 3 a.m.: *was that a fall, or did someone just sit
down fast?*

## Approach

```
CSI amplitude (30 subcarriers, 100 Hz)
        │
        ▼
Quiet-reference normalisation   per-subcarrier median/MAD from a 1.5 s
        │                       calibration window (the fall must not be
        │                       allowed to inflate its own scale estimate)
        ▼
Robust motion signal            median across subcarriers — faded
        │                       subcarriers cannot dominate
        ▼
9 interpretable features        peak, derivative, burst width, post-event
        │                       stillness (variability, not level), baseline
        │                       multipath shift, spectral centroid, …
        ├──────────────► Rule detector   transparent baseline:
        │                                strong + fast + still afterwards
        └──────────────► Logistic regression (NumPy, ESP32-portable,
                         weights exported to data/results.json)
```

Two detectors share one feature extractor so they can be compared fairly —
and so the ML model has to *earn* its place against rules a human can read.

## Results (simulated, held-out rooms)

Train and test sets use different simulator seeds: different room multipath
fingerprints, subject scales and noise levels — the closest simulation
analogue of "a different home". 540 train / 420 test episodes across six
activities (empty, sitting, walking, bend, fast sit-down, fall).

| Detector | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|
| Rule baseline | 0.61 | 0.83 | 0.70 | 0.88 |
| Logistic regression | **0.78** | 0.74 | **0.76** | **0.92** |

False alarms by activity (ML detector, 70 episodes each): empty 0, walking 0,
bend 0, sitting 1, **fast sit-down 14** — the honest headline of this project.
A fast sit-down is a strong transient followed by stillness, exactly the fall
signature; separating the two is where real CSI data and phase information
will have to do the work.

## What did not work

- **Whole-episode normalisation** let the fall inflate its own scale
  estimate and shrink its signature. Fixed with a quiet-reference
  calibration window.
- **Post-event "stillness" as signal level** failed after modelling the
  static multipath shift of a body on the floor: the level stays high while
  the person lies still. Stillness is now measured as *variability*.
- **A 0.5 decision threshold** was wrong for a rare event; the operating
  point is selected for max F1 on the training set and exported with the
  weights.

## Run it

```bash
pip install -r requirements.txt
python src/evaluate.py                    # benchmark + chart + weights
python -m unittest discover -s tests -v   # 10 tests
```

## Hardware plan (next stage)

| Item | Choice | Why |
|---|---|---|
| Radio | ESP32 (CSI via `esp_wifi` CSI callback) | Cheap, documented CSI access, 30+ subcarriers |
| Link | Dedicated AP ↔ ESP32, fixed channel, 100 Hz ping | Controlled packet rate = controlled sample rate |
| Compute | On-device features + logistic model | 9 features, 10 weights — no cloud, no raw CSI leaves the room |
| Alert | MQTT → local hub | Integrates with the Smart Energy Monitor pipeline |

Bring-up checklist: CSI capture sanity (subcarrier count, packet loss),
empty-room baseline stability over 24 h, labelled activity recordings,
then re-train on real data and report the simulation-to-real gap honestly.

## Limitations

- Simulator amplitudes are arbitrary units; only relative variation matters.
- No phase information yet — phase is where much of the published CSI
  fall-detection performance comes from.
- One person, one room, line-of-sight-ish geometry assumed.
- Detection latency is episode-level in this stage; streaming detection
  with a sliding window is the hardware-stage design.

## Repository layout

```
src/csi_sim.py     CSI amplitude simulator (room, subject, activity models)
src/detector.py    feature extraction + rule & logistic detectors
src/evaluate.py    held-out benchmark, chart, exported weights
tests/             10 unit tests (simulator, features, both detectors)
data/results.json  full metrics + firmware-ready weights
docs/              hardware bring-up plan
LEARNING_NOTES.md  concepts, derivations, interview questions
```

*Part of a flagship electrical-engineering portfolio: embedded systems,
power electronics, automation, robotics and edge AI — simulation first,
measured hardware next, honest numbers throughout.*
