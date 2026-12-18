#!/usr/bin/python
import numpy as np

class CCM:
    'Color Correction Matrix'

    def __init__(self, img, ccm):
        self.img = img
        self.ccm = ccm

    def execute(self):
        img_h = self.img.shape[0]
        img_w = self.img.shape[1]
        img_c = self.img.shape[2]
        # FIX: giu 10 bit, cat ve [0, 1023]; ban cu astype(np.uint8) lam gia tri > 255 va < 0 bi quay vong
        rgb = self.img.astype(np.float64)
        ccm_img = np.einsum('ij,hwj->hwi', self.ccm[:, 0:3], rgb) / 1024 + self.ccm[:, 3] / 1024
        self.img = np.clip(np.round(ccm_img), 0, 1023).astype(np.uint16)
        return self.img
