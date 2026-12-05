# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    practice_photo_auth_per_visit = fields.Boolean(
        string="Photo Authorization at Each Visit",
        help="Required in California: a client's photo may be used in marketing only when "
             "the client authorized it at the visit the photo was taken. Standing "
             "permissions and releases covering all photos stop counting.")

    def write(self, vals):
        turned_on = self.filtered(lambda c: not c.practice_photo_auth_per_visit) \
            if vals.get("practice_photo_auth_per_visit") else self.browse()
        result = super().write(vals)
        if turned_on:
            self.env["practice.photo"].sudo()._revoke_without_visit_auth()
        return result

    def _practice_in_california(self):
        self.ensure_one()
        return self.country_id.code == "US" and self.state_id.code == "CA"


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    practice_photo_auth_per_visit = fields.Boolean(
        related="company_id.practice_photo_auth_per_visit", readonly=False)
