# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError

METHODS = [
    ("paper", "Signed a paper form at the visit"),
    ("device", "Signed on a tablet or phone at the visit"),
    ("other", "Other"),
]


class VisitPhotoAuthWizard(models.TransientModel):
    """Record the photo release a client signed at a visit."""
    _name = "practice.visit.photo.auth.wizard"
    _description = "Record a Visit's Photo Authorization"

    session_id = fields.Many2one("practice.session", string="Visit", required=True,
                                 readonly=True)
    partner_id = fields.Many2one(related="session_id.partner_id")
    form_body = fields.Html(compute="_compute_form_body", string="Wording Signed")
    method = fields.Selection(METHODS, string="How It Was Signed", required=True,
                              default="paper")
    method_other = fields.Char(string="Describe")
    notes = fields.Text()

    @api.depends("session_id")
    def _compute_form_body(self):
        form = self.env["practice.consent.form"].search([("kind", "=", "photo_release")], limit=1)
        for wizard in self:
            wizard.form_body = form.body

    def action_record(self):
        self.ensure_one()
        if self.session_id.photo_auth_ok:
            raise UserError(self.env._("This visit already has a photo authorization."))
        if self.method == "other" and not (self.method_other or "").strip():
            raise UserError(self.env._("Describe how the client signed."))
        how = (self.method_other or "").strip() if self.method == "other" else dict(
            METHODS)[self.method]
        self.session_id._authorize_photos(how, self.notes)
        return {"type": "ir.actions.act_window_close"}
