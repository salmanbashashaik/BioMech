import numpy as np
from signal_twin.realism import RealismConfig, RealismInjector


def test_mains_hum_adds_periodic_component():
    cfg = RealismConfig(
        mains_hum_enabled=True,
        baseline_wander_enabled=False,
        electrode_shift_enabled=False,
        dropout_enabled=False,
        fatigue_enabled=False,
    )
    injector = RealismInjector(num_channels=1, sample_rate_hz=1000, config=cfg, seed=0)

    quiet = np.zeros((1000, 1))
    out = injector.apply(quiet, t0=0.0, activation_level=0.0)

    spectrum = np.abs(np.fft.rfft(out[:, 0]))
    freqs = np.fft.rfftfreq(1000, d=1 / 1000)
    hum_bin = np.argmin(np.abs(freqs - 60.0))

    assert spectrum[hum_bin] > np.median(spectrum) * 5


def test_dropout_returns_none_when_triggered():
    cfg = RealismConfig(
        mains_hum_enabled=False,
        baseline_wander_enabled=False,
        electrode_shift_enabled=False,
        dropout_enabled=True,
        dropout_probability=1.0,
        fatigue_enabled=False,
    )
    injector = RealismInjector(num_channels=1, sample_rate_hz=1000, config=cfg, seed=0)

    result = injector.apply(np.zeros((10, 1)), t0=0.0, activation_level=0.0)
    assert result is None


def test_electrode_shift_gain_drifts_within_bounds():
    cfg = RealismConfig(
        mains_hum_enabled=False,
        baseline_wander_enabled=False,
        electrode_shift_enabled=True,
        electrode_shift_magnitude=0.2,
        electrode_shift_period_s=1.0,
        dropout_enabled=False,
        fatigue_enabled=False,
    )
    injector = RealismInjector(num_channels=2, sample_rate_hz=1000, config=cfg, seed=1)

    batch = np.ones((1000, 2))
    for i in range(20):
        injector.apply(batch, t0=i, activation_level=0.0)

    assert np.all(injector._shift_gain >= 0.8)
    assert np.all(injector._shift_gain <= 1.2)


def test_fatigue_reduces_amplitude_over_active_time():
    cfg = RealismConfig(
        mains_hum_enabled=False,
        baseline_wander_enabled=False,
        electrode_shift_enabled=False,
        dropout_enabled=False,
        fatigue_enabled=True,
        fatigue_rate_per_s=0.05,
    )
    injector = RealismInjector(num_channels=1, sample_rate_hz=1000, config=cfg, seed=0)

    batch = np.ones((1000, 1))
    first = injector.apply(batch, t0=0.0, activation_level=1.0)
    for i in range(1, 10):
        result = injector.apply(batch, t0=float(i), activation_level=1.0)

    assert result[0, 0] < first[0, 0]
