# -*- coding: utf-8 -*-
"""Alacak Yaşlandırma Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_finans import alacak_yaslandirma


def execute(filters=None):
    return alacak_yaslandirma(filters or {})
