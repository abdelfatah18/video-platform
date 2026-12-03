from django.test import SimpleTestCase

from apps.videos.embeds import parse_external_url


class EmbedParsingTests(SimpleTestCase):
    def test_youtube_variants(self):
        for url in [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/dQw4w9WgXcQ",
            "https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=10s",
        ]:
            info = parse_external_url(url)
            self.assertIsNotNone(info, url)
            self.assertEqual(info.platform, "youtube")
            self.assertEqual(info.external_id, "dQw4w9WgXcQ")

    def test_vimeo(self):
        info = parse_external_url("https://vimeo.com/76979871")
        self.assertEqual(info.platform, "vimeo")
        self.assertEqual(info.embed_url, "https://player.vimeo.com/video/76979871")

    def test_facebook(self):
        info = parse_external_url("https://www.facebook.com/somepage/videos/123456789/")
        self.assertEqual(info.platform, "facebook")
        self.assertEqual(info.external_id, "123456789")
        self.assertTrue(info.embed_url.startswith("https://www.facebook.com/plugins/video.php"))

    def test_instagram_reel(self):
        info = parse_external_url("https://www.instagram.com/reel/Cabc123_x/")
        self.assertEqual(info.platform, "instagram")
        self.assertEqual(info.embed_url, "https://www.instagram.com/reel/Cabc123_x/embed")

    def test_tiktok(self):
        info = parse_external_url("https://www.tiktok.com/@user/video/7234567890123456789")
        self.assertEqual(info.platform, "tiktok")
        self.assertEqual(info.external_id, "7234567890123456789")

    def test_rejects_unknown_hosts_and_bad_input(self):
        for url in [
            "https://evil.example.com/watch?v=dQw4w9WgXcQ",
            "javascript:alert(1)",
            "https://www.youtube.com/watch?v=short",
            "ftp://youtube.com/watch?v=dQw4w9WgXcQ",
            "",
            "not a url",
        ]:
            self.assertIsNone(parse_external_url(url), url)
