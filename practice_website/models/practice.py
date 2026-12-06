# -*- coding: utf-8 -*-
from odoo import fields, models


class PracticeService(models.Model):
    _inherit = "practice.service"

    website_published = fields.Boolean(
        string="Show on Website", default=True,
        help="Listed on the website's Services page.")
    website_description = fields.Text(
        string="Website Description", translate=True,
        help="A few sentences for the Services page: what it is and who it's for.")

    def _website_price(self):
        """The service's price, or False (prices come from Practice Billing)."""
        self.ensure_one()
        return self["list_price"] if "list_price" in self._fields else False


class PracticePractitioner(models.Model):
    _inherit = "practice.practitioner"

    website_published = fields.Boolean(
        string="Show on Website", default=True,
        help="Listed on the website's Practitioners page.")
    website_title = fields.Char(
        string="Title", translate=True,
        help='Shown under their name, e.g. "Licensed Massage Therapist".')
    website_photo = fields.Image(
        related="partner_id.image_1920", readonly=False, string="Photo",
        help="Shown on the website's Practitioners page. It's their contact photo.")
    website_bio = fields.Text(
        string="Short Bio", translate=True,
        help="A few sentences about them for the Practitioners page.")

    def _website_services(self):
        self.ensure_one()
        services = self.env["practice.service"].sudo().search(
            [("website_published", "=", True)])
        return services.filtered(
            lambda s: not s.practitioner_ids or self in s.practitioner_ids)

    def _website_rating(self):
        """(average stars rounded to one decimal, number of published reviews)."""
        self.ensure_one()
        reviews = self.env["practice.review"].sudo().search(
            [("practitioner_id", "=", self.id), ("state", "=", "published")])
        if not reviews:
            return 0, 0
        return round(sum(reviews.mapped("rating")) / len(reviews), 1), len(reviews)

    def _website_reviews_url(self):
        """The reviews blog filtered to this practitioner's tag, or False."""
        self.ensure_one()
        blog = self.env["blog.blog"]._practice_review_blog()
        tag = self.env["blog.tag"].sudo().search(
            [("name", "=", self.display_name)], limit=1)
        if not (blog and tag):
            return False
        slug = self.env["ir.http"]._slug
        return "/blog/%s/tag/%s" % (slug(blog), slug(tag))
