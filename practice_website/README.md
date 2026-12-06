# Practitioner Suite - Website

The practice's part of the Website Starter (`website_starter` in odoo-addons).
Everything is read live from the practice's records:

- **/services:** services with **Show on Website** on: length, price (from
  Practice Billing when installed), **Website Description**, practitioners,
  and a **Book** button into `/my/book/<service>`. Services needing a test or
  signed consent say "Starts with a consultation" (existing clients still see
  a Book link: the booking page itself checks their plan).
- **/practitioners:** practitioners with **Show on Website** on: photo (their
  contact photo, served by `/practitioners/<id>/photo` only while shown),
  **Title**, **Short Bio**, services, star rating and a link to their
  reviews (the Client Reviews blog filtered by their tag).
- **Home page:** services, the team and the three latest published reviews.
- **Menu:** Services, Practitioners and (once a review is published) Reviews.
  The Client Reviews blog never shows up as a plain Blog item.
- **Header button:** Book a Visit → /services.
- **New visitors:** with Customer Accounts "On invitation" they're asked to
  call or message to book a first visit; with "Free sign up" they can create
  an account and book.

Course: `practice_elearning_website` ("Your Practice Website") installs with it.
