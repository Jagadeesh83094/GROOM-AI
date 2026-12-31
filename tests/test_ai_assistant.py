import unittest
from unittest.mock import Mock, patch

from ai_assistant import generate_reply, gemini_configured


class GeminiAssistantTests(unittest.TestCase):
    def test_configuration_requires_nonempty_key(self):
        self.assertFalse(gemini_configured(""))
        self.assertTrue(gemini_configured("test-key"))

    @patch("ai_assistant.requests.post")
    def test_extracts_gemini_text_and_maps_assistant_role(self, post):
        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Use a gentle cleanser."}]}}]
        }
        response.raise_for_status.return_value = None
        post.return_value = response

        answer = generate_reply(
            messages=[
                {"role": "user", "content": "What should I use?"},
                {"role": "assistant", "content": "Tell me your skin type."},
                {"role": "user", "content": "Oily skin."},
            ],
            profile={"skin_type": "Oily"},
            api_key="test-key",
        )
        self.assertEqual(answer, "Use a gentle cleanser.")
        sent = post.call_args.kwargs["json"]
        self.assertEqual([item["role"] for item in sent["contents"]], ["user", "model", "user"])
        self.assertIn("Oily", sent["systemInstruction"]["parts"][0]["text"])

    @patch("ai_assistant.requests.post")
    def test_429_does_not_fallback_to_paid_service(self, post):
        response = Mock()
        response.status_code = 429
        post.return_value = response
        answer = generate_reply([{"role": "user", "content": "Hello"}], {}, "test-key")
        self.assertIn("Free Tier", answer)
        self.assertIn("will not switch to a paid tier", answer)


if __name__ == "__main__":
    unittest.main()
