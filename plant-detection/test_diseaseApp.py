from diseaseApp import CLASS_NAMES, classify_scores, format_output_line


def test_class_names_match_training_order():
    assert CLASS_NAMES == [
        "Early_blight_tomato",
        "Healthy_tomato",
        "Powdery_mildew_tomato",
        "Yellow_leaf_curl_virus_tomato",
    ]


def test_classify_scores_maps_to_expected_status():
    class_name, status, confidence = classify_scores([0.05, 0.80, 0.10, 0.05])

    assert class_name == "Healthy_tomato"
    assert status == "Healthy"
    assert confidence == 80.0


def test_format_output_line():
    assert format_output_line("P1", "Healthy", 99.99) == "P1|Status:Healthy|99.99%"
