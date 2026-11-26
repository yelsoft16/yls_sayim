# -*- coding: utf-8 -*-
"""Bağlantı Sözleşmeleri Ana Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import baglanti_sozlesme


def execute(filters=None):
    return baglanti_sozlesme(filters or {})
