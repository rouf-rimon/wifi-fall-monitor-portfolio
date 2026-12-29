"""Wi-Fi CSI/RSSI fall-detection baseline (simulation).

A fall is flagged when signal variance spikes and then goes quiet
(post-fall stillness). Illustrative thresholds - tune on real CSI data.
Not a medical device.
"""


def variance(samples):
    mean = sum(samples) / len(samples)
    return sum((s - mean) ** 2 for s in samples) / len(samples)


def detect_fall(window, spike=8.0, still=0.5):
    half = len(window) // 2
    return variance(window[:half]) > spike and variance(window[half:]) < still


if __name__ == "__main__":
    fall = [0, 6, -6, 7, -7, 5, 0.1, 0.0, 0.1, 0.0, 0.1, 0.0]
    walking = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
    assert detect_fall(fall) and not detect_fall(walking)
    print("fall_detector checks passed")
