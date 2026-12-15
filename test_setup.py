import unittest

from setup import chat_id


class ChatIdTest(unittest.TestCase):
    def test_last_message_chat(self):
        ups = {"result": [{"message": {"chat": {"id": 1}}}, {"edited_message": {}},
                          {"message": {"chat": {"id": 2}}}]}
        self.assertEqual(chat_id(ups), 2)

    def test_no_message(self):
        self.assertIsNone(chat_id({"result": []}))


if __name__ == "__main__":
    unittest.main()
