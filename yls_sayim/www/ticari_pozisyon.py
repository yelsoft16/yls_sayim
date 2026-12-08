# -*- coding: utf-8 -*-
"""Ticari Pozisyon dashboard rotası (/ticari-pozisyon) — oturum + rol kontrolü."""
import os

import frappe

from yls_sayim import ticari

no_cache = 1

ASSET_FILES = (
    "public/css/ticari.css",
    "public/js/ticari-engine.js",
    "public/js/ticari-app.js",
    "public/js/vendor/chart.umd.min.js",
    "public/js/vendor/xlsx.full.min.js",
)


def get_context(context):
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/ticari-pozisyon"
        raise frappe.Redirect
    ticari.assert_role()

    app_path = frappe.get_app_path("yls_sayim")
    context.asset_v = max(int(os.path.getmtime(os.path.join(app_path, f))) for f in ASSET_FILES)
    context.title = "Furisan · Ticari Pozisyon"
    return context
