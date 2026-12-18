import os
import subprocess


def test_help_uses_selected_language():
    help_text = subprocess.check_output(
        ["blackjack", "--help", "--lang", "sv"],
        env={**os.environ, "LANGUAGE": "en"},
        text=True,
    )
    assert "Användning:" in help_text
    assert "Spela i terminalen." in help_text


def test_swedish_blackjack_result():
    game = subprocess.run(
        [
            "blackjack",
            "--cli",
            "--ai",
            "--n-games=1",
            "--bet=1",
            "--stack=10",
            "--cards=A,K",
            "--dealer-cards=10,Q",
        ],
        env={**os.environ, "LANGUAGE": "sv_FI"},
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Du vinner med blackjack!" in game.stderr
    assert "Nettoresultat: 1,5 $" in game.stderr
    assert game.stdout.strip() == "11.5"
