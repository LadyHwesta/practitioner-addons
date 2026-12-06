# -*- coding: utf-8 -*-
{
    "name": "Practitioner Suite - Website",
    "version": "19.0.1.0.0",
    "category": "Website",
    "summary": "A practice website from your own records: services, practitioners, "
               "reviews and a Book a Visit button, on the Website Starter",
    "description": """
Practitioner Suite - Website
============================

Adds the practice to the Website Starter (Website > Configuration > Website
Setup), all read live from the practice's own records:

* **Services page** (/services): each service shown on the website, with its
  length, price (when it has one), description and who offers it, and a
  **Book** button into the client booking page. Services that need a
  consultation or test first say so instead.
* **Practitioners page** (/practitioners): photo, title, a short bio, the
  services they offer, their star rating from published reviews and a link
  to those reviews.
* **Home page sections:** services, practitioners and the latest published
  reviews.
* **Menu and header button:** Services, Practitioners and Reviews join the
  menu; the header button becomes **Book a Visit**.
* New visitors are told how to book: create an account (when Customer
  Accounts is set to free sign up) or call or message the practice.
""",
    "author": "Tiesa",
    "license": "LGPL-3",
    "website": "https://github.com/LadyHwesta/practitioner-addons",
    "depends": ["website_starter", "practice_appointment", "practice_review"],
    "data": [
        "views/practice_views.xml",
        "views/practice_website_templates.xml",
    ],
    "installable": True,
}
