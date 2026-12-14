import numpy as np
from sat_tiles import bilinear, tci_url

def test_bilinear_midpoint():
    img = np.array([[[0, 10], [20, 30]]], dtype=np.float32)
    assert bilinear(img, np.array([.5]), np.array([.5]))[0][0] == 15

def test_tci_url():
    assert tci_url("S2A_35TPF_20250722_0_L2A").endswith("/35/T/PF/2025/7/S2A_35TPF_20250722_0_L2A/TCI.tif")
