from segreliability.cli import main


def test_cli_version(capsys):
    try:
        main(["--version"])
    except SystemExit as exc:
        assert exc.code == 0
    out = capsys.readouterr().out
    assert "segreliability 0.1.1rc1" in out


def test_cli_protocol(capsys):
    code = main(["protocol"])
    assert code == 0
    out = capsys.readouterr().out
    assert "40" in out
    assert "erosion" in out
