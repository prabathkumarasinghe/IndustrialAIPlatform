from app.prediction.model_loader import load_anomaly_model


class IsolationForestModel:

    def __init__(self):

        self.model = load_anomaly_model()

    def detect(self, values):

        sample = [values]

        prediction = self.model.predict(sample)[0]

        score = self.model.decision_function(sample)[0]

        return {
            "detected": bool(prediction == -1),
            "score": round(float(score), 4),
        }
