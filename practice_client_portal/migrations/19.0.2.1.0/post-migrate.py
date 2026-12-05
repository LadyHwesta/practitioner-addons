# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, api

from odoo.addons.practice_client_portal.hooks import enable_for_california


def migrate(cr, version):
    """Practices in California get photo authorization at each visit, which
    also ends permission on photos whose visit has no authorization."""
    enable_for_california(api.Environment(cr, SUPERUSER_ID, {}))
