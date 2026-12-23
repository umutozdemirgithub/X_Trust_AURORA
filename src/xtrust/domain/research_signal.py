"""Deterministic, uniformly sampled real-signal diagnostics; supplied data only."""
import numpy as np
from scipy import signal


def spectral_profile(values, sampling_hz, segment_length=None):
    x = np.asarray(values, dtype=float)
    fs = float(sampling_hz)
    if x.ndim != 1 or len(x) < 4 or not np.isfinite(x).all() or not np.isfinite(fs) or fs <= 0:
        raise ValueError('Expected at least four finite uniformly sampled observations and positive sampling frequency')
    n = len(x)
    if segment_length is not None and (isinstance(segment_length, bool) or not isinstance(segment_length, (int, np.integer)) or not 4 <= segment_length <= n):
        raise ValueError('Segment length must be an integer between 4 and sample count')
    seg = min(n, 256) if segment_length is None else int(segment_length)
    centered = x - x.mean()
    f = np.fft.rfftfreq(n, 1/fs)
    amplitude = np.abs(np.fft.rfft(centered))/n
    amplitude[1:-1 if n % 2 == 0 else None] *= 2
    pf, psd = signal.welch(x, fs=fs, window='hann', nperseg=seg, noverlap=seg//2, detrend='constant', scaling='density')
    return {'n': n, 'sampling_hz': fs, 'fft_frequency_hz': f.tolist(), 'fft_amplitude': amplitude.tolist(), 'welch_frequency_hz': pf.tolist(), 'welch_psd': psd.tolist(), 'segment_length': seg, 'dominant_frequency_hz': float(f[1+np.argmax(amplitude[1:])]) if np.any(amplitude[1:] > 0) else None, 'limitations': ['Uniform sampling required; timestamps are not inferred', 'DC removed; Welch density in squared input units per Hz', 'Frequency resolution depends on record and segment length']}


def coherence_profile(first, second, sampling_hz, segment_length):
    a, b = np.asarray(first, dtype=float), np.asarray(second, dtype=float)
    fs = float(sampling_hz)
    if a.ndim != 1 or a.shape != b.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or not np.isfinite(fs) or fs <= 0:
        raise ValueError('Expected paired finite uniformly sampled signals and positive sampling frequency')
    if isinstance(segment_length, bool) or not isinstance(segment_length, (int, np.integer)) or not 4 <= segment_length <= len(a)//2:
        raise ValueError('At least two full segments required')
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        raise ValueError('Coherence undefined for constant signals')
    f, c = signal.coherence(a, b, fs=fs, nperseg=segment_length, noverlap=segment_length//2)
    return {'frequency_hz': f.tolist(), 'coherence': [float(v) if np.isfinite(v) else None for v in c], 'segment_length': int(segment_length), 'limitations': ['Undefined spectral bins reported as null', 'Coherence does not imply causation']}


def time_frequency_profile(values, sampling_hz, segment_length=64, overlap=None):
    """One-sided STFT amplitude; no boundary padding or implicit resampling."""
    x = np.asarray(values, dtype=float)
    fs = float(sampling_hz)
    if x.ndim != 1 or not np.isfinite(x).all() or not np.isfinite(fs) or fs <= 0:
        raise ValueError('Expected finite real signal and positive sampling frequency')
    if isinstance(segment_length, bool) or not isinstance(segment_length, (int, np.integer)) or not 4 <= segment_length <= len(x):
        raise ValueError('Invalid segment length')
    overlap = segment_length // 2 if overlap is None else overlap
    if isinstance(overlap, bool) or not isinstance(overlap, (int, np.integer)) or not 0 <= overlap < segment_length:
        raise ValueError('Invalid overlap')
    if (segment_length//2+1)*(1+(len(x)-segment_length)//(segment_length-overlap)) > 2_000_000:
        raise ValueError('STFT output exceeds two million cells')
    f, t, z = signal.stft(x, fs=fs, window='hann', nperseg=segment_length, noverlap=overlap, boundary=None, padded=False, scaling='spectrum')
    a = np.abs(z)
    a[1:-1 if segment_length % 2 == 0 else None] *= 2
    return {'frequency_hz': f.tolist(), 'time_seconds': t.tolist(), 'amplitude': a.tolist(), 'segment_length': int(segment_length), 'overlap': int(overlap), 'limitations': ['Uniform sampling required', 'Hann window; no padding; incomplete final segment omitted', 'Rows are frequency bins; columns are segment centers']}


def paired_snr(reference, observed):
    """Power ratio against a known aligned clean reference, not blind SNR."""
    a, b = np.asarray(reference, dtype=float), np.asarray(observed, dtype=float)
    if a.ndim != 1 or a.shape != b.shape or not a.size or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Expected aligned finite nonempty signals')
    scale = max(float(np.max(np.abs(a))), float(np.max(np.abs(b))))
    if scale == 0:
        raise ValueError('Zero reference power')
    a, b = a/scale, b/scale
    p, q = float(np.mean(a*a)), float(np.mean((b-a)**2))
    if p == 0:
        raise ValueError('Zero reference power')
    return {'snr_db': 10*(np.log10(p)-np.log10(q)) if q else None, 'noise_free': q == 0, 'limitations': ['Requires aligned clean reference; all residual energy counted as error']}
