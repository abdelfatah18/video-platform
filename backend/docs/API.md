# API quick reference (`/api/v1/`)

Auth: `Authorization: Bearer <access>`. **Staff** = creator/admin. Public = no login.

| Method & path | Who | Notes |
|---|---|---|
| POST auth/register/ · auth/login/ · auth/refresh/ | public | JWT |
| GET/PATCH auth/me/ | user | |
| GET videos/ | public | `?q= &category= &tag= &source= &featured=true &ordering=latest\|popular\|oldest\|title &page= &page_size=`; staff: `&include_drafts=1` |
| POST videos/ | staff | multipart upload (`video_file`) **or** `external_url` (YouTube/Vimeo/Facebook/Instagram/TikTok) |
| GET/PATCH/DELETE videos/{slug}/ | public read / staff write | |
| GET videos/{slug}/related/ | public | |
| POST videos/{slug}/view/ | public | counts once per viewer per 30 min |
| POST/DELETE videos/{slug}/like/ · favorite/ | user | |
| GET/POST videos/{slug}/comments/ · DELETE comments/{id}/ | read public / write user | |
| GET/PUT videos/{slug}/progress/ · GET me/history/ · me/favorites/ | user | continue watching |
| GET categories/ · categories/{slug}/ · tags/ | public | POST staff |
| GET playlists/ · playlists/{slug}/ | public | POST/PATCH/DELETE staff; POST playlists/{slug}/items/ `{video}`; DELETE .../items/{video_slug}/; PUT .../order/ `{videos:[...]}` |
| GET social/links/ | public | creator's pages for the site footer/header |
| GET social/providers/ · GET/POST social/accounts/ · PATCH/DELETE social/accounts/{id}/ | staff | manual link accounts |
| POST social/connect/youtube/ | staff | returns `authorization_url` to open |
| GET social/callback/youtube/ | Google redirect | redirect URI to register: `<SOCIAL_OAUTH_REDIRECT_BASE>/api/v1/social/callback/youtube/` |
| POST social/accounts/{id}/sync/ | staff | |
| GET analytics/overview/?days=30 | staff | |
