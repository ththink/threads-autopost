import unittest
from datetime import datetime

from scrap import KST, due_batches, image_of, note, safe, summary

A = {"is_threads_post": True, "author": 'a"b', "text": "남의 원문", "likes": 10, "replies": -1,
     "reposts": 3, "quotes": 0, "views": -1, "followers": 500, "topic_tag": "", "goal": "share",
     "factors": ["질문으로 끝남"]}
WHEN = datetime(2026, 12, 15, 9, tzinfo=KST)


class Scrap(unittest.TestCase):
    def test_largest_photo_wins_regardless_of_order(self):
        msg = {"photo": [{"file_id": "big", "width": 1080, "height": 2400},
                         {"file_id": "small", "width": 90, "height": 200}]}
        self.assertEqual(image_of(msg), "big")

    def test_image_document_only(self):
        self.assertEqual(image_of({"document": {"file_id": "d", "mime_type": "image/png"}}), "d")
        self.assertIsNone(image_of({"document": {"file_id": "d", "mime_type": "application/pdf"}}))
        self.assertIsNone(image_of({"text": "hi"}))

    def test_summary_drops_original_text(self):
        s = summary(A, WHEN)
        self.assertNotIn("text", s)
        self.assertNotIn("남의 원문", str(s))
        self.assertEqual(s["length"], 5)

    def test_note_keeps_text_and_escapes_yaml(self):
        n = note(A, WHEN, "", "x.jpg")
        self.assertIn("남의 원문", n)
        self.assertIn('author: "a\\"b"', n)
        self.assertIn("replies: \n", n)  # -1(안 보임)은 빈 값

    def test_safe_filename(self):
        self.assertEqual(safe("../we ird/이름"), "..weird이름")
        self.assertEqual(safe("///"), "unknown")

    def test_due_batches_every_40(self):
        self.assertIsNone(due_batches(39, 0))
        self.assertEqual(due_batches(40, 0), 40)
        self.assertIsNone(due_batches(79, 40))
        self.assertEqual(due_batches(85, 40), 80)


if __name__ == "__main__":
    unittest.main()
