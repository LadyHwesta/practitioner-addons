# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class PracticeWebsite(http.Controller):

    def _services(self):
        return request.env["practice.service"].sudo().search(
            [("website_published", "=", True)])

    def _practitioners(self):
        return request.env["practice.practitioner"].sudo().search(
            [("website_published", "=", True)], order="display_name")

    @http.route("/services", type="http", auth="public", website=True, sitemap=True)
    def services(self, **kw):
        return request.render("practice_website.services_page", {
            "services": self._services(),
        })

    @http.route("/practitioners", type="http", auth="public", website=True, sitemap=True)
    def practitioners(self, **kw):
        return request.render("practice_website.practitioners_page", {
            "practitioners": self._practitioners(),
        })

    @http.route("/practitioners/<int:practitioner_id>/photo", type="http", auth="public",
                website=True, sitemap=False)
    def practitioner_photo(self, practitioner_id, **kw):
        practitioner = request.env["practice.practitioner"].sudo().browse(
            practitioner_id).exists()
        if not practitioner or not practitioner.website_published:
            return request.not_found()
        stream = request.env["ir.binary"]._get_image_stream_from(
            practitioner.partner_id, "avatar_256")
        return stream.get_response(max_age=3600)
