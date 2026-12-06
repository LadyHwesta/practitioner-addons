# -*- coding: utf-8 -*-
from odoo import models


class Website(models.Model):
    _inherit = "website"

    def _starter_cta(self):
        return self.env._("Book a Visit"), "/services"

    def _starter_hidden_blogs(self):
        return super()._starter_hidden_blogs() | self.env["blog.blog"]._practice_review_blog()

    def _starter_menu_entries(self):
        entries = super()._starter_menu_entries()
        entries += [
            {"key": "practice_services", "name": self.env._("Services"), "url": "/services",
             "sequence": 20},
            {"key": "practice_practitioners", "name": self.env._("Practitioners"),
             "url": "/practitioners", "sequence": 30},
        ]
        blog = self.env["blog.blog"]._practice_review_blog()
        if blog and self.env["blog.post"].sudo().search_count(
                [("blog_id", "=", blog.id), ("is_published", "=", True)], limit=1):
            entries.append({"key": "practice_reviews", "name": self.env._("Reviews"),
                            "url": "/blog/%s" % self.env["ir.http"]._slug(blog),
                            "sequence": 40})
        return entries

    def _practice_latest_reviews(self, limit=3):
        return self.env["practice.review"].sudo().search(
            [("state", "=", "published"), ("blog_post_id.is_published", "=", True)],
            order="moderated_date desc, id desc", limit=limit)
