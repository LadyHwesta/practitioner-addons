# -*- coding: utf-8 -*-
from datetime import datetime

import pytz

from odoo import api, fields, models


class ClientTreatmentSession(models.Model):
    _inherit = "practice.session"

    photo_ids = fields.One2many("practice.photo", "session_id", string="Photo Sharing")
    clinical_note_ids = fields.One2many("practice.note", "session_id",
                                        string="Note Entries")
    photo_release_ids = fields.One2many(
        "practice.consent", "session_id", string="Photo Authorizations",
        domain=[("consent_type", "=", "photo_release")])
    company_photo_auth_per_visit = fields.Boolean(
        compute="_compute_company_photo_auth_per_visit")
    photo_auth_ok = fields.Boolean(
        string="Photos Authorized for Marketing", compute="_compute_photo_auth_ok",
        help="The client signed a photo release at this visit: its photos may be used in "
             "marketing (except any the client withdraws).")

    @api.depends("photo_release_ids.signed", "photo_release_ids.consent_type")
    def _compute_photo_auth_ok(self):
        for session in self:
            session.photo_auth_ok = any(
                c._is_valid_photo_release() for c in session.photo_release_ids)

    def _compute_company_photo_auth_per_visit(self):
        self.company_photo_auth_per_visit = self.env.company.practice_photo_auth_per_visit

    def action_record_photo_auth(self):
        """Staff: record the photo release the client signed at this visit."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window", "res_model": "practice.visit.photo.auth.wizard",
            "view_mode": "form", "target": "new",
            "name": self.env._("Photo Authorization"),
            "context": {"default_session_id": self.id},
        }

    def _authorize_photos(self, signature_method, notes=False):
        """Record a signed photo release for this visit: its photos (and any
        added to it later) may be used in marketing."""
        self.ensure_one()
        consent = self.env["practice.consent"].sudo().create({
            "plan_id": self.plan_id.id, "session_id": self.id,
            "consent_type": "photo_release", "signed": True,
            "date": self._local_date(), "signature_method": signature_method,
            "notes": notes or False,
        })
        self.sudo().message_post(body=self.env._(
            "Photo authorization recorded for this visit (%(how)s).", how=signature_method))
        return consent

    def _local_date(self):
        """The visit's date as the practice reads it (the company's time zone)."""
        self.ensure_one()
        tz = pytz.timezone(self.env.company.partner_id.tz or self.env.user.tz or "UTC")
        return pytz.utc.localize(self.date).astimezone(tz).date()

    def _is_today(self):
        tz = pytz.timezone(self.env.company.partner_id.tz or self.env.user.tz or "UTC")
        return self._local_date() == datetime.now(tz).date()

    @api.model_create_multi
    def create(self, vals_list):
        sessions = super().create(vals_list)
        sessions._sync_practice_photos()
        return sessions

    def write(self, vals):
        result = super().write(vals)
        if {"before_photo_ids", "after_photo_ids"} & set(vals):
            self._sync_practice_photos()
        return result

    def _sync_practice_photos(self):
        """One practice.photo per before/after photo: added with the photo,
        removed with it."""
        Photo = self.env["practice.photo"].sudo()
        for session in self:
            wanted = {(a.id, "before") for a in session.before_photo_ids} | {
                (a.id, "after") for a in session.after_photo_ids}
            existing = {(p.attachment_id.id, p.kind): p for p in session.sudo().photo_ids}
            for key in wanted - set(existing):
                Photo.create({"session_id": session.id, "attachment_id": key[0],
                              "kind": key[1]})
            for key in set(existing) - wanted:
                existing[key].unlink()
