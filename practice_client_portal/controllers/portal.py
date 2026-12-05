# -*- coding: utf-8 -*-
import base64

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class ClientRecordsPortal(CustomerPortal):
    """My Records: a client's shared notes and shared photos, and their
    marketing permission per photo. Everything is looked up by the signed-in
    client, never by an id alone."""

    def _client(self):
        return request.env.user.partner_id

    def _shared_notes(self):
        return request.env["practice.note"].sudo().search([
            ("partner_id", "=", self._client().id), ("visibility", "=", "client")])

    def _shared_photos(self):
        return request.env["practice.photo"].sudo().search([
            ("partner_id", "=", self._client().id), ("shared_with_client", "=", True)])

    def _my_photo(self, photo_id):
        photo = request.env["practice.photo"].sudo().browse(int(photo_id)).exists()
        if not photo or photo.partner_id != self._client() or not photo.shared_with_client:
            return None
        return photo

    def _visits_to_authorize(self):
        """With photo authorization at each visit: today's visits that have
        photos and no authorization yet, which the client may authorize
        themselves while they're at the visit."""
        if not request.env["practice.photo"].sudo()._per_visit_rule():
            return request.env["practice.session"]
        sessions = request.env["practice.session"].sudo().search([
            ("partner_id", "=", self._client().id), ("photo_ids", "!=", False)])
        return sessions.filtered(lambda s: s._is_today() and not s.photo_auth_ok)

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "client_record_count" in counters:
            values["client_record_count"] = (
                len(self._shared_notes()) + len(self._shared_photos()))
        return values

    @http.route(["/my/records"], type="http", auth="user", website=True)
    def my_records(self, **kw):
        values = self._prepare_portal_layout_values()
        values.update({
            "page_name": "client_records",
            "notes": self._shared_notes(),
            "photos": self._shared_photos(),
            "saved": kw.get("saved"),
            "photo_rule": request.env["practice.photo"].sudo()._per_visit_rule(),
            "visits_to_authorize": self._visits_to_authorize(),
            "release_wording": request.env["practice.consent.form"].sudo().search(
                [("kind", "=", "photo_release")], limit=1).body,
            "authorized": kw.get("authorized"),
            "error": {"visit": "This photo's visit has no photo authorization, so it can't "
                               "be used in marketing.",
                      "agree": "Tick the box to give your permission."}.get(kw.get("error")),
        })
        return request.render("practice_client_portal.portal_my_records", values)

    @http.route(["/my/records/photo/<int:photo_id>"], type="http", auth="user")
    def my_record_photo(self, photo_id, **kw):
        """The image, only to its own client (session photos are private
        attachments)."""
        photo = self._my_photo(photo_id)
        if not photo:
            raise request.not_found()
        attachment = photo.attachment_id.sudo()
        return request.make_response(
            base64.b64decode(attachment.datas or b""),
            headers=[("Content-Type", attachment.mimetype or "image/jpeg"),
                     ("Cache-Control", "private, max-age=3600"),
                     ("X-Content-Type-Options", "nosniff")])

    @http.route(["/my/records/photo/<int:photo_id>/marketing"], type="http", auth="user",
                website=True, methods=["POST"])
    def my_record_photo_marketing(self, photo_id, allow=None, **kw):
        photo = self._my_photo(photo_id)
        if not photo:
            raise request.not_found()
        try:
            photo._portal_set_marketing(allow == "1")
        except UserError:
            return request.redirect("/my/records?error=visit#photos")
        return request.redirect("/my/records?saved=1#photos")

    @http.route(["/my/records/visit/<int:session_id>/photo-authorization"], type="http",
                auth="user", website=True, methods=["POST"])
    def my_visit_photo_authorization(self, session_id, agree=None, **kw):
        """The client authorizes marketing use of today's visit's photos, in
        their portal, while at the visit."""
        session = request.env["practice.session"].sudo().browse(int(session_id)).exists()
        if not session or session not in self._visits_to_authorize():
            raise request.not_found()
        if not agree:
            return request.redirect("/my/records?error=agree#photos")
        session._authorize_photos("Client, in their portal on the day of the visit")
        return request.redirect("/my/records?authorized=1#photos")
