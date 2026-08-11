import unittest

from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

from src.models.topic.train_baseline import assign_topic_names, predict_topic_for_message


class TopicModelingTests(unittest.TestCase):
    def test_assign_topic_names_are_unique_and_semantic(self) -> None:
        keywords = [
            ["sale", "giam", "ma"],
            ["giao", "lich", "24h"],
            ["chat", "lieu", "moi"],
            ["doi", "tra", "chinh"],
            ["cham", "van", "chuyen"],
        ]
        names = assign_topic_names(keywords)
        self.assertEqual(len(set(names)), 5)
        self.assertEqual(names[0], "khuyen_mai")
        self.assertEqual(names[4], "giao_hang_cham")


class PredictTopicForMessageTests(unittest.TestCase):
    def _tiny_artifact(self) -> dict:
        # Two obviously distinct clusters of short "documents" is enough for NMF
        # to separate two components deterministically for this unit test.
        documents = [
            "khuyen mai giam gia flash sale hom nay",
            "flash sale giam gia sau uu dai lon",
            "giao hang cham tre don qua han shipper",
            "don hang giao cham tre lau shipper bao loi",
        ]
        vectorizer = TfidfVectorizer(ngram_range=(1, 1), min_df=1)
        matrix = vectorizer.fit_transform(documents)
        model = NMF(n_components=2, init="nndsvda", random_state=42, max_iter=500)
        model.fit(matrix)
        return {
            "vectorizer": vectorizer,
            "model": model,
            "topic_names": ["khuyen_mai", "giao_hang_cham"],
        }

    def test_predicts_from_message_alone_without_comments(self) -> None:
        artifact = self._tiny_artifact()
        topic_name, confidence = predict_topic_for_message(
            "flash sale giam gia hom nay", artifact
        )
        self.assertIn(topic_name, artifact["topic_names"])
        self.assertGreaterEqual(confidence, 0.0)
        self.assertLessEqual(confidence, 1.0)

    def test_empty_message_does_not_raise(self) -> None:
        artifact = self._tiny_artifact()
        topic_name, confidence = predict_topic_for_message("", artifact)
        self.assertIn(topic_name, artifact["topic_names"])
        self.assertGreaterEqual(confidence, 0.0)
        self.assertLessEqual(confidence, 1.0)


if __name__ == "__main__":
    unittest.main()
