# -*- coding: utf-8 -*-
"""Bağlantı Çek Teminat Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_finans import baglanti_ceke_teminat


def execute(filters=None):
    return baglanti_ceke_teminat(filters or {})
