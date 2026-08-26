from app.messaging.publisher import determine_severity


def test_critical_when_score_above_threshold_plus_delta():
    assert determine_severity(score=0.95, threshold=0.7) == "critical"


def test_critical_when_exactly_at_boundary():
    assert determine_severity(score=0.85, threshold=0.7) == "critical"


def test_warning_when_score_below_threshold_plus_delta():
    assert determine_severity(score=0.72, threshold=0.7) == "warning"


def test_warning_when_score_equals_threshold():
    assert determine_severity(score=0.7, threshold=0.7) == "warning"
