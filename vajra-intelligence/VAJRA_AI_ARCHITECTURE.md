# VAJRA AI Architecture

`IntelligenceEvent` is normalized before `rule-engine-v1` computes a deterministic score. The result includes risk, status, recommendation, confidence, reason, feature snapshot, model ID, and trace ID. `Decision` combines the source authorization result with the advisory recommendation; it does not enforce the result.

All assessments are replayable from the normalized event. No private key, seed, credential, or unnecessary personal payload is required by the model.
