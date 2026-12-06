# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import fields
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestPracticeWebsite(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.website.company_id.phone = "+1 707-555-0142"
        internal = cls.env.ref("base.group_user")
        jordan = cls.env["res.users"].create({
            "name": "Jordan Ellis", "login": "jordan_site", "group_ids": [(6, 0, [internal.id])]})
        priya = cls.env["res.users"].create({
            "name": "Priya Nair", "login": "priya_site", "group_ids": [(6, 0, [internal.id])]})
        hidden = cls.env["res.users"].create({
            "name": "Hidden Helper", "login": "hidden_site", "group_ids": [(6, 0, [internal.id])]})
        Practitioner = cls.env["practice.practitioner"]
        cls.jordan = Practitioner.create({
            "user_id": jordan.id, "website_title": "Licensed Massage Therapist",
            "website_bio": "Ten years of deep tissue work."})
        cls.priya = Practitioner.create({"user_id": priya.id, "website_title": "Herbalist"})
        cls.hidden = Practitioner.create({"user_id": hidden.id, "website_published": False})
        Service = cls.env["practice.service"]
        cls.massage = Service.create({
            "name": "Deep Tissue Massage", "duration": 1.5,
            "website_description": "Slow, firm work for tight muscles.",
            "practitioner_ids": [(6, 0, [cls.jordan.id])]})
        cls.gated = Service.create({"name": "Pigment Touch-up", "duration": 1.0,
                                    "requires_test": True})
        cls.secret = Service.create({"name": "Staff Only Service", "duration": 1.0,
                                     "website_published": False})

    def test_services_page(self):
        res = self.url_open("/services")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Deep Tissue Massage", res.text)
        self.assertIn("1 h 30 min", res.text)
        self.assertIn("Slow, firm work for tight muscles.", res.text)
        self.assertIn("/my/book/%s" % self.massage.id, res.text)
        self.assertIn("Starts with a consultation", res.text)
        self.assertNotIn("/my/book/%s\"" % self.gated.id, res.text)
        self.assertNotIn("Staff Only Service", res.text)
        # A visitor without an account is told to call or message.
        self.assertIn("New client?", res.text)
        self.assertIn("+1 707-555-0142", res.text)
        self.website.auth_signup_uninvited = "b2c"
        self.assertIn("create an account", self.url_open("/services").text)

    def test_practitioners_page_and_photo(self):
        res = self.url_open("/practitioners")
        self.assertEqual(res.status_code, 200)
        for text in ("Jordan Ellis", "Licensed Massage Therapist", "Ten years of deep tissue work.",
                     "Priya Nair"):
            self.assertIn(text, res.text)
        self.assertNotIn("Hidden Helper", res.text)
        self.assertEqual(self.url_open("/practitioners/%s/photo" % self.jordan.id).status_code, 200)
        self.assertEqual(self.url_open("/practitioners/%s/photo" % self.hidden.id).status_code, 404)

    def test_published_review_shows_rating_and_on_home(self):
        portal = self.env.ref("base.group_portal")
        client_user = self.env["res.users"].create({
            "name": "Rosa Delgado", "login": "rosa_site", "group_ids": [(6, 0, [portal.id])]})
        client = client_user.partner_id
        client.is_client = True
        plan = self.env["practice.plan"].create({"partner_id": client.id})
        self.env["practice.appointment"].with_context(skip_appointment_checks=True).create({
            "partner_id": client.id, "plan_id": plan.id, "service_id": self.massage.id,
            "practitioner_id": self.jordan.id, "state": "completed",
            "start": fields.Datetime.now() - timedelta(days=2)})
        review = self.env["practice.review"]._portal_submit(
            client, self.jordan, 4, "Back pain gone", "Two sessions and I sleep again.", "",
            self.env["practice.photo"])
        review.action_publish()
        self.assertEqual(self.jordan._website_rating(), (4.0, 1))
        self.assertTrue(self.jordan._website_reviews_url())
        self.website._starter_build_pages()
        home = self.url_open("/").text
        for text in ("Deep Tissue Massage", "Meet the team", "What clients say", "Back pain gone",
                     "Book a Visit"):
            self.assertIn(text, home)
        self.assertIn("1 review", self.url_open("/practitioners").text)

    def test_menu(self):
        self.website._starter_rebuild_menu()
        items = self.env["website.menu"].search([("parent_id", "=", self.website.menu_id.id)])
        self.assertEqual(items.sorted("sequence").mapped("url")[:3], ["/", "/services", "/practitioners"])
        # The reviews blog only ever shows up as the Reviews item, never as a
        # plain Blog item.
        blog_items = items.filtered(lambda m: m.url.startswith("/blog"))
        self.assertEqual(set(blog_items.mapped("starter_key")) - {"practice_reviews"}, set())
