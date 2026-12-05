# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ClientConsent(models.Model):
    _inherit = "practice.consent"

    covers_all_photos = fields.Boolean(
        string="Covers All Photos", tracking=True,
        help="This signed release covers all of the client's photos, including ones "
             "taken later: each gets marketing permission without attaching the release "
             "photo by photo. A photo the client withdraws in their portal stays "
             "withdrawn. Doesn't count when photo authorization at each visit is on.")
    session_id = fields.Many2one(
        "practice.session", string="Visit", index=True, ondelete="set null", tracking=True,
        domain="[('plan_id', '=', plan_id)]",
        help="A photo release given at one visit: it covers that visit's photos, "
             "including ones added to the visit later, and no others.")
    photo_ids = fields.One2many("practice.photo", "marketing_consent_id",
                                string="Photos Covered")
    photo_count = fields.Integer(compute="_compute_photo_count")

    @api.depends("photo_ids")
    def _compute_photo_count(self):
        for consent in self:
            consent.photo_count = len(consent.photo_ids)

    def _is_valid_photo_release(self):
        self.ensure_one()
        return self.consent_type == "photo_release" and self.signed

    def _covers_photo(self, photo):
        """Whether this release may grant marketing permission for `photo`: a
        visit's release covers only that visit's photos; with photo
        authorization at each visit, a release not tied to the photo's visit
        covers nothing."""
        self.ensure_one()
        if self.session_id:
            return photo.session_id == self.session_id
        return not self.env["practice.photo"]._per_visit_rule()

    @api.model_create_multi
    def create(self, vals_list):
        consents = super().create(vals_list)
        consents._apply_to_all_photos()
        return consents

    def write(self, vals):
        result = super().write(vals)
        if {"signed", "consent_type", "covers_all_photos", "session_id"} & set(vals):
            # No longer a valid release: the photos it covered lose permission.
            for consent in self.filtered(lambda c: not c._is_valid_photo_release()):
                consent.photo_ids._release_withdrawn()
            for consent in self.filtered(lambda c: c._is_valid_photo_release()):
                # Narrowed (no longer all photos, or moved to another visit).
                consent.photo_ids.filtered(
                    lambda p: not consent._covers_photo(p)
                    or (not consent.covers_all_photos and not consent.session_id
                        and "covers_all_photos" in vals))._release_withdrawn()
                # Newly valid: photos it was already attached to gain permission.
                consent.photo_ids._attach_release(consent)
            self._apply_to_all_photos()
        return result

    def unlink(self):
        self.photo_ids._release_withdrawn()
        return super().unlink()

    def _apply_to_all_photos(self):
        """A visit's release covers that visit's photos; a release covering all
        photos covers every photo of the client (unless photo authorization at
        each visit is on)."""
        Photo = self.env["practice.photo"]
        for consent in self.filtered(lambda c: c._is_valid_photo_release()):
            if consent.session_id:
                photos = Photo.search([("session_id", "=", consent.session_id.id)])
            elif consent.covers_all_photos and not Photo._per_visit_rule():
                photos = Photo.search([("partner_id", "=", consent.partner_id.id)])
            else:
                continue
            photos._attach_release(consent)

    def action_view_covered_photos(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "practice_client_portal.action_practice_photo")
        action["domain"] = [("marketing_consent_id", "=", self.id)]
        return action
