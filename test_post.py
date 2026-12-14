import unittest

from post import container_params


class ContainerParams(unittest.TestCase):
    def test_text(self):
        self.assertEqual(container_params({"text": "hi"}, "a/b"), {"media_type": "TEXT", "text": "hi"})

    def test_relative_image_becomes_raw_url(self):
        p = container_params({"text": "x", "image": "media/a.jpg"}, "a/b")
        self.assertEqual(p["media_type"], "IMAGE")
        self.assertEqual(p["image_url"], "https://raw.githubusercontent.com/a/b/main/media/a.jpg")

    def test_video_wins_and_keeps_full_url(self):
        p = container_params({"image": "i.jpg", "video": "https://x.com/v.mp4"}, "a/b")
        self.assertEqual(p, {"media_type": "VIDEO", "video_url": "https://x.com/v.mp4", "text": ""})

    def test_rejects_empty_and_long(self):
        self.assertRaises(ValueError, container_params, {}, "a/b")
        self.assertRaises(ValueError, container_params, {"text": "가" * 501}, "a/b")


if __name__ == "__main__":
    unittest.main()
