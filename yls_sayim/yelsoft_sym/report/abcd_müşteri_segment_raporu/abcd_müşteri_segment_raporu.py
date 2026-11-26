# -*- coding: utf-8 -*-
"""ABCD Müşteri Segment Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import abcd_segment


def execute(filters=None):
    return abcd_segment(filters or {})
