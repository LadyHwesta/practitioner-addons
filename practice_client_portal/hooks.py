# -*- coding: utf-8 -*-


def post_init_hook(env):
    """Photos already on sessions get their sharing and marketing record
    (not shared, no marketing permission: both are decided afresh). A
    practice in California starts with photo authorization at each visit."""
    env["practice.session"].search([])._sync_practice_photos()
    enable_for_california(env)


def enable_for_california(env):
    for company in env["res.company"].search([]):
        if company._practice_in_california() and not company.practice_photo_auth_per_visit:
            company.practice_photo_auth_per_visit = True
