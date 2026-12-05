# -*- coding: utf-8 -*-
import base64
import re
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import HttpCase, tagged

# A 1x1 PNG.
PNG = base64.b64encode(bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d"
    "49444154789c6360000002000154a24f5d0000000049454e44ae426082"))


@tagged("post_install", "-at_install")
class TestClientPortal(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        portal = cls.env.ref("base.group_portal")
        cls.client_user = cls.env["res.users"].create({
            "name": "Pat Doe", "login": "pat_doe", "password": "pat_doe_pw12",
            "email": "pat@example.com", "group_ids": [(6, 0, [portal.id])]})
        cls.client = cls.client_user.partner_id
        cls.client.is_client = True
        cls.other_user = cls.env["res.users"].create({
            "name": "Other Client", "login": "other_pt", "password": "other_pt_pw12",
            "email": "other@example.com", "group_ids": [(6, 0, [portal.id])]})
        cls.other_user.partner_id.is_client = True
        cls.condition = cls.env["practice.plan"].create({
            "partner_id": cls.client.id, "area": "Left forearm"})
        cls.before = cls.env["ir.attachment"].create({
            "name": "before.png", "datas": PNG, "mimetype": "image/png"})
        cls.after = cls.env["ir.attachment"].create({
            "name": "after.png", "datas": PNG, "mimetype": "image/png"})
        cls.treatment = cls.env["practice.session"].create({
            "plan_id": cls.condition.id,
            "before_photo_ids": [(6, 0, [cls.before.id])],
            "after_photo_ids": [(6, 0, [cls.after.id])]})

    def _photo(self, attachment):
        return self.treatment.photo_ids.filtered(lambda p: p.attachment_id == attachment)

    def _note(self, **values):
        return self.env["practice.note"].create({
            "partner_id": self.client.id, "title": "Two-week healing check",
            "body": "<p>Healing well; light flaking.</p>", **values})

    # -- notes ---------------------------------------------------------------

    def test_a_note_is_internal_unless_shared(self):
        note = self._note()
        self.assertEqual(note.visibility, "internal")
        self.assertFalse(note.shared_on)

    def test_sharing_a_note_emails_a_link_never_the_note(self):
        mails = self.env["mail.mail"].search([])
        note = self._note()
        note.visibility = "client"
        self.assertTrue(note.shared_on)
        new = self.env["mail.mail"].search([]) - mails
        self.assertEqual(len(new), 1)
        self.assertIn("/my/records", new.body_html)
        self.assertNotIn("flaking", new.body_html)
        self.assertNotIn("healing", (new.subject or "").lower())

    def test_a_note_cant_point_at_another_clients_session(self):
        other_condition = self.env["practice.plan"].create({
            "partner_id": self.other_user.partner_id.id})
        other_session = self.env["practice.session"].create({
            "plan_id": other_condition.id})
        with self.assertRaises(ValidationError):
            self._note(session_id=other_session.id)

    # -- photos ----------------------------------------------------------------

    def test_session_photos_get_a_sharing_record_each(self):
        self.assertEqual(sorted(self.treatment.photo_ids.mapped("kind")), ["after", "before"])
        self.assertFalse(any(self.treatment.photo_ids.mapped("shared_with_client")))
        self.treatment.before_photo_ids = [(5, 0, 0)]
        self.assertEqual(self.treatment.photo_ids.mapped("kind"), ["after"])

    def test_staff_cant_set_marketing_permission_by_hand(self):
        with self.assertRaises(UserError):
            self._photo(self.after).marketing_ok = True

    def test_a_signed_photo_release_grants_permission(self):
        photo = self._photo(self.after)
        unsigned = self.env["practice.consent"].create({
            "partner_id": self.client.id, "plan_id": self.condition.id,
            "consent_type": "photo_release"})
        photo.marketing_consent_id = unsigned
        self.assertFalse(photo.marketing_ok, "an unsigned release proves nothing")
        unsigned.signed = True
        photo.marketing_consent_id = False
        photo.marketing_consent_id = unsigned
        self.assertTrue(photo.marketing_ok)
        self.assertEqual(photo.marketing_source, "signed_form")
        self.assertIn("Signed photo release", photo.marketing_label)
        photo.marketing_consent_id = False
        self.assertFalse(photo.marketing_ok)

    # -- the portal --------------------------------------------------------------

    def test_the_portal_shows_only_shared_notes_and_photos(self):
        self._note(title="Internal plan for next session")
        self._note(title="Aftercare reminder", visibility="client")
        self._photo(self.after).shared_with_client = True
        self.authenticate("pat_doe", "pat_doe_pw12")
        page = self.url_open("/my/records").text
        self.assertIn("Aftercare reminder", page)
        self.assertNotIn("Internal plan", page)
        self.assertIn(f"/my/records/photo/{self._photo(self.after).id}", page)
        self.assertNotIn(f"/my/records/photo/{self._photo(self.before).id}", page)

    def test_a_photo_is_served_only_to_its_client_and_only_when_shared(self):
        shared, unshared = self._photo(self.after), self._photo(self.before)
        shared.shared_with_client = True
        self.authenticate("pat_doe", "pat_doe_pw12")
        response = self.url_open(f"/my/records/photo/{shared.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "image/png")
        self.assertEqual(self.url_open(f"/my/records/photo/{unshared.id}").status_code, 404)
        self.authenticate("other_pt", "other_pt_pw12")
        self.assertEqual(self.url_open(f"/my/records/photo/{shared.id}").status_code, 404)

    def test_the_client_grants_and_withdraws_marketing_permission(self):
        photo = self._photo(self.after)
        photo.shared_with_client = True
        self.authenticate("pat_doe", "pat_doe_pw12")
        page = self.url_open("/my/records").text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        self.url_open(f"/my/records/photo/{photo.id}/marketing",
                      data={"allow": "1", "csrf_token": token})
        self.assertTrue(photo.marketing_ok)
        self.assertEqual(photo.marketing_source, "client")
        self.assertTrue(photo.marketing_date)
        self.assertEqual(self.client.marketing_photo_count, 1)
        self.url_open(f"/my/records/photo/{photo.id}/marketing",
                      data={"allow": "0", "csrf_token": token})
        self.assertFalse(photo.marketing_ok)
        log = " ".join(photo.message_ids.mapped("body"))
        self.assertIn("allowed", log)
        self.assertIn("withdrew", log)

    def test_another_client_cant_change_my_photo(self):
        photo = self._photo(self.after)
        photo.shared_with_client = True
        self.authenticate("other_pt", "other_pt_pw12")
        page = self.url_open("/my").text
        token = re.search(r'csrf_token["\']?\s*[:=]\s*["\']([^"\']+)', page)
        response = self.url_open(f"/my/records/photo/{photo.id}/marketing",
                                 data={"allow": "1", "csrf_token": token.group(1) if token else ""})
        self.assertIn(response.status_code, (400, 404))
        self.assertFalse(photo.marketing_ok)


@tagged("post_install", "-at_install")
class TestOneReleaseManyPhotos(TestClientPortal):
    """One signed release for many photos: several at once, or all of them."""

    def _release(self, **values):
        return self.env["practice.consent"].create({
            "partner_id": self.client.id, "plan_id": self.condition.id,
            "consent_type": "photo_release", "signed": True, **values})

    def _second_session(self):
        extra = self.env["ir.attachment"].create({
            "name": "later.png", "datas": PNG, "mimetype": "image/png"})
        return self.env["practice.session"].create({
            "plan_id": self.condition.id, "after_photo_ids": [(6, 0, [extra.id])]})

    def test_a_release_covering_all_photos_covers_new_ones_too(self):
        release = self._release(covers_all_photos=True)
        self.assertTrue(all(self.treatment.photo_ids.mapped("marketing_ok")))
        later = self._second_session()
        self.assertTrue(later.photo_ids.marketing_ok)
        self.assertEqual(later.photo_ids.marketing_consent_id, release)
        self.assertEqual(release.photo_count, 3)

    def test_a_clients_withdrawal_beats_a_release_covering_everything(self):
        release = self._release(covers_all_photos=True)
        photo = self._photo(self.after)
        photo.shared_with_client = True
        self.assertTrue(photo.marketing_ok)
        photo._portal_set_marketing(False)  # the client withdraws this one
        self.assertTrue(photo.withdrawn_by_client)
        release.signed = False  # e.g. re-signed after a correction
        release.signed = True
        self._release(covers_all_photos=True)  # or a new release later
        self.assertFalse(photo.marketing_ok, "a release must not override the client")
        self.assertTrue(self._photo(self.before).marketing_ok)
        photo._portal_set_marketing(True)  # only the client can undo it
        self.assertTrue(photo.marketing_ok)
        self.assertFalse(photo.withdrawn_by_client)

    def test_unsigning_or_deleting_the_release_ends_its_permission(self):
        release = self._release(covers_all_photos=True)
        release.signed = False
        self.assertFalse(any(self.treatment.photo_ids.mapped("marketing_ok")))
        release.signed = True
        self.assertTrue(all(self.treatment.photo_ids.mapped("marketing_ok")))
        release.unlink()
        self.assertFalse(any(self.treatment.photo_ids.mapped("marketing_ok")))

    def test_attach_one_release_to_several_photos_at_once(self):
        release = self._release()
        photos = self.treatment.photo_ids
        wizard = self.env["practice.photo.release.wizard"].with_context(
            active_ids=photos.ids).create({"consent_id": release.id})
        self.assertEqual(wizard.partner_id, self.client)
        wizard.action_attach()
        self.assertTrue(all(photos.mapped("marketing_ok")))
        self.assertEqual(set(photos.mapped("marketing_source")), {"signed_form"})

    def test_several_clients_photos_cant_share_a_release(self):
        other_condition = self.env["practice.plan"].create({
            "partner_id": self.other_user.partner_id.id})
        other_photo_file = self.env["ir.attachment"].create({
            "name": "o.png", "datas": PNG, "mimetype": "image/png"})
        other = self.env["practice.session"].create({
            "plan_id": other_condition.id, "after_photo_ids": [(6, 0, [other_photo_file.id])]})
        with self.assertRaises(UserError):
            self.env["practice.photo.release.wizard"].with_context(
                active_ids=(self.treatment.photo_ids | other.photo_ids).ids).create({})


@tagged("post_install", "-at_install")
class TestPhotoAuthorizationPerVisit(HttpCase):
    """California: a photo may be used in marketing only when the client
    authorized it at the visit the photo was taken."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        portal = cls.env.ref("base.group_portal")
        cls.client_user = cls.env["res.users"].create({
            "name": "Kim Rivera", "login": "kim_ca", "password": "kim_ca_pw1234",
            "email": "kim@example.com", "group_ids": [(6, 0, [portal.id])]})
        cls.client = cls.client_user.partner_id
        cls.client.is_client = True
        cls.plan = cls.env["practice.plan"].create({"partner_id": cls.client.id})
        cls.visit = cls._visit()
        cls.other_visit = cls._visit()

    @classmethod
    def _visit(cls, **values):
        photo = cls.env["ir.attachment"].create({
            "name": "after.png", "datas": PNG, "mimetype": "image/png"})
        return cls.env["practice.session"].create({
            "plan_id": cls.plan.id, "after_photo_ids": [(6, 0, [photo.id])], **values})

    def _rule_on(self):
        self.env.company.practice_photo_auth_per_visit = True

    def _record(self, visit, method="paper"):
        wizard = self.env["practice.visit.photo.auth.wizard"].with_context(
            default_session_id=visit.id).create({"method": method})
        wizard.action_record()

    def test_turning_it_on_ends_permission_from_a_standing_choice(self):
        photo = self.visit.photo_ids
        photo._portal_set_marketing(True)
        self.assertTrue(photo.marketing_ok)
        self._rule_on()
        self.assertFalse(photo.marketing_ok)
        self.assertIn("at each visit", photo.message_ids[0].body)

    def test_a_california_practice_starts_with_it_on(self):
        from odoo.addons.practice_client_portal.hooks import enable_for_california
        company = self.env.company
        company.write({"country_id": self.env.ref("base.us").id,
                       "state_id": self.env.ref("base.state_us_5").id})
        enable_for_california(self.env)
        self.assertTrue(company.practice_photo_auth_per_visit)

    def test_the_client_cant_allow_a_photo_from_an_unauthorized_visit(self):
        self._rule_on()
        with self.assertRaises(UserError):
            self.visit.photo_ids._portal_set_marketing(True)
        self.assertFalse(self.visit.photo_ids.marketing_ok)

    def test_recording_the_visit_authorization_covers_that_visit_only(self):
        self._rule_on()
        self._record(self.visit)
        self.assertTrue(self.visit.photo_auth_ok)
        self.assertTrue(self.visit.photo_ids.marketing_ok)
        self.assertEqual(self.visit.photo_ids.marketing_source, "signed_form")
        self.assertFalse(self.other_visit.photo_ids.marketing_ok)
        release = self.visit.photo_release_ids
        self.assertEqual(release.signature_method, "Signed a paper form at the visit")
        # A photo added to the authorized visit later is covered too.
        later = self.env["ir.attachment"].create({
            "name": "later.png", "datas": PNG, "mimetype": "image/png"})
        self.visit.after_photo_ids = [(4, later.id)]
        added = self.visit.photo_ids.filtered(lambda p: p.attachment_id == later)
        self.assertTrue(added.marketing_ok)

    def test_a_release_covering_all_photos_doesnt_count(self):
        self._rule_on()
        self.env["practice.consent"].create({
            "plan_id": self.plan.id, "consent_type": "photo_release", "signed": True,
            "covers_all_photos": True})
        self.assertFalse(any((self.visit | self.other_visit).photo_ids.mapped("marketing_ok")))

    def test_another_visits_release_is_refused_by_hand(self):
        self._rule_on()
        self._record(self.other_visit)
        with self.assertRaises(UserError):
            self.visit.photo_ids.marketing_consent_id = self.other_visit.photo_release_ids

    def test_the_client_can_still_withdraw_and_allow_again(self):
        self._rule_on()
        self._record(self.visit)
        photo = self.visit.photo_ids
        photo._portal_set_marketing(False)
        self.assertFalse(photo.marketing_ok)
        photo._portal_set_marketing(True)
        self.assertTrue(photo.marketing_ok)

    def test_the_client_authorizes_todays_visit_in_their_portal(self):
        self._rule_on()
        self.visit.photo_ids.shared_with_client = True
        self.other_visit.date = fields.Datetime.now() - timedelta(days=3)
        self.authenticate("kim_ca", "kim_ca_pw1234")
        page = self.url_open("/my/records").text
        self.assertIn("Photos from today", page)
        self.assertEqual(page.count("photo-authorization"), 1, "only today's visit is offered")
        self.assertIn("no permission", page)
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        url = f"/my/records/visit/{self.visit.id}/photo-authorization"
        response = self.url_open(url, data={"csrf_token": token})
        self.assertIn("Tick the box", response.text)
        self.assertFalse(self.visit.photo_auth_ok)
        response = self.url_open(url, data={"csrf_token": token, "agree": "1"})
        self.assertIn("Thank you", response.text)
        self.assertTrue(self.visit.photo_auth_ok)
        self.assertIn("portal", self.visit.photo_release_ids.signature_method)
        self.assertTrue(self.visit.photo_ids.marketing_ok)
        old = self.url_open(f"/my/records/visit/{self.other_visit.id}/photo-authorization",
                            data={"csrf_token": token, "agree": "1"})
        self.assertEqual(old.status_code, 404, "a past visit can't be authorized later")
        self.assertFalse(self.other_visit.photo_auth_ok)
