def test_smoke_import():
    import app
    assert hasattr(app, "__doc__")
