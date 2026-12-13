
from streamlit.testing.v1 import AppTest


def run_app():
    app = AppTest.from_file("../app.py", default_timeout=120)
    app.run()
    return app


def test_landing_page_loads():
    app = run_app()

    assert not app.exception
    assert app.button[0].label == "Show my solar estimate"


def test_plain_language_answer():
    app = run_app()
    app.button[0].click().run()

    assert not app.exception

    text = " ".join(block.value for block in app.markdown)

    # The answer is given in everyday words
    assert "could cut your monthly electricity bill" in text
    assert "pay for itself" in text

    labels = [metric.label for metric in app.metric]
    assert "You save each month" in labels
    assert "Pays for itself in" in labels


def test_only_one_price_box_shown():
    app = run_app()

    labels = [box.label for box in app.number_input]

    assert "Price you pay per unit (Rs)" in labels
    assert "Your total monthly electricity bill (Rs)" not in labels


def test_rate_worked_out_from_bill():
    app = run_app()

    app.radio[0].set_value("My total monthly bill").run()

    labels = [box.label for box in app.number_input]
    assert "Price you pay per unit (Rs)" not in labels

    # Bill of Rs 20,000 for 500 units = Rs 40 per unit
    bill = next(
        box for box in app.number_input
        if box.label == "Your total monthly electricity bill (Rs)"
    )
    bill.set_value(20000)
    app.button[0].click().run()

    assert not app.exception
    assert any(
        "Rs 40 worked out from your bill" in caption.value
        for caption in app.caption
    )


def test_empty_bill_asks_for_it():
    app = run_app()

    app.radio[0].set_value("My total monthly bill").run()
    app.button[0].click().run()

    assert not app.exception
    assert any("enter your total monthly bill" in w.value for w in app.warning)
