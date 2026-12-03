# TECH DEBT

| Item | Impact | Plan |
|---|---|---|
| Tests of this drop not executed | Possible small failures | Run suite, fix, then mark complete |
| Uploads on local disk, no transcoding | Not scalable, large files served by Django | S3-compatible storage + CDN, HLS |
| Synced videos are never unpublished when removed/privated on the platform | Stale videos | Mark missing ids as unpublished during sync |
| View de-dup uses REMOTE_ADDR + User-Agent hash | Behind a proxy all viewers share an IP | Trust X-Forwarded-For only from known proxy |
| Sync runs inline in the request/command | Slow for big channels | Celery task + progress |
| Throttle & dedup rely on cache (locmem by default) | Not shared across workers | Redis in production |
| JWT without blacklist | Refresh tokens cannot be revoked | Add simplejwt token_blacklist |
| Facebook/Instagram/TikTok are link-only | No auto import | Add providers when app review is done |
| Search is `icontains` | Weak ranking, no Arabic normalisation | PostgreSQL full-text (pg_trgm / unaccent) |
