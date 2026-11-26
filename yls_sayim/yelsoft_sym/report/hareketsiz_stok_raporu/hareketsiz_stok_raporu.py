# -*- coding: utf-8 -*-
"""Hareketsiz Stok Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_stok import hareketsiz_stok


def execute(filters=None):
    return hareketsiz_stok(filters or {})
