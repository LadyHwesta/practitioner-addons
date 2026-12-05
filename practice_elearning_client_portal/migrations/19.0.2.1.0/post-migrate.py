# -*- coding: utf-8 -*-
from odoo import SUPERUSER_ID, api
from odoo.tools import convert_file


def migrate(cr, version):
    """The course now covers photo authorization at each visit (a lesson and a
    quiz question). Course data is noupdate: reload it so installed courses
    get them."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    convert_file(
        env, "practice_elearning_client_portal", "data/slide_channel_data.xml", {},
        mode="init", noupdate=True)
