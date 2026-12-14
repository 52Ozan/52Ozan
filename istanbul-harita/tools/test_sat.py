import numpy as np
from sat_tiles import bilinear, tci_url

def test_bilinear_midpoint():
    img = np.array([[[0, 10], [20, 30]]], dtype=np.float32)
    assert bilinear(img, np.array([.5]), np.array([.5]))[0][0] == 15

def test_tci_url():
    assert tci_url("S2A_35TPF_20250722_0_L2A").endswith("/35/T/PF/2025/7/S2A_35TPF_20250722_0_L2A/TCI.tif")

def test_sea_blend_keeps_detail_and_evens_open_sea():
    from sat_tiles import sea_blend, SEA
    rng = np.random.default_rng(1)
    n = 200
    arr = np.full((n, n, 3), 60.0); arr[:, n // 2:] += 40          # a "detector stripe" step
    arr += rng.normal(0, 3, arr.shape)                              # waves
    sea = np.ones((n, n), bool)
    far = np.full((n, n), 10000.0)                                  # all open sea
    out = sea_blend(arr, sea, far, mpp=10)
    left, right = out[50:150, 20:60].mean((0, 1)), out[50:150, 140:180].mean((0, 1))
    assert np.abs(left - right).max() < 4                           # stripe gone
    assert np.abs(left - np.array(SEA)).max() < 4                   # open sea takes the even tone
    assert out[50:150, 20:60].std() > 1.5                           # texture kept
    near = np.zeros((n, n))
    assert np.abs(sea_blend(arr, sea, near, mpp=10) - arr).max() < 1e-6   # at the coast: the real image
