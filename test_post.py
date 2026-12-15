import unittest

from post import container_params, fill_texts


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


class FillTexts(unittest.TestCase):
    def test_fills_only_topics_without_text_within_limit(self):
        q = [{"topic": "a"}, {"text": "직접"}, {"topic": "b"}, {"topic": "c"}]
        n = fill_texts(q, 3, writer=lambda t, g: f"글:{t}")
        self.assertEqual(n, 2)
        self.assertEqual([p.get("text") for p in q], ["글:a", "직접", "글:b", None])

    def test_keeps_edited_text(self):
        q = [{"topic": "a", "text": "사용자가 고친 글"}]
        fill_texts(q, 5, writer=lambda t, g: "덮어쓰면 안 됨")
        self.assertEqual(q[0]["text"], "사용자가 고친 글")


if __name__ == "__main__":
    unittest.main()
