import numpy as np
import pytest
from xtrust.domain.research_signal import spectral_profile, coherence_profile

@pytest.mark.parametrize('n',[100,101])
def test_fft_amplitude(n):
    x=3*np.sin(2*np.pi*10*np.arange(n)/n)+5
    r=spectral_profile(x,n)
    assert r['dominant_frequency_hz']==pytest.approx(10)
    assert r['fft_amplitude'][10]==pytest.approx(3)

def test_welch_density():
    x=np.sin(2*np.pi*16*np.arange(1024)/128)
    r=spectral_profile(x,128,256)
    assert sum(r['welch_psd'])*.5==pytest.approx(.5)

def test_constant():
    assert spectral_profile([2]*8,1)['dominant_frequency_hz'] is None

@pytest.mark.parametrize('x,fs',[([1,2],1),([1,2,3,float('nan')],1),([1,2,3,4],0)])
def test_invalid(x,fs):
    with pytest.raises(ValueError): spectral_profile(x,fs)

def test_coherence():
    x=np.random.default_rng(42).normal(size=1024)
    r=coherence_profile(x,2*x,100,128)
    assert np.allclose(r['coherence'],1)

def test_coherence_reject_single_segment():
    with pytest.raises(ValueError): coherence_profile(np.arange(10),np.arange(10),1,10)

from xtrust.domain.research_signal import time_frequency_profile, paired_snr

@pytest.mark.parametrize('n',[64,65])
def test_stft_amplitude(n):
    x=2*np.sin(2*np.pi*8*np.arange(n*3)/n)
    r=time_frequency_profile(x,n,n,0)
    assert np.allclose(np.asarray(r['amplitude'])[8],2)
    assert r['time_seconds']==pytest.approx([.5,1.5,2.5])

@pytest.mark.parametrize('overlap',[-1,64,1.5])
def test_stft_invalid_overlap(overlap):
    with pytest.raises(ValueError): time_frequency_profile(np.ones(128),128,64,overlap)

def test_stft_resource_limit():
    with pytest.raises(ValueError): time_frequency_profile(np.ones(10000),100,1024,1023)

def test_paired_snr():
    assert paired_snr([1,-1],[1.1,-.9])['snr_db']==pytest.approx(20)
    assert paired_snr([1,-1],[1,-1])['noise_free']
    assert paired_snr([1,-1],[1,-1])['snr_db'] is None

def test_paired_snr_zero_reference():
    with pytest.raises(ValueError): paired_snr([0,0],[1,1])
