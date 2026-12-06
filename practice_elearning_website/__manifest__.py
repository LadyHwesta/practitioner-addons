# -*- coding: utf-8 -*-
{
    "name": "eLearning: Your Practice Website",
    "version": "19.0.1.0.0",
    "category": "Website/eLearning",
    "summary": "eLearning course: setting up the practice website in one screen, what stays "
               "live, and services and practitioners on the website",
    "description": """
eLearning: Your Practice Website
================================

A short course (Odoo's eLearning app) for whoever looks after the practice
website: the Website Setup screen, what the website reads live from your
records and what you edit in the website editor, and how services,
practitioners and booking show on the website. Installs itself with the
Practitioner Suite courses and the practice website.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/practitioner-addons",
    "depends": ["practice_elearning", "practice_website"],
    "data": ["data/slide_channel_data.xml"],
    "auto_install": True,
    "installable": True,
}
