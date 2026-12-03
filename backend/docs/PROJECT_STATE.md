# PROJECT STATE

**Phase:** 2 (Video Core) + early 4 (social sync) + 5 (permissions) — backend only.
**Status of this drop:** code written, **tests NOT yet run** (see "Test status").

## Product
Creator hub: the creator connects/links social pages (YouTube via OAuth sync;
Facebook, Instagram, TikTok, Vimeo via profile links + pasted video URLs),
publishes videos, and the audience watches, likes, comments, saves videos and
continues where they stopped.

## Done (this drop)
- Settings: env-based (.env), PostgreSQL via DATABASE_URL, Redis cache option, CORS, JWT, throttling, production hardening flags. Fixed duplicate CORS middleware and the broken `MAILERS` setting.
- `requirements.txt`: was UTF-16 and a dump of another environment; replaced with a minimal pinned list.
- accounts: register / login / refresh / me (JWT). Public registration never creates staff.
- categories / tags: writes are staff-only; category detail endpoint; admin registered.
- videos: `name` -> `title`; slug (unicode/Arabic ok), source (upload/youtube/vimeo/facebook/instagram/tiktok), embed URL (allow-listed platforms only), thumbnail, duration, category, tags, publish lifecycle, featured, SEO fields, platform stats. Migrations 0002-0004 keep existing rows (slugs back-filled, old videos stay published).
- social: SocialAccount (tokens encrypted at rest), YouTube OAuth + sync service, signed OAuth state, public links endpoint, `manage.py sync_social_accounts`.
- playlists: CRUD, add/remove/reorder items.
- engagement: likes, favorites, comments (+1-level replies, moderation), watch progress / continue watching.
- analytics: de-duplicated view counting, staff overview (totals, views per day, top videos).

## Test status
Not run in the authoring environment (no PyPI access). Last *verified* result is
the previous 28 passing tests, which no longer apply unchanged (field renamed,
writes need staff). Run `python manage.py test -v 2` and fix anything it reports.

## Next action (P0)
1. Create `.env` from `.env.example`, `python manage.py migrate`, `python manage.py test`.
2. Back up `db.sqlite3` before migrating.

## Backlog
- P1: Celery + Redis beat to run `sync_all_accounts` periodically; YouTube quota/backoff handling.
- P1: Frontend: public pages, player (embed or HTML5), audience login, admin "Social accounts" screen (callback redirects to `FRONTEND_URL/admin/social`).
- P2: Facebook/Instagram/TikTok official API providers (need app review) in `apps/social/providers/`.
- P2: sitemap.xml / robots.txt / VideoObject JSON-LD endpoint; Arabic/English fields.
- P2: object storage (S3-compatible) + CDN for uploads; video transcoding/HLS.
- P3: email verification, password reset, comment reporting.
